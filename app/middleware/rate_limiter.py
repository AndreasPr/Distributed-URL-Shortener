"""Atomic Redis token buckets shared across replicas and matched route\
 templates."""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import ipaddress
import math
from threading import Lock
import time

from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint
from starlette.routing import Match

from app.cache import redis_client as cache
from app.core.config import settings
from app.services.activity_signals import record_rejection

TOKEN_BUCKET_LUA = (
    "\nlocal now_parts = redis.call('TIME')\nlocal now "
    "= tonumber(now_parts[1]) + "
    "tonumber(now_parts[2]) / 1000000\nlocal capacity "
    "= tonumber(ARGV[1])\nlocal refill = "
    "tonumber(ARGV[2])\nlocal previous = "
    "redis.call('HMGET', KEYS[1], 'tokens', "
    "'updated')\nlocal tokens = tonumber(previous[1]) "
    "or capacity\nlocal updated = "
    "tonumber(previous[2]) or now\nnow = math.max(now, "
    "updated)\ntokens = math.min(capacity, tokens + "
    "(now - updated) * refill)\nlocal allowed = 0\nif "
    "tokens >= 1 then\n    allowed = 1\n    tokens = "
    "tokens - 1\nend\nredis.call('HSET', KEYS[1], "
    "'tokens', tokens, 'updated', "
    "now)\nredis.call('PEXPIRE', KEYS[1], "
    "math.ceil(capacity / refill * 1000))\nlocal retry "
    "= 0\nif allowed == 0 then retry = math.ceil((1 - "
    "tokens) / refill) end\nreturn {allowed, "
    "math.floor(tokens), retry, math.ceil((capacity - "
    "tokens) / refill)}\n"
)


@dataclass(frozen=True)
class BucketResult:
    allowed: bool
    remaining: int
    retry_after: int
    reset: int
    capacity: int

    def headers(self) -> dict[str, str]:
        headers = {
            "RateLimit-Limit": str(self.capacity),
            "RateLimit-Remaining": str(self.remaining),
            "RateLimit-Reset": str(self.reset),
        }
        if not self.allowed:
            headers["Retry-After"] = str(max(1, self.retry_after))
        return headers


class LocalBuckets:
    """Bounded per-instance fallback; not a distributed security boundary."""

    def __init__(self, clock=time.monotonic, max_entries: int = 10000):
        self.clock, self.max_entries = clock, max_entries
        self.lock = Lock()
        self.entries: OrderedDict[str, tuple[float, float]] = OrderedDict()

    def check(self, key: str, capacity: int, refill: float) -> BucketResult:
        with self.lock:
            now = self.clock()
            tokens, updated = self.entries.pop(key, (float(capacity), now))
            tokens = min(capacity, tokens + max(0, now - updated) * refill)
            allowed = tokens >= 1
            if allowed:
                tokens -= 1
            self.entries[key] = tokens, now
            if len(self.entries) > self.max_entries:
                self.entries.popitem(last=False)
            return BucketResult(
                allowed,
                int(tokens),
                0 if allowed else math.ceil((1 - tokens) / refill),
                math.ceil((capacity - tokens) / refill),
                capacity,
            )


local_buckets = LocalBuckets()


def check_bucket(
    template: str, identity: str, capacity: int, refill: float
) -> BucketResult:
    identity_hash = hashlib.sha256(identity.encode()).hexdigest()
    key = f"rate_limit:tb:{template}:{identity_hash}"
    result = cache.read_cache(
        lambda: cache.redis_client.eval(
            TOKEN_BUCKET_LUA, 1, key, capacity, refill
        )
    )
    if result is None and settings.APP_ROLE == "all":
        return local_buckets.check(key, capacity, refill)
    if result is None:
        raise ConnectionError("Rate limit store unavailable")
    allowed, remaining, retry, reset = result
    return BucketResult(
        bool(allowed), int(remaining), int(retry), int(reset), capacity
    )


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    if settings.CLIENT_IP_MODE == "peer_only":
        return peer
    trusted = [
        ipaddress.ip_network(network, strict=False)
        for network in settings.TRUSTED_PROXIES
    ]

    def is_trusted(address: str) -> bool:
        try:
            ip = ipaddress.ip_address(address)
            return any(ip in network for network in trusted)
        except ValueError:
            return False

    if not is_trusted(peer):
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    if not forwarded or len(forwarded) > 4096:
        return peer
    # Walk from the socket toward the client; never trust an
    # attacker-added prefix.
    current = peer
    for value in reversed(forwarded.split(",")):
        if not is_trusted(current):
            break
        try:
            current = str(ipaddress.ip_address(value.strip()))
        except ValueError:
            return peer
    return current


