"""Measure deployment resource use for platform administrators.

Database and Redis measurements are independent. Daily model usage is
local to the current process. Provider billing and enforcement remain
outside this snapshot.
"""

from datetime import datetime
from datetime import timezone

from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.auth import get_principal
from app.api.auth import require_platform_admin
from app.api.principal import Principal
from app.cache.redis_client import read_cache
from app.cache.redis_client import redis_client
from app.core.config import settings
from app.db.database import get_db
from app.llm.limits import GLOBAL_LIMITS
from app.models.api_key import APIKey
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.identity import User
from app.models.identity import Workspace
from app.models.url import URL
from app.observability.metrics import redis_usage_errors
from app.services.entitlements import effective_plan


def require_usage_admin(
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
) -> Principal:
    """Authorize a human administrator or an eligible monitoring key.

    The authentication dependency establishes identity and membership.
    For keys, recheck both scope sets and the active verified creator’s
    platform grant. This exception applies only to the usage read.

    Args:
        request: Request passed to the human platform permission check.
        principal: Authenticated session or key.
        db: Session for key and creator reads without a commit.

    Returns:
        The original principal with unchanged workspace and permissions.

    Raises:
        HTTPException: Missing platform authority or ineligible key (403).
    """
    if principal.auth_method == "user":
        return require_platform_admin(request, principal)
    key = db.get(APIKey, principal.api_key_id)
    user = (
        db.get(User, key.created_by_user_id)
        if key and key.created_by_user_id
        else None
    )
    # get_principal already authenticates digest, revocation and current
    # membership.
    if (
        not key
        or key.revoked_at is not None
        or "admin" not in key.scopes
        or "admin" not in principal.scopes
        or not user
        or not user.email_verified
        or user.suspended_at is not None
        or user.deleted_at is not None
        or user.email.lower() not in settings.PLATFORM_ADMIN_EMAILS
    ):
        raise HTTPException(403, "Platform administrator required")
    return principal


def measurement(
    name: str,
    used: float | None,
    limit: int,
    unit: str,
    *,
    estimated: bool = False,
) -> dict[str, str | int | float | bool | None]:
    """Express one resource reading relative to a configured limit.

    Args:
        name: Stable resource identifier.
        used: Observed quantity or None when unavailable.
        limit: Positive capacity in the same units, otherwise unspecified.
        unit: Label for both usage and capacity.
        estimated: Whether the quantity is extrapolated.

    Returns:
        Reading and availability with percentage rounded to two decimals
        when both a measurement and a positive limit exist.
    """
    return {
        "name": name,
        "used": used,
        "limit": limit if limit > 0 else None,
        "unit": unit,
        "estimated": estimated,
        "status": "ok" if used is not None else "unavailable",
        "percent": (
            round(100 * used / limit, 2)
            if used is not None and limit > 0
            else None
        ),
    }


def usage_snapshot(db: Session) -> dict[str, object]:
    """Collect a best-effort platform snapshot for an authorized caller.

    Count non-deleted links outside the anonymous workspace. Read database
    size only on PostgreSQL. A query error rolls back the session and keeps
    any completed measurements. Redis failures leave its readings unknown.
    The model counter is read under its process lock for the current UTC day.

    Args:
        db: Dedicated read session with no unrelated writes to preserve.

    Returns:
        UTC observation time, resource readings and limitations. Daily Redis
        commands extrapolate the current rate over a full day.
    """
    largest_limit = settings.FREE_WORKSPACE_LINKS
    db_size = links = largest_workspace = None
    try:
        if db.get_bind().dialect.name == "postgresql":
            db_size = int(
                db.execute(
                    text("SELECT pg_database_size(current_database())")
                ).scalar_one()
            )
        links = int(
            db.scalar(
                select(func.count())
                .select_from(URL)
                .where(
                    URL.deleted_at.is_(None),
                    URL.workspace_id != ANONYMOUS_WORKSPACE_ID,
                )
            )
            or 0
        )
        grouped = (
            select(URL.workspace_id, func.count(URL.id).label("count"))
            .where(
                URL.deleted_at.is_(None),
                URL.workspace_id != ANONYMOUS_WORKSPACE_ID,
            )
            .group_by(URL.workspace_id)
            .subquery()
        )
        if settings.BILLING_ENABLED:
            largest = db.execute(
                select(Workspace, grouped.c.count)
                .join(grouped, Workspace.id == grouped.c.workspace_id)
                .order_by(grouped.c.count.desc(), Workspace.id)
                .limit(1)
            ).first()
            largest_workspace = 0
            if largest:
                largest_workspace = int(largest[1])
                largest_limit = effective_plan(db, largest[0]).total
        else:
            largest_workspace = int(
                db.scalar(select(func.max(grouped.c.count))) or 0
            )
    except Exception:
        # Return partial usage if database introspection fails.
        db.rollback()
    info = None
    try:
        info = read_cache(lambda: redis_client.info())
    except Exception:
        # Retain database usage if Redis statistics are unavailable.
        redis_usage_errors.inc()
    redis_memory = command_rate = None
    if isinstance(info, dict):
        for name, value in info.items():
            if isinstance(value, (int, float)) and value >= 0:
                if name == "used_memory":
                    redis_memory = int(value)
                if name == "instantaneous_ops_per_sec":
                    command_rate = float(value)
    with GLOBAL_LIMITS.lock:
        llm_used = (
            GLOBAL_LIMITS.used
            if GLOBAL_LIMITS.day == datetime.now(timezone.utc).date()
            else 0
        )
        llm_budget = GLOBAL_LIMITS.budget
    return {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "redis_commands_per_second_estimate": command_rate,
        "limits": [
            measurement(
                "database_bytes",
                db_size,
                settings.USAGE_DATABASE_LIMIT_BYTES,
                "bytes",
            ),
            measurement(
                "redis_memory_bytes",
                redis_memory,
                settings.USAGE_REDIS_LIMIT_BYTES,
                "bytes",
            ),
            measurement(
                "redis_daily_commands",
                command_rate * 86400 if command_rate is not None else None,
                settings.USAGE_REDIS_DAILY_COMMAND_LIMIT,
                "commands/day",
                estimated=True,
            ),
            measurement(
                "llm_daily_requests", llm_used, llm_budget, "requests/day"
            ),
            measurement(
                "active_links", links, settings.USAGE_TOTAL_LINK_LIMIT, "links"
            ),
            measurement(
                "largest_workspace_links",
                largest_workspace,
                largest_limit,
                "links",
            ),
        ],
        "limitations": [
            "LLM usage resets on process restart. Zero budget disables calls.",
            (
                "Redis daily commands extrapolates recent server "
                "rate, not billing usage."
            ),
            (
                "Render hours/bandwidth and Grafana usage require "
                "dashboard checks."
            ),
        ],
    }
