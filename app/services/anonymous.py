"""Anonymous admission has no identity input and no local quota fallback."""

import time

from fastapi import HTTPException
from prometheus_client import Counter
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator
from sqlalchemy.orm import Session

from app.abuse.heuristics import analyze
from app.abuse.heuristics import Features
from app.cache import redis_client as cache
from app.core.config import settings
from app.schemas.url_schema import URLCreate
from app.services.trust import destination_denied
from app.services.turnstile import verify_captcha

RESULTS = (
    "created",
    "flag_off",
    "invalid",
    "captcha_failed",
    "captcha_unavailable",
    "attempt_limited",
    "rate_limited",
    "cap_reached",
    "denied",
    "flagged",
    "store_unavailable",
    "error",
)
counter = Counter(
    "anonymous_shorten_total",
    "Anonymous admission outcomes and warning subset",
    ["result"],
)
for result in RESULTS:
    counter.labels(result)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    long_url: str = Field(min_length=1, max_length=2048, repr=False)
    turnstile_token: str = Field(
        min_length=1, max_length=2048, pattern=r"\S", repr=False
    )

    @field_validator("long_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return str(URLCreate.model_validate({"long_url": value}).long_url)


# Check all windows before incrementing either creation counter.
RESERVE = (
    "\nfor i,key in ipairs(KEYS) do\n  if "
    "tonumber(redis.call('GET',key) or '0') >= "
    "tonumber(ARGV[2*i-1]) then return i end\nend\nfor "
    "i,key in ipairs(KEYS) do\n  if "
    "redis.call('INCR',key)==1 then "
    "redis.call('EXPIRE',key,ARGV[2*i]) "
    "end\nend\nreturn 0\n"
)


def refuse(
    reason: str, status: int, detail: str, retry: int = 0
) -> HTTPException:
    counter.labels(reason).inc()
    return HTTPException(
        status, detail, headers={"Retry-After": str(retry)} if retry else None
    )


def reserve(*, attempt: bool) -> None:
    now = int(time.time())
    windows = (
        [("attempt", 60, settings.ANON_ATTEMPTS_PER_MINUTE)]
        if attempt
        else [
            ("create", 60, settings.ANON_CREATES_PER_MINUTE),
            ("day", 86400, settings.ANON_DAILY_CAP),
        ]
    )
    keys = [f"anon:{{global}}:{name}:{now//size}" for name, size, _ in windows]
    args = [v for _, size, limit in windows for v in (limit, size - now % size)]
    try:
        blocked = int(cache.redis_client.eval(RESERVE, len(keys), *keys, *args))
        if not 0 <= blocked <= len(keys):
            raise ValueError
    except Exception:
        raise refuse(
            "store_unavailable", 503, "Temporarily unavailable", 30
        ) from None
    if blocked:
        reason = (
            "attempt_limited"
            if attempt
            else ("rate_limited" if blocked == 1 else "cap_reached")
        )
        raise refuse(reason, 429, "Global limit reached", args[2 * blocked - 1])


def screen(db: Session, payload: Input) -> tuple[str, Features]:
    url = payload.long_url
    reserve(attempt=True)
    try:
        verify_captcha(payload.turnstile_token, "anonymous_shorten")
    except HTTPException as exc:
        if exc.status_code == 400:
            raise refuse(
                "captcha_failed", 400, "Security check failed"
            ) from None
        raise refuse(
            "captcha_unavailable", 503, "Security check unavailable", 30
        ) from None
    reserve(attempt=False)
    if destination_denied(db, url):
        raise refuse("denied", 422, "destination_not_allowed")
    features = analyze(url)
    if features.score >= settings.ABUSE_GRAY_HIGH:
        raise refuse("denied", 422, "destination_not_allowed")
    return url, features
