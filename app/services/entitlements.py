"""Resolve plan limits and report consumption for an authorized workspace.

Most checks inspect caller-provided counts or read current stock. Callers
serialize additions and persist usage. Only operator plan assignment owns
a commit here. Planned entries do not confer additional capacity.
"""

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
from app.models.billing import BillingSubscription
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
    """Capture immutable limits and feature availability at lookup time.

    Attributes:
        daily: Link additions per creator across workspaces per UTC day.
        total: Non-deleted links allowed in a workspace.
        members: Combined membership and pending invitation slots.
        api_keys: Maximum unrevoked workspace keys.
        bulk_rows: Rows permitted in one import.
        bulk_enabled: Whether imports are available.
        password_enabled: Whether a password can be set or changed.
        bio_pages: Workspace page allowance for first publication or draft.
        bio_links: Entries permitted on a page.
        id: Catalog identifier.
        status: Only active entries may be assigned.
    """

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
    """Build a fresh catalog from configured limits and effective switches."""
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
    result = {
        "free": free,
        **{
            name: replace(free, id=name, status="planned")
            for name in ("pro", "team", "developer")
        },
    }

    if not settings.BILLING_ENABLED:
        return result
    result["pro"] = Plan(
        settings.PRO_DAILY_LINKS,
        settings.PRO_WORKSPACE_LINKS,
        settings.PRO_WORKSPACE_MEMBERS,
        settings.PRO_WORKSPACE_API_KEYS,
        settings.PRO_BULK_ROWS,
        free.bulk_enabled and settings.PRO_BULK_ENABLED,
        free.password_enabled and settings.PRO_PASSWORD_ENABLED,
        1,
        settings.PRO_BIO_LINKS,
        id="pro",
    )
    result["team"] = Plan(
        settings.TEAM_DAILY_LINKS,
        settings.TEAM_WORKSPACE_LINKS,
        settings.TEAM_WORKSPACE_MEMBERS,
        settings.TEAM_WORKSPACE_API_KEYS,
        settings.TEAM_BULK_ROWS,
        free.bulk_enabled and settings.TEAM_BULK_ENABLED,
        free.password_enabled and settings.TEAM_PASSWORD_ENABLED,
        1,
        settings.TEAM_BIO_LINKS,
        id="team",
    )
    return result


def resolve_plan(name: str = "free") -> Plan:
    """Select an enforceable plan without granting planned capacity.

    Args:
        name: Stored plan identifier.

    Returns:
        The active match or Free for an unknown or planned identifier.
    """
    table = plans()
    candidate = table.get(name, table["free"])
    return candidate if candidate.status == "active" else table["free"]


@dataclass(frozen=True)
class Price:
    """Describe one test catalog entry for comparison with Stripe.

    Attributes:
        plan: Paid tier identifier.
        interval: Recurring month or year.
        amount: Integer USD cents per interval.
        price_id: Deployment-specific Stripe reference.
        currency: ISO currency in Stripe notation.
    """

    plan: str
    interval: str
    amount: int
    price_id: str
    currency: str = "usd"


def prices() -> tuple[Price, ...]:
    """Expose configured recurring prices only on billing deployments."""
    if not settings.BILLING_ENABLED:
        return ()
    return (
        Price(
            "pro",
            "month",
            settings.PRO_MONTHLY_CENTS,
            settings.STRIPE_PRICE_PRO_MONTHLY,
        ),
        Price(
            "pro",
            "year",
            settings.PRO_YEARLY_CENTS,
            settings.STRIPE_PRICE_PRO_YEARLY,
        ),
        Price(
            "team",
            "month",
            settings.TEAM_MONTHLY_CENTS,
            settings.STRIPE_PRICE_TEAM_MONTHLY,
        ),
        Price(
            "team",
            "year",
            settings.TEAM_YEARLY_CENTS,
            settings.STRIPE_PRICE_TEAM_YEARLY,
        ),
    )


