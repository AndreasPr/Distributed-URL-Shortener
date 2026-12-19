"""Read redirect data and coordinate short-lived Redis fill leases.

The process shares a client and breaker. A missing response is not evidence
that a link is absent. Callers decide when to consult the database.
"""

import logging
import random
import time
from types import ModuleType
from typing import Any
from typing import Callable
from typing import Never
from typing import TypeVar
import uuid

try:
    import redis as redis_package
    from redis.backoff import NoBackoff
    from redis.retry import Retry

    redis: ModuleType | None = redis_package
except Exception:  # pragma: no cover - defensive
    # Keep the fallback client usable if Redis initialization fails.
    redis = None

from app.cache.circuit_breaker import CircuitBreaker
from app.core.config import settings
from app.observability.metrics import record_cache_error
from app.observability.metrics import record_cache_hit
from app.observability.metrics import record_cache_miss
from app.observability.metrics import redis_degraded_total

logger = logging.getLogger(__name__)


class _NullRedis:
    """Signal unavailability through connection errors on basic cache calls."""

    def get(self, *_a: object, **_kw: object) -> Never:
        raise ConnectionError("Redis client unavailable")

    def set(self, *a: object, **k: object) -> Never:
        raise ConnectionError("Redis client unavailable")

    def delete(self, *_a: object) -> Never:
        raise ConnectionError("Redis client unavailable")

    def ping(self) -> Never:
        raise ConnectionError("Redis client unavailable")

    def dbsize(self) -> Never:
        raise ConnectionError("Redis client unavailable")


# The optional Redis module builds clients dynamically with a partial stub.
def _create_client() -> Any:
    """Configure decoded responses without issuing a startup probe.

    Returns:
        The Redis client or a failure stub if import or setup failed.
    """
    if redis is None:
        logger.warning("redis library not available; using NullRedis")
        return _NullRedis()
    try:
        return redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=0.1,
            socket_timeout=0.1,
            retry=Retry(NoBackoff(), 0),
        )
    except Exception:
        # Keep startup available when constructing the Redis client fails.
        logger.exception("Failed to create Redis client; using NullRedis")
        return _NullRedis()


redis_client = _create_client()
breaker = CircuitBreaker()


T = TypeVar("T")
_READ_ERRORS = (
    (
        redis.exceptions.ConnectionError,
        redis.exceptions.TimeoutError,
        ConnectionError,
        TimeoutError,
    )
    if redis is not None
    else (ConnectionError, TimeoutError)
)


def is_quota_error(exc: Exception) -> bool:
    """Recognize provider request limits and memory exhaustion in Redis replies.

    Args:
        exc: Failure raised by a cache operation.

    Returns:
        True only for a Redis response error with a known quota marker.
    """
    return (
        redis is not None
        and isinstance(exc, redis.exceptions.ResponseError)
        and any(
            phrase in str(exc).lower()
            for phrase in (
                "max requests limit exceeded",
                "quota",
                "maxmemory",
                "oom ",
            )
        )
    )


def read_cache(operation: Callable[[], T]) -> T | None:
    """Run an operation under the shared Redis breaker.

    Args:
        operation: Synchronous callback to invoke once if admitted.

    Returns:
        The callback result, or None for a denied permit, connection loss,
        timeout or quota error. These paths count as degraded operations.
        Quota errors open the circuit immediately.

    Raises:
        Exception: Unexpected callback failures propagate after the breaker
            records the failure so a probe cannot remain pending.
    """
    generation = breaker.permit()
    if generation is None:
        record_cache_error()
        redis_degraded_total.inc()
        return None
    try:
        result = operation()
    except _READ_ERRORS:
        logger.exception("Redis read failed")
        record_cache_error()
        redis_degraded_total.inc()
        breaker.failure(generation, immediate=settings.APP_ROLE == "all")
        return None
    except Exception as exc:
        # Release half-open probes even for unexpected client errors.
        if is_quota_error(exc):
            record_cache_error()
            redis_degraded_total.inc()
            breaker.failure(generation, immediate=True)
            logger.warning("Redis quota exhausted; using degraded operation")
            return None
        # Do not strand the single half-open probe after a programming error.
        breaker.failure(generation)
        raise
    breaker.success(generation)
    return result


