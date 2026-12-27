"""Apply a verified subscription snapshot to a locked workspace.

The caller authenticates the event, associates the customer, and commits
this transaction with the event receipt. No Stripe request occurs here.
"""

from datetime import datetime
from datetime import timezone
import re
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import config
from app.models import billing
from app.models import identity
from app.models import trust
from app.services import entitlements


def transition(
    status: str, paid: str, previous: str, since: datetime | None, now: datetime
) -> tuple[str, datetime | None]:
    """Compute stored tier and delinquency start without database access.

    Args:
        status: Current provider state.
        paid: Tier mapped from the recurring item.
        previous: Stored workspace tier before the event.
        since: Existing delinquency start in UTC, if any.
        now: UTC observation time.

    Returns:
        Stored tier and optional grace anchor. A failed first payment
        cannot grant a new tier. Effective access checks expiry on read.

    Raises:
        ValueError: The provider state is unknown.
    """
    if status in {"active", "trialing"}:
        return paid, None
    if status == "past_due":
        return previous, since or now
    if status in {
        "canceled",
        "unpaid",
        "incomplete_expired",
        "incomplete",
        "paused",
    }:
        return "free", None
    raise ValueError("Unknown subscription status")


def apply_subscription(
    db: Session,
    workspace_id: str,
    data: dict[str, object],
    *,
    now: datetime | None = None,
) -> Literal["disabled", "rejected", "unchanged", "changed"]:
    """Stage a single-item subscription and audit in the caller transaction.

    Args:
        db: Session that retains the workspace lock until commit or rollback.
        workspace_id: Verified tenant associated with the provider customer.
        data: Trusted subscription snapshot from the pinned API.
        now: Optional UTC observation time for deterministic grace periods.

    Returns:
        Disabled or unchanged for no writes. Commit a rejected result to
        retain its audit. Changed stages both rows and a transition record.

    Raises:
        ValueError: Invalid workspace, provider shape, mode or status.
        SQLAlchemyError: Lock, constraint or flush failure. Caller rolls back.
    """
    if not config.settings.BILLING_ENABLED:
        return "disabled"
    clock = now or datetime.now(timezone.utc)
    if clock.tzinfo:
        clock = clock.astimezone(timezone.utc).replace(tzinfo=None)
    identifier = data.get("id")
    status = data.get("status")
    cancel = data.get("cancel_at_period_end", False)
    items = data.get("items")
    rows = items.get("data") if isinstance(items, dict) else None
    if (
        not isinstance(identifier, str)
        or not re.fullmatch("sub_[a-zA-Z0-9]{1,96}", identifier)
        or not isinstance(status, str)
        or not isinstance(cancel, bool)
        or not isinstance(rows, list)
        or len(rows) != 1
        or not isinstance(rows[0], dict)
        or data.get("livemode", False)
        is not (config.settings.STRIPE_MODE == "live")
    ):
        raise ValueError("Invalid subscription snapshot")
    item = rows[0]
    raw = item.get("price")
    price_id = raw.get("id") if isinstance(raw, dict) else raw
    price = next(
        (p for p in entitlements.prices() if p.price_id == price_id), None
    )
    tenant = db.scalar(
        select(identity.Workspace)
        .where(identity.Workspace.id == workspace_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if tenant is None or workspace_id == identity.ANONYMOUS_WORKSPACE_ID:
        raise ValueError("Invalid billing workspace")
    if price is None:
        db.add(
            trust.AuditLog(
                workspace_id=workspace_id,
                action="billing.unknown_price",
                target=workspace_id,
            )
        )
        db.flush()
        return "rejected"
    end = item.get("current_period_end", data.get("current_period_end"))
    if type(end) is not int or not 0 < end < 253402300800:
        raise ValueError("Invalid subscription period")
    period = datetime.fromtimestamp(end, timezone.utc).replace(tzinfo=None)
    sub = db.get(
        billing.BillingSubscription, workspace_id, populate_existing=True
    )
    old_plan = tenant.plan
    plan, since = transition(
        status, price.plan, old_plan, sub.past_due_since if sub else None, clock
    )
    if sub and (
        sub.stripe_subscription_id == identifier
        and sub.status == status
        and sub.stripe_price_id == price.price_id
        and sub.plan == price.plan
        and sub.billing_interval == price.interval
        and sub.current_period_end == period
        and sub.cancel_at_period_end == cancel
        and sub.past_due_since == since
        and old_plan == plan
    ):
        return "unchanged"
    if sub is None:
        sub = billing.BillingSubscription(workspace_id=workspace_id)
        db.add(sub)
    db.add(
        trust.AuditLog(
            workspace_id=workspace_id,
            action="billing.subscription_changed",
            target=workspace_id,
            details={
                "old_plan": old_plan,
                "new_plan": plan,
                "old_interval": sub.billing_interval,
                "new_interval": price.interval,
                "old_status": sub.status,
                "new_status": status,
            },
        )
    )
    tenant.plan = plan
    sub.stripe_subscription_id = identifier
    sub.stripe_price_id = price.price_id
    sub.plan = price.plan
    sub.billing_interval = price.interval
    sub.status = status
    sub.current_period_end = period
    sub.cancel_at_period_end = cancel
    sub.past_due_since = since
    sub.updated_at = clock
    db.flush()
    return "changed"
