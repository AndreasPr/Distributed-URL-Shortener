"""Plan policy: only Free is active. No billing or implicit plan escalation."""

from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import replace
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel
from pydantic import ConfigDict
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement

from app.api.principal import Principal
from app.core.config import settings
from app.models.api_key import APIKey
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.identity import Workspace
from app.models.identity import WorkspaceInvite
from app.models.identity import WorkspaceMember
from app.models.trust import AuditLog
from app.models.trust import DailyCreation
from app.models.url import URL
from app.services.feature_flags import effective


@dataclass(frozen=True)
class Plan:
    daily: int
    total: int
    members: int
    api_keys: int
    bulk_rows: int
    bulk_enabled: bool
    password_enabled: bool
    bio_pages: int = 1
    bio_links: int = 5
    id: str = "free"
    status: Literal["active", "planned"] = "active"


def plans() -> dict[str, Plan]:
    free = Plan(
        settings.FREE_DAILY_LINKS,
        settings.FREE_WORKSPACE_LINKS,
        settings.FREE_WORKSPACE_MEMBERS,
        settings.FREE_WORKSPACE_API_KEYS,
        settings.BULK_IMPORT_MAX_ROWS,
        effective("bulk_import"),
        effective("password_links_set"),
        settings.FREE_BIO_PAGES,
        settings.FREE_BIO_LINKS,
    )
    # Planned values deliberately mirror Free placeholders; they are NOT
    # pricing.
    return {
        "free": free,
        **{
            name: replace(free, id=name, status="planned")
            for name in ("pro", "team", "developer")
        },
    }


def resolve_plan(name: str = "free") -> Plan:
    table = plans()
    candidate = table.get(name, table["free"])
    return candidate if candidate.status == "active" else table["free"]


def catalog() -> dict:
    return {
        "plans": [asdict(plan) for plan in plans().values()],
        "declared": [
            {
                "name": name,
                "enforced": name == "link_in_bio_pages",
                "status": (
                    "active" if name == "link_in_bio_pages" else "planned"
                ),
            }
            for name in (
                "analytics_retention_days",
                "link_in_bio_pages",
                "webhooks",
                "custom_back_halves",
                "mcp",
            )
        ],
    }


def limit_error(name: str) -> HTTPException:
    return HTTPException(
        402,
        {
            "code": "plan_limit_reached",
            "limit": name,
            "plan": "free",
            "message": (
                "Free plan limit reached; remove an existing item "
                "before adding another."
            ),
        },
    )


def enforce_daily(plan: Plan, used: int, count: int, now) -> None:
    if used + count > plan.daily:
        raise HTTPException(
            429,
            {
                "code": "daily_creation_limit",
                "message": "Daily link creation limit reached",
                "limit": plan.daily,
            },
            headers={
                "Retry-After": str(
                    int(
                        (
                            (
                                now.replace(
                                    hour=0, minute=0, second=0, microsecond=0
                                )
                                + timedelta(days=1)
                            )
                            - now
                        ).total_seconds()
                    )
                    + 1
                )
            },
        )


def enforce_workspace_links(plan: Plan, used: int, count: int) -> None:
    if used + count > plan.total:
        raise HTTPException(
            402,
            {
                "code": "workspace_link_limit",
                "message": (
                    "Workspace link cap reached; remove links to free "
                    "capacity"
                ),
                "limit": plan.total,
            },
        )


def stock_count(db: Session, model, workspace_id: str, *filters) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(model)
            .where(model.workspace_id == workspace_id, *filters)
        )
        or 0
    )


def link_count(db: Session, workspace_id: str) -> int:
    return stock_count(db, URL, workspace_id, URL.deleted_at.is_(None))


def member_count(db: Session, workspace_id: str) -> int:
    # Pending invitations reserve slots; otherwise invites bypass the
    # addition cap.
    return stock_count(db, WorkspaceMember, workspace_id) + stock_count(
        db, WorkspaceInvite, workspace_id
    )


def key_count(db: Session, workspace_id: str) -> int:
    return stock_count(db, APIKey, workspace_id, APIKey.revoked_at.is_(None))


def enforce_members(db: Session, workspace: Workspace) -> None:
    if member_count(db, workspace.id) >= resolve_plan(workspace.plan).members:
        raise limit_error("members")


def enforce_api_keys(db: Session, workspace: Workspace) -> None:
    if key_count(db, workspace.id) >= resolve_plan(workspace.plan).api_keys:
        raise limit_error("api_keys")


def enforce_bulk_rows(count: int, plan: Plan | None = None) -> None:
    plan = plan or resolve_plan()
    if not 1 <= count <= plan.bulk_rows:
        # Preserve the existing request-validation contract (422).
        raise ValueError("Invalid bulk row count")


def enforce_bulk_enabled(plan: Plan | None = None) -> None:
    if not (plan or resolve_plan()).bulk_enabled:
        raise HTTPException(
            503,
            {
                "code": "bulk_import_disabled",
                "message": "Bulk import is disabled.",
            },
            headers={"Retry-After": "300"},
        )