def jittered_ttl(base: int) -> int:
    """Jitter the TTL by up to ten percent, with a one-second minimum."""
    return random.randint(max(1, (base * 9 + 9) // 10), max(1, base * 11 // 10))


def get_cache(key: str) -> str | None:
    """Count a degraded lookup as a cache miss.

    Args:
        key: Redis key for the stored redirect result.

    Returns:
        Decoded text on a hit, otherwise None.
    """
    value = read_cache(lambda: redis_client.get(key))
    if value is None:
        record_cache_miss()
    else:
        record_cache_hit()
    return value


_PUBLISH = """
if redis.call('GET', KEYS[2]) == ARGV[1] then
    redis.call('SET', KEYS[1], ARGV[2], 'PXAT', ARGV[3])
    return 1
end
return 0
"""


def set_cache(
    key: str,
    value: str,
    ttl: int = 86400,
    expires_at_ms: int | None = None,
    lock_token: str | None = None,
    jitter: bool = True,
) -> None:
    """Attempt a cache fill without extending the link's lifetime.

    Redis write failures are best effort. A lost lease silently prevents
    publication even if the load itself succeeded.

    Args:
        key: Cache entry, also used to derive the lease key.
        value: Encoded result for later lookups.
        ttl: Base lifetime in seconds.
        expires_at_ms: Optional upper bound in Unix milliseconds.
        lock_token: If provided, require ownership in the same Redis script.
        jitter: Randomize the lifetime to spread simultaneous expirations.
    """
    lifetime = jittered_ttl(ttl) if jitter else ttl
    deadline = int(time.time() * 1000) + lifetime * 1000
    if expires_at_ms is not None:
        deadline = min(deadline, expires_at_ms)
    try:
        if lock_token is None:
            read_cache(lambda: redis_client.set(key, value, pxat=deadline))
        else:
            # A mutation or expired lease revokes the loader's publication
            # right.
            read_cache(
                lambda: redis_client.eval(
                    _PUBLISH,
                    2,
                    key,
                    "url-lock:" + key,
                    lock_token,
                    value,
                    deadline,
                )
            )
    except Exception:
        # A cache fill failure must not discard a resolved redirect.
        logger.exception("Failed to set cache")


def invalidate_cache(code: str) -> None:
    """Best-effort removal of both the cached result and its fill lease.

    Args:
        code: Mutated alias whose previous loader must lose publication rights.
    """
    # One atomic DEL also fences late negative-cache fills after alias creation.
    try:
        read_cache(lambda: redis_client.delete(code, "url-lock:" + code))
    except Exception:
        # Keep committed link changes independent of cache invalidation.
        logger.exception("Failed to invalidate cache")


def delete_cache(key: str) -> None:
    """Evict a value without revoking an in-flight loader's lease.

    Args:
        key: Entry to remove if Redis is available. Missing keys are harmless.
    """
    try:
        read_cache(lambda: redis_client.delete(key))
    except Exception:
        # Eviction errors must not turn cache misses into request failures.
        logger.exception("Failed to evict cache")


LOCK_TTL_MS = 1500
_RELEASE_LOCK = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
end
return 0
"""


def acquire_lock(code: str) -> tuple[str | None, bool]:
    """Compete for a short-lived Redis lease without waiting.

    Args:
        code: Global short code whose cache entry needs filling.

    Returns:
        Owner token and reachability. A missing token with a true second
        value means contention. False indicates a degraded operation.
    """
    token = uuid.uuid4().hex
    result = read_cache(
        lambda: bool(
            redis_client.set("url-lock:" + code, token, nx=True, px=LOCK_TTL_MS)
        )
    )
    return (token if result else None), result is not None


def release_lock(code: str, token: str) -> None:
    """Remove a matching lease atomically, leaving any successor intact.

    Args:
        code: Code supplied when acquiring the lease.
        token: Ownership proof from the successful acquisition.
    """
    read_cache(
        lambda: redis_client.eval(_RELEASE_LOCK, 1, "url-lock:" + code, token)
    )
