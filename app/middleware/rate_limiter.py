"""Assign HTTP requests to token buckets using matched route templates.

Redis coordinates consumption across instances. Combined mode can fall back to
local state. Authentication dependencies decide which principal pays for a
write.
"""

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
from app.observability.metrics import redirect_limits_errors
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
    """Capture one admission decision without retaining the request identity.

    Attributes:
        allowed: Whether this request consumed a token.
        remaining: Whole tokens available after the decision.
        retry_after: Seconds until another attempt, zero on admission.
        reset: Estimated seconds to refill the bucket completely.
        capacity: Maximum tokens in a full bucket.
    """

    allowed: bool
    remaining: int
    retry_after: int
    reset: int
    capacity: int

    def headers(self) -> dict[str, str]:
        """Expose quota headers and a positive retry delay only on denial."""
        headers = {
            "RateLimit-Limit": str(self.capacity),
            "RateLimit-Remaining": str(self.remaining),
            "RateLimit-Reset": str(self.reset),
        }
        if not self.allowed:
            headers["Retry-After"] = str(max(1, self.retry_after))
        return headers


class LocalBuckets:
    """Serialize fallback token updates across threads in one process.

    Buckets are neither persistent nor shared across replicas. An evicted
    identity starts with a full balance on its next visit.

    Attributes:
        clock: Time source in seconds.
        max_entries: Maximum identities retained before eviction.
        lock: Protects refill, consumption and eviction as one operation.
        entries: Least recently used key first, storing fractional tokens and
            the last update time.
    """

    def __init__(
        self,
        clock: Callable[[], float] = time.monotonic,
        max_entries: int = 10000,
    ) -> None:
        """Start with no tracked identities.

        Args:
            clock: Callable providing elapsed seconds, monotonic by default.
            max_entries: Number of buckets to retain per instance.
        """
        self.clock, self.max_entries = clock, max_entries
        self.lock = Lock()
        self.entries: OrderedDict[str, tuple[float, float]] = OrderedDict()

    def check(self, key: str, capacity: int, refill: float) -> BucketResult:
        """Refill and debit a single local bucket under the instance lock.

        Args:
            key: Bucket identity shared by related requests.
            capacity: Maximum burst in tokens.
            refill: Positive tokens restored per second.

        Returns:
            Admission, whole tokens left and delays rounded up to seconds. A
            denied request refreshes recency without consuming a token.
        """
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
    """Charge a Redis bucket atomically using the server clock.

    Args:
        template: Route pattern shared by requests for different resources.
        identity: Caller identifier hashed before key construction.
        capacity: Maximum burst size in tokens.
        refill: Positive number of tokens earned each second.

    Returns:
        Admission state from Redis or, in combined mode on a degraded read, the
        independent local bucket.

    Raises:
        ConnectionError: No Redis result was available outside combined mode.
    """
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
    """Resolve the address used for limiting without trusting an arbitrary
    prefix.

    Args:
        request: Connection peer and optional forwarded address chain.

    Returns:
        The peer in peer-only mode. For a trusted proxy, walk right to left
        until the first untrusted hop. An invalid traversed address or
        oversized header falls back to the peer. A missing peer yields unknown.
    """
    peer = request.client.host if request.client else "unknown"
    if settings.CLIENT_IP_MODE == "peer_only":
        return peer
    trusted = [
        ipaddress.ip_network(network, strict=False)
        for network in settings.TRUSTED_PROXIES
    ]

    def is_trusted(address: str) -> bool:
        """Treat non-address peer names as untrusted."""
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
    """Select bulk limits for both preview and submission.

    Args:
        request: Routed write with its matched path template.
        identity: Namespaced user or API key identifier.

    Raises:
        HTTPException: The selected bucket rejected the write or could not be
            read.
    """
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
    """Enforce one bucket for a principal, route and client address.

    Args:
        request: Supplies the route and stores headers for the final response.
        identity: Authenticated rate identity before adding the address.
        capacity: Burst allowance for the matched operation.
        refill: Tokens restored per second.

    Raises:
        HTTPException: 429 for exhaustion or 503 with a one-second retry hint
            when the limiter fails.
    """
    template = request.scope["route"].path
    try:
        result = check_bucket(
            template,
            f"{identity}:ip:{client_ip(request)}",
            capacity,
            refill,
        )
    except Exception as exc:
        # Deny writes when the principal bucket cannot be evaluated.
        raise HTTPException(
            503, "Write rate limiter unavailable", headers={"Retry-After": "1"}
        ) from exc
    request.state.rate_limit_headers = result.headers()
    if not result.allowed:
        raise HTTPException(
            429, "Rate limit exceeded", headers=result.headers()
        )


async def rate_limit_middleware(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    """Gate worker readiness and apply address limits before dispatch.

    Only trusted-proxy mode charges address buckets. A limiter error stops
    login and identity checks but permits redirects. Code-specific rate
    rejections are recorded for activity reporting.

    Args:
        request: Incoming request matched against routes in declaration order.
        call_next: Asynchronous downstream handler invoked on admission.

    Returns:
        An early 503 or 429 response, or the downstream response with principal
        headers taking precedence over address limits.
    """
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
            # Preserve the auth limiter's retryable failure response.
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
            redirect_limits_errors.inc()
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