def effective_plan(
    db: Session, workspace: Workspace, *, now: datetime | None = None
) -> Plan:
    """Resolve access without modifying the subscription or stored plan.

    Args:
        db: Session for the authorized tenant.
        workspace: Stored plan owner. A paid assignment without a row is
            an operator comp. Terminal subscription rows must be retained.
        now: Optional UTC clock for the exclusive grace deadline.

    Returns:
        Free for missing eligibility, disabled billing or the system tenant.
        Paid capacity requires matching tiers and a current subscription
        or an operator assignment.
    """
    if workspace.id == ANONYMOUS_WORKSPACE_ID:
        return resolve_plan()
    plan = resolve_plan(workspace.plan)
    if plan.id == "free":
        return plan
    sub = db.get(BillingSubscription, workspace.id)
    if sub is None:
        return plan
    if sub.plan == plan.id:
        if sub.status in {"active", "trialing"}:
            return plan
        if sub.status == "past_due" and sub.past_due_since is not None:
            clock = now or datetime.now(timezone.utc)
            if clock.tzinfo:
                clock = clock.astimezone(timezone.utc).replace(tzinfo=None)
            if clock < sub.past_due_since + timedelta(
                days=settings.BILLING_PAST_DUE_GRACE_DAYS
            ):
                return plan
    return resolve_plan()


# Heterogeneous asdict values and declaration kwargs share one catalog.
def catalog() -> dict[str, list[dict[str, Any]]]:
    """Describe plan values and which declared features are enforced.

    Returns:
        Serializable plan records and feature declarations. Planned limits
        mirror Free and carry no pricing or assignment commitment.
    """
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
    """Build a capacity refusal for resources released by removal.

    Args:
        name: Limit identifier to expose to the client.

    Returns:
        An HTTP 402 exception with the affected Free plan limit.
    """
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


def enforce_daily(plan: Plan, used: int, count: int, now: datetime) -> None:
    """Check a proposed batch against the creator’s remaining UTC day.

    Args:
        plan: Effective policy for the destination workspace.
        used: Creations already charged across workspaces today.
        count: Additional links requested.
        now: UTC instant used to calculate the reset delay.

    Raises:
        HTTPException: Exceeding the limit returns 429 with Retry-After in
            seconds through the next midnight, rounded down plus one.
    """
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
    """Check proposed additions without changing the workspace inventory.

    Args:
        plan: Effective workspace policy.
        used: Existing non-deleted links, including archived rows.
        count: Number of additional links requested.

    Raises:
        HTTPException: The resulting stock would exceed capacity (402).
    """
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


def stock_count(
    db: Session,
    model: type[URL | WorkspaceMember | WorkspaceInvite | APIKey],
    workspace_id: str,
    *filters: ColumnElement[bool],
) -> int:
    """Count a single tenant’s rows under additional eligibility predicates.

    Args:
        db: Session reading current inventory without reserving capacity.
        model: Workspace-owned resource to count.
        workspace_id: Required tenant constraint for the query.
        *filters: Additional SQL conditions applied together.

    Returns:
        Number of matching rows, including zero for an empty workspace.
    """
    return int(
        db.scalar(
            select(func.count())
            .select_from(model)
            .where(model.workspace_id == workspace_id, *filters)
        )
        or 0
    )


def link_count(db: Session, workspace_id: str) -> int:
    """Count non-deleted links, including archived and expired ones."""
    return stock_count(db, URL, workspace_id, URL.deleted_at.is_(None))


def member_count(db: Session, workspace_id: str) -> int:
    # Pending invitations reserve slots; otherwise invites bypass the
    # addition cap.
    """Count memberships and outstanding invitations against the same cap."""
    return stock_count(db, WorkspaceMember, workspace_id) + stock_count(
        db, WorkspaceInvite, workspace_id
    )


def key_count(db: Session, workspace_id: str) -> int:
    """Count unrevoked workspace keys regardless of recent use."""
    return stock_count(db, APIKey, workspace_id, APIKey.revoked_at.is_(None))


def enforce_members(db: Session, workspace: Workspace) -> None:
    """Check room for one more member or invitation.

    Args:
        db: Session in which the caller serializes membership changes.
        workspace: Authorized tenant whose plan sets the limit.

    Raises:
        HTTPException: Members and invitations fill the available slots (402).
    """
    if member_count(db, workspace.id) >= effective_plan(db, workspace).members:
        raise limit_error("members")


def enforce_api_keys(db: Session, workspace: Workspace) -> None:
    """Check capacity for one new credential without revoking existing keys.

    Args:
        db: Issuing session holding the workspace lock.
        workspace: Tenant whose unrevoked keys consume slots.

    Raises:
        HTTPException: No key slot remains under the current plan (402).
    """
    if key_count(db, workspace.id) >= effective_plan(db, workspace).api_keys:
        raise limit_error("api_keys")


