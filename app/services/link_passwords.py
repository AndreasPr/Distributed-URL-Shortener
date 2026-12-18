"""Bounded standard-library hashing and fail-closed, atomic Redis\
 admission.

No passwords or password hashes enter Redis. Counters expire after\
 24 idle hours.
The counter generation changes with the stored hash, isolating\
 in-flight attempts
against an old password from its replacement. Only a digest is used\
 in Redis keys.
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

from app.cache import redis_client as cache
from app.core.config import settings

N, R, P = 2**15, 8, 1
MAXMEM = 64 * 1024 * 1024
slots = threading.BoundedSemaphore(settings.PASSWORD_VERIFY_CONCURRENCY)
unlock_attempts = Counter(
    "unlock_attempts_total", "Public unlock outcomes", ["result"]
)
HEADERS = {"Cache-Control": "no-store"}


def error(status: int, code: str, message: str, retry: int | None = None):
    headers = dict(HEADERS)
    if retry is not None:
        headers["Retry-After"] = str(retry)
    return HTTPException(
        status, {"code": code, "message": message}, headers=headers
    )


def unavailable():
    return error(
        503, "unlock_unavailable", "Unlock is temporarily unavailable.", 1
    )


def require_enabled() -> None:
    from app.services.entitlements import enforce_password_set

    enforce_password_set()


def validate_password(value: str) -> str:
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
def verification_slot():
    if not slots.acquire(blocking=False):
        raise unavailable()
    try:
        yield
    finally:
        slots.release()


def _derive(password: str, salt: bytes) -> bytes:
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
    validate_password(password)
    with verification_slot():
        salt = secrets.token_bytes(16)
        digest = _derive(password, salt)
    return f"scrypt$1$15$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str | None) -> bool:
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
    def __init__(self, clock=time.time):
        self.clock = clock

    @staticmethod
    def key(code: str, generation: str | None) -> str:
        return (
            "unlock:v1:"
            + hashlib.sha256(
                (code + "\0" + (generation or "")).encode()
            ).hexdigest()
        )

    @staticmethod
    def _run(operation):
        try:
            result = cache.read_cache(operation)
        except Exception:
            raise unavailable() from None
        if result is None:
            raise unavailable()
        return result

    def admit(self, code: str, generation: str | None) -> None:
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
        self._run(lambda: cache.redis_client.delete(self.key(code, generation)))


attempts = Attempts()