def enforce_password_set(plan: Plan | None = None) -> None:
    if not (plan or resolve_plan()).password_enabled:
        raise HTTPException(
            503,
            {
                "code": "password_links_disabled",
                "message": "Password protection is disabled.",
            },
            headers={"Cache-Control": "no-store", "Retry-After": "300"},
        )


def set_workspace_plan(db: Session, workspace_id: str, plan_id: str) -> None:
    candidate = plans().get(plan_id)
    if candidate is None or candidate.status != "active":
        raise ValueError("Only an active plan may be assigned")
    workspace = db.scalar(
        select(Workspace).where(Workspace.id == workspace_id).with_for_update()
    )
    if workspace is None:
        raise ValueError("Workspace not found")
    if workspace.id == ANONYMOUS_WORKSPACE_ID:
        raise ValueError("This workspace cannot be modified")
    old = workspace.plan
    workspace.plan = plan_id
    db.add(
        AuditLog(
            workspace_id=workspace.id,
            action="workspace.plan_changed",
            actor_id="cli",
            target=workspace.id,
            details={"old_plan": old, "new_plan": plan_id},
        )
    )
    db.commit()


class Meter(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Literal[
        "daily_links",
        "workspace_links",
        "members",
        "api_keys",
        "bulk_rows",
        "bio_pages",
        "bio_links",
    ]
    used: int | None
    limit: int
    unit: str
    period: Literal["UTC day", "stock", "request"]
    resets_at: datetime | None
    enforced: bool = True


class PlanView(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    status: Literal["active", "planned"]


class DeclaredView(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str
    enforced: bool = False
    status: Literal["active", "planned"] = "planned"


class AttributionCounts(BaseModel):
    human: int = 0
    api: int = 0
    agent: int = 0
    unknown: int = 0


class WorkspaceUsage(BaseModel):
    attribution: AttributionCounts
    model_config = ConfigDict(extra="forbid", strict=True)
    plan: PlanView
    meters: list[Meter]
    plans: list[PlanView]
    declared: list[DeclaredView]


def workspace_usage(
    db: Session, principal: Principal, workspace: Workspace
) -> WorkspaceUsage:
    from app.models.trust import BioLink
    from app.models.trust import BioPage
    from app.services.api_keys import utcnow

    page = db.scalar(
        select(BioPage).where(BioPage.workspace_id == workspace.id)
    )
    count = (
        db.scalar(
            select(func.count())
            .select_from(BioLink)
            .where(BioLink.page_id == page.id)
        )
        if page
        else 0
    )
    plan = resolve_plan(workspace.plan)
    owner = principal.user_id
    if principal.api_key_id is not None:
        owner = db.scalar(
            select(APIKey.created_by_user_id).where(
                APIKey.id == principal.api_key_id,
                APIKey.workspace_id == workspace.id,
            )
        )
    now = utcnow()
    day = db.get(DailyCreation, (owner, now.date())) if owner else None
    reset = (
        now.replace(hour=0, minute=0, second=0, microsecond=0)
        + timedelta(days=1)
    ).replace(tzinfo=timezone.utc)

    def meter(name, used, limit, unit, period="stock", resets_at=None):
        return Meter(
            name=name,
            used=used,
            limit=limit,
            unit=unit,
            period=period,
            resets_at=resets_at,
        )

    attribution = {
        via or "unknown": count
        for via, count in db.execute(
            select(URL.created_via, func.count())
            .where(URL.workspace_id == workspace.id, URL.deleted_at.is_(None))
            .group_by(URL.created_via)
        )
    }
    return WorkspaceUsage(
        attribution=AttributionCounts(**attribution),
        plan=PlanView(id=plan.id, status="active"),
        meters=[
            meter(
                "daily_links",
                (day.count if day else 0) if owner else None,
                plan.daily,
                "links per caller / API-key owner across workspaces",
                "UTC day",
                reset,
            ),
            meter(
                "workspace_links",
                link_count(db, workspace.id),
                plan.total,
                "non-deleted links (archived included)",
            ),
            meter(
                "members",
                member_count(db, workspace.id),
                plan.members,
                "members including reserved pending invitations",
            ),
            meter(
                "api_keys",
                key_count(db, workspace.id),
                plan.api_keys,
                "active API keys",
            ),
            meter(
                "bulk_rows",
                0,
                plan.bulk_rows,
                "rows per import (not cumulative)",
                "request",
            ),
            meter("bio_pages", int(page is not None), plan.bio_pages, "pages"),
            meter("bio_links", count, plan.bio_links, "links per page"),
        ],
        plans=[PlanView(id=p.id, status=p.status) for p in plans().values()],
        declared=[DeclaredView(**row) for row in catalog()["declared"]],
    )


def enforce_bio_limits(plan_id: str, links: int, existing: bool) -> None:
    plan = resolve_plan(plan_id)
    if not existing and plan.bio_pages < 1:
        raise limit_error("bio_pages")
    if links > plan.bio_links:
        raise limit_error("bio_links")