def limit_write(request: Request, identity: str) -> None:
    bulk = request.scope["route"].path in {"/urls/bulk", "/urls/bulk/validate"}
    limit_principal(
        request,
        identity,
        settings.BULK_RATE_CAPACITY if bulk else settings.WRITE_RATE_CAPACITY,
        settings.BULK_RATE_REFILL if bulk else settings.WRITE_RATE_REFILL,
    )


def limit_principal(
    request: Request, identity: str, capacity: int, refill: float
) -> None:
    template = request.scope["route"].path
    try:
        result = check_bucket(
            template,
            f"{identity}:ip:{client_ip(request)}",
            capacity,
            refill,
        )
    except Exception as exc:
        raise HTTPException(
            503, "Write rate limiter unavailable", headers={"Retry-After": "1"}
        ) from exc
    request.state.rate_limit_headers = result.headers()
    if not result.allowed:
        raise HTTPException(
            429, "Rate limit exceeded", headers=result.headers()
        )


async def rate_limit_middleware(request: Request, call_next):
    # Middleware runs before routing. Match in the same order as Starlette;
    # /health, /metrics and other fixed routes must not become /{code} buckets.
    template = None
    for route in request.app.router.routes:
        match, _ = route.matches(request.scope)
        if match == Match.FULL:
            template = getattr(route, "path", None)
            break
    supervisor = getattr(request.app.state, "supervisor", None)
    if (
        settings.APP_ROLE in {"all", "worker"}
        and template
        not in {
            "/livez",
            "/health",
            "/metrics",
        }
        and (
            settings.APP_ROLE == "worker"
            or supervisor is None
            or not supervisor.ready.is_set()
        )
    ):
        return JSONResponse({"detail": "Service starting"}, status_code=503)
    headers = {}
    if (
        settings.CLIENT_IP_MODE == "trusted_proxies"
        and template is not None
        and (request.method, template)
        in {
            ("POST", "/auth/dev-login"),
            ("GET", "/me"),
        }
    ):
        try:
            result = await run_in_threadpool(
                check_bucket,
                template,
                f"ip:{client_ip(request)}",
                settings.AUTH_IP_RATE_CAPACITY,
                settings.AUTH_IP_RATE_REFILL,
            )
        except Exception:
            return JSONResponse(
                {"detail": "Authentication rate limiter unavailable"},
                status_code=503,
                headers={"Retry-After": "1"},
            )
        headers = result.headers()
        if not result.allowed:
            return JSONResponse(
                {"detail": "Rate limit exceeded"},
                status_code=429,
                headers=headers,
            )
    if (
        settings.CLIENT_IP_MODE == "trusted_proxies"
        and request.method == "GET"
        and template == "/{code}"
    ):
        try:
            result = await run_in_threadpool(
                check_bucket,
                template,
                f"ip:{client_ip(request)}",
                settings.REDIRECT_RATE_CAPACITY,
                settings.REDIRECT_RATE_REFILL,
            )
        except Exception:
            # Redirect availability wins over limiting during Redis outages.
            pass
        else:
            headers = result.headers()
            if not result.allowed:
                code = request.url.path.lstrip("/")
                await run_in_threadpool(record_rejection, code)
                return JSONResponse(
                    {"detail": "Rate limit exceeded"},
                    status_code=429,
                    headers=headers,
                )
    response = await call_next(request)
    if response.status_code == 429:
        write_code = request.path_params.get("code")
        if write_code:
            await run_in_threadpool(record_rejection, write_code)
    response.headers.update(
        getattr(request.state, "rate_limit_headers", headers)
    )
    return response
