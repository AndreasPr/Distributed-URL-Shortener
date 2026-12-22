"""Bound password hashing work and coordinate unlock attempts.

A per-process semaphore limits concurrent scrypt operations. Redis
coordinates admission and failures across processes using a digest of
the code and password generation. The caller owns database changes.
"""

from collections.abc import Callable
from collections.abc import Iterator
from contextlib import contextmanager
import hashlib
import hmac
import secrets
import threading
import time

from fastapi import HTTPException
from prometheus_client import Counter
from sqlalchemy.orm import Session

from app.cache import redis_client as cache
from app.core.config import settings
from app.models.identity import Workspace

N, R, P = 2**15, 8, 1
MAXMEM = 64 * 1024 * 1024
slots = threading.BoundedSemaphore(settings.PASSWORD_VERIFY_CONCURRENCY)
unlock_attempts = Counter(
    "unlock_attempts_total", "Public unlock outcomes", ["result"]
)
HEADERS = {"Cache-Control": "no-store"}


def error(
    status: int, code: str, message: str, retry: int | None = None
) -> HTTPException:
    """Build a non-cacheable unlock error for the request layer.

    Args:
        status: HTTP response status.
        code: Stable category for the client.
        message: Public explanation.
        retry: Optional delay in seconds before the next attempt.

    Returns:
        An HTTPException carrying the response headers and public detail.
    """
    headers = dict(HEADERS)
    if retry is not None:
        headers["Retry-After"] = str(retry)
    return HTTPException(
        status, {"code": code, "message": message}, headers=headers
    )


def unavailable() -> HTTPException:
    """Build the temporary refusal used when unlock work cannot proceed."""
    return error(
        503, "unlock_unavailable", "Unlock is temporarily unavailable.", 1
    )


def require_enabled() -> None:
    """Apply the original deployment-wide password switch."""
    from app.services.entitlements import enforce_password_set

    enforce_password_set()


def require_workspace_enabled(db: Session, workspace_id: str) -> None:
    """Check whether the caller may set or replace a link password.

    Args:
        db: Session for reading subscription status.
        workspace_id: Authorized owner of the short link.

    Raises:
        HTTPException: Setting passwords is paused (503). Unlocking and
            removal do not require this check.
    """
    from app.services.entitlements import effective_plan
    from app.services.entitlements import enforce_password_set

    if not settings.BILLING_ENABLED:
        require_enabled()
        return
    tenant = db.get(Workspace, workspace_id)
    enforce_password_set(effective_plan(db, tenant) if tenant else None)


def validate_password(value: str) -> str:
    """Check character and encoded byte limits without normalizing input.

    Args:
        value: Proposed password or unlock attempt.

    Returns:
        The exact string to pass to the derivation function.

    Raises:
        ValueError: Invalid text, unsupported length or UTF-8 encoding failure.
    """
    try:
        valid = (
            isinstance(value, str)
            and 6 <= len(value) <= 128
            and len(value.encode("utf-8")) <= 512
        )
    except UnicodeError:
        valid = False
    if not valid:
        raise ValueError(
            "Password must be 6–128 characters and at most 512 UTF-8 bytes"
        )
    return value


@contextmanager
def verification_slot() -> Iterator[None]:
    """Reserve process capacity for one memory-intensive derivation.

    Yields:
        Control while holding one slot, released even on failure.

    Raises:
        HTTPException: All slots are occupied (503). Callers never queue.
    """
    if not slots.acquire(blocking=False):
        raise unavailable()
    try:
        yield
    finally:
        slots.release()


def _derive(password: str, salt: bytes) -> bytes:
    """Derive the comparison bytes using the fixed scrypt parameters.

    Args:
        password: Validated text encoded as UTF-8.
        salt: Per-record salt or the dummy value used during verification.

    Returns:
        A 32-byte digest.
    """
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=N,
        r=R,
        p=P,
        dklen=32,
        maxmem=MAXMEM,
    )


def hash_password(password: str) -> str:
    """Prepare a salted password record for storage by the caller.

    Args:
        password: Proposed text for a new or replacement password.

    Returns:
        A versioned scrypt record. Each invocation draws a fresh salt.

    Raises:
        ValueError: Invalid input or rejected derivation parameters.
        HTTPException: No hashing slot is available.
    """
    validate_password(password)
    with verification_slot():
        salt = secrets.token_bytes(16)
        digest = _derive(password, salt)
    return f"scrypt$1$15$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str | None) -> bool:
    """Check a candidate using a bounded derivation and digest comparison.

    Missing and malformed records still incur the derivation cost for a
    valid candidate. The caller manages admission and failure counters.

    Args:
        password: Submitted text to check.
        encoded: Stored record, or None for a dummy verification.

    Returns:
        True only when a supported record matches the candidate.

    Raises:
        ValueError: Invalid input or rejected derivation parameters.
        HTTPException: Verification capacity is exhausted.
    """
    validate_password(password)
    # Dummy and malformed hashes use the identical KDF cost and compare path.
    salt, expected, valid = bytes(16), bytes(32), False
    if encoded:
        try:
            parts = encoded.split("$")
            if parts[:5] == ["scrypt", "1", "15", "8", "1"] and len(parts) == 7:
                parsed_salt, parsed_hash = bytes.fromhex(
                    parts[5]
                ), bytes.fromhex(parts[6])
                if len(parsed_salt) == 16 and len(parsed_hash) == 32:
                    salt, expected, valid = parsed_salt, parsed_hash, True
        except ValueError:
            pass
    with verification_slot():
        actual = _derive(password, salt)
    matched = hmac.compare_digest(actual, expected)
    return matched and valid