def enforce_bulk_rows(count: int, plan: Plan | None = None) -> None:
    """Validate the size of a single import independently of daily usage.

    Args:
        count: Submitted row count before individual validation.
        plan: Policy override, defaulting to the effective Free plan.

    Raises:
        ValueError: The batch is empty or exceeds the row limit.
    """
    plan = plan or resolve_plan()
    if not 1 <= count <= plan.bulk_rows:
        # Preserve the existing request-validation contract (422).
        raise ValueError("Invalid bulk row count")


def enforce_bulk_enabled(plan: Plan | None = None) -> None:
    """Gate both import previews and writes before row processing.

    Args:
        plan: Policy snapshot, resolved from Free when omitted.

    Raises:
        HTTPException: Imports are paused (503) with a retry delay.
    """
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
    """Check permission to set or replace a password under the plan.

    Args:
        plan: Effective policy, defaulting to Free.

    Raises:
        HTTPException: Password setting is disabled (503). The response
            includes a retry delay and forbids caching.
    """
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
    """Commit an operator plan assignment and its previous value together.

    The caller controls operator access. The row is locked before assignment.
    Repeating an assignment still appends an audit entry.

    Args:
        db: Operator session committed on success.
        workspace_id: Target tenant identifier.
        plan_id: Exact active catalog identifier.

    Raises:
        ValueError: Unknown or planned policy, missing tenant or protected
            workspace. The caller must release any transaction on failure.
    """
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
    if (
        plan_id != "free"
        and db.get(BillingSubscription, workspace.id) is not None
    ):
        raise ValueError("Operator comps require no subscription history")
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
    """Usage and limit for one resource. Usage may be unavailable."""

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
    """A plan identifier and whether the plan is active or planned."""

    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    status: Literal["active", "planned"]


class DeclaredView(BaseModel):
    """A feature and whether its limit is currently enforced."""

    model_config = ConfigDict(extra="forbid", strict=True)
    name: str
    enforced: bool = False
    status: Literal["active", "planned"] = "planned"


class AttributionCounts(BaseModel):
    """Link counts grouped by creation source, including unknown origins."""

    human: int = 0
    api: int = 0
    agent: int = 0
    unknown: int = 0


class WorkspaceUsage(BaseModel):
    """The workspace plan, usage limits and link counts by creation source."""

    attribution: AttributionCounts
    model_config = ConfigDict(extra="forbid", strict=True)
    plan: PlanView
    meters: list[Meter]
    plans: list[PlanView]
    declared: list[DeclaredView]


def workspace_usage(
    db: Session, principal: Principal, workspace: Workspace
) -> WorkspaceUsage:
    """Read workspace stock and the current creator’s daily allowance.

    The caller checks membership and supplies a matching workspace. These
    separate reads reserve no capacity and do not commit. For key access,
    the daily count belongs to the key creator across all workspaces.

    Args:
        db: Read session for current counts and the key owner lookup.
        principal: Authorized user or credential requesting the breakdown.
        workspace: Tenant whose plan, links and profile are measured.

    Returns:
        Usage meters, plan catalog and non-deleted link origins. Daily usage
        is unavailable without an owner. The bulk meter resets per request.
    """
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
    plan = effective_plan(db, workspace)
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

    def meter(
        name: Literal[
            "daily_links",
            "workspace_links",
            "members",
            "api_keys",
            "bulk_rows",
            "bio_pages",
            "bio_links",
        ],
        used: int | None,
        limit: int,
        unit: str,
        period: Literal["UTC day", "stock", "request"] = "stock",
        resets_at: datetime | None = None,
    ) -> Meter:
        """Pair a count with the unit and reset schedule used by the client."""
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


def enforce_bio_limits(plan: Plan, links: int, existing: bool) -> None:
    """Check profile creation and replacement against separate limits.

    Args:
        plan: Effective workspace policy.
        links: Number of entries in the replacement profile.
        existing: Whether a page already occupies the workspace slot.

    Raises:
        HTTPException: The plan disallows a new page or the submitted list
            exceeds the entry allowance (402).
    """
    if not existing and plan.bio_pages < 1:
        raise limit_error("bio_pages")
    if links > plan.bio_links:
        raise limit_error("bio_links")
