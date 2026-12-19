"""Compare recent clicks and throttled requests for one short code.

Click records belong to a workspace. Rejections use the globally unique
code and expire independently of the limiter that made the decision.
"""

from datetime import datetime
from datetime import timedelta
from datetime import timezone
import re
import time

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.cache import redis_client as cache
from app.models.analytics import Analytics
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.observability.metrics import activity_signals_errors

CODE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
# Dedicated minute counters expire after the maximum supported window
# plus slack.
RECORD_LUA = """
local count = redis.call('INCR', KEYS[1])
redis.call('EXPIRE', KEYS[1], 3660)
return count
"""


def record_rejection(code: str) -> None:
    """Count a throttled request in the current Redis minute.

    Each call increments the bucket and renews its expiry. Invalid codes
    and cache failures leave the original rate-limit decision intact.

    Args:
        code: Short code from the rejected request.
    """
    if not CODE.fullmatch(code):
        return
    minute = int(time.time()) // 60
    try:
        cache.read_cache(
            lambda: cache.redis_client.eval(
                RECORD_LUA, 1, f"activity:429:{code}:{minute}"
            )
        )
    except Exception:
        # Telemetry must never change the limiter's response.
        activity_signals_errors.inc()


def signals(
    db: Session,
    code: str,
    window_minutes: int,
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
) -> dict[str, object]:
    # Completed minute buckets give an explicit aligned interval, not a claim of
    # millisecond precision. Analytics may lag because clicks are asynchronous.
    """Compare completed minutes with the preceding day of clicks.

    The caller checks access and code ownership before reading the global
    rejection buckets. A query failure rolls back the session. Either source
    can fail independently, so inspect its status before interpreting zeros.

    Args:
        db: Analytics session with no unrelated writes to preserve.
        code: Global link identifier.
        window_minutes: Positive window ending at the current minute boundary.
        workspace_id: Tenant used for both click queries.

    Returns:
        UTC bounds, counts, clicks per second and source availability.
        Missing Redis buckets count as zero on a successful read.
    """
    minute = int(time.time()) // 60
    end = datetime.fromtimestamp(minute * 60, timezone.utc).replace(tzinfo=None)
    start = end - timedelta(minutes=window_minutes)
    status = {"analytics": "ok", "rate_limits": "ok"}
    clicks = baseline = None
    try:
        clicks = (
            db.query(func.count(Analytics.id))
            .filter(
                Analytics.short_code == code,
                Analytics.workspace_id == workspace_id,
                Analytics.clicked_at >= start,
                Analytics.clicked_at < end,
            )
            .scalar()
            or 0
        )
        baseline = (
            db.query(func.count(Analytics.id))
            .filter(
                Analytics.short_code == code,
                Analytics.workspace_id == workspace_id,
                Analytics.clicked_at >= start - timedelta(days=1),
                Analytics.clicked_at < start,
            )
            .scalar()
            or 0
        )
    except Exception:
        # Expose missing analytics separately from missing rejections.
        db.rollback()
        status["analytics"] = "failed"
    keys = [
        f"activity:429:{code}:{m}"
        for m in range(minute - window_minutes, minute)
    ]
    try:
        counts = cache.read_cache(lambda: cache.redis_client.mget(keys))
        if counts is None:
            raise ConnectionError
        rejections = sum(int(value or 0) for value in counts)
    except Exception:
        # Keep other activity signals when Redis counters fail.
        rejections = None
        status["rate_limits"] = "failed"
    return {
        "short_code": code,
        "window_minutes": window_minutes,
        "window_start": start.isoformat() + "Z",
        "window_end": end.isoformat() + "Z",
        "click_count": clicks,
        "click_velocity": (
            clicks / (window_minutes * 60) if clicks is not None else None
        ),
        "rolling_average_velocity": (
            baseline / 86400 if baseline is not None else None
        ),
        "rate_limit_rejections": rejections,
        "sources_status": status,
        "coverage": (
            "best_effort_since_deployment; completed_minutes; " "async_clicks"
        ),
    }