# Admission and failure updates are atomic across replicas. Locked
# attempts never
# consume a verification slot. A fixed global minute caps unique-code
# enumeration.
ADMIT_LUA = """
local until_at = tonumber(redis.call('HGET', KEYS[1], 'until') or '0')
local now = tonumber(ARGV[1])
if until_at > now then return {0, math.ceil(until_at-now)} end
local count = redis.call('INCR', KEYS[2])
if count == 1 then redis.call('EXPIRE', KEYS[2], 120) end
if count > tonumber(ARGV[2]) then return {0, 60-(math.floor(now)%60)} end
return {1, 0}
"""
FAIL_LUA = """
local failures = redis.call('HINCRBY', KEYS[1], 'failures', 1)
local threshold = tonumber(ARGV[2])
local delay = 0
if failures % threshold == 0 then
  local exponent = math.min(20, math.floor(failures/threshold)-1)
  delay = math.min(tonumber(ARGV[4]), tonumber(ARGV[3])*2^exponent)
  redis.call('HSET', KEYS[1], 'until', tonumber(ARGV[1])+delay)
end
redis.call('EXPIRE', KEYS[1], 86400)
return delay
"""


class Attempts:
    """Coordinate unlock admission independently of database transactions.

    Atomic scripts share a global minute budget and isolate failures by
    password generation. Replacing a password separates subsequent failures
    from attempts already in flight. Failure counters expire after 24 idle
    hours. Redis unavailability denies admission.

    Attributes:
        clock: Callable returning Unix time in seconds for the shared windows.
    """

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        """Use wall-clock seconds so replicas compare the same deadlines."""
        self.clock = clock

    @staticmethod
    def key(code: str, generation: str | None) -> str:
        """Separate failure counts by password generation using a digest.

        Args:
            code: Public short code.
            generation: Current password record or None for an absent record.

        Returns:
            A namespaced digest identifying this generation.
        """
        return (
            "unlock:v1:"
            + hashlib.sha256(
                (code + "\0" + (generation or "")).encode()
            ).hexdigest()
        )

    @staticmethod
    def _run(operation: Callable[[], cache.T]) -> cache.T:
        """Run a synchronous counter operation through the Redis breaker.

        Args:
            operation: Callback for admission, delay or counter deletion.

        Returns:
            The Redis result, preserving zero as a successful response.

        Raises:
            HTTPException: The callback fails or the breaker yields no result.
        """
        try:
            result = cache.read_cache(operation)
        except Exception:
            # Deny unlock when the attempt store cannot enforce limits.
            raise unavailable() from None
        if result is None:
            raise unavailable()
        return result

    def admit(self, code: str, generation: str | None) -> None:
        """Check a generation lock before charging the global minute bucket.

        Args:
            code: Link being unlocked.
            generation: Password record used for this attempt, if present.

        Raises:
            HTTPException: Lockout or global limit (429 with retry seconds),
                or unavailable Redis state (503).
        """
        now = self.clock()
        result = self._run(
            lambda: cache.redis_client.eval(
                ADMIT_LUA,
                2,
                self.key(code, generation),
                f"unlock:global:{int(now)//60}",
                now,
                settings.PASSWORD_GLOBAL_PER_MINUTE,
            )
        )
        if not result[0]:
            raise error(
                429,
                "unlock_limited",
                "Please wait before trying again.",
                int(result[1]),
            )

    def failed(self, code: str, generation: str | None) -> int:
        """Count one failure and renew the generation’s idle expiry.

        Args:
            code: Link whose verification failed.
            generation: Password record observed before verification.

        Returns:
            New delay in seconds at a failure boundary or zero otherwise.
            Delays grow exponentially up to the configured maximum.

        Raises:
            HTTPException: Failure accounting is unavailable (503).
        """
        return int(
            self._run(
                lambda: cache.redis_client.eval(
                    FAIL_LUA,
                    1,
                    self.key(code, generation),
                    self.clock(),
                    settings.PASSWORD_FAILURE_THRESHOLD,
                    settings.PASSWORD_LOCK_SECONDS,
                    settings.PASSWORD_MAX_LOCK_SECONDS,
                )
            )
        )

    def clear(self, code: str, generation: str | None) -> None:
        """Remove one generation’s failures without refunding global capacity.

        Args:
            code: Link successfully unlocked or edited.
            generation: Record whose counter may already be absent.

        Raises:
            HTTPException: Redis cannot confirm the deletion (503).
        """
        self._run(lambda: cache.redis_client.delete(self.key(code, generation)))


attempts = Attempts()
