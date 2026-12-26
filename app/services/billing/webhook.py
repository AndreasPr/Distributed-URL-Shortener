"""Serialize signed Stripe deliveries and operator refreshes by customer.

Only provider reads can supply subscription terms. Receipts never contain
event bodies and can survive an interrupted delivery.
"""

from datetime import datetime
from datetime import timezone
import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core import config
from app.models import identity
from app.models.billing import BillingCustomer
from app.models.billing import BillingSubscription
from app.models.billing import StripeEvent
from app.models.trust import AuditLog
from app.observability import metrics
from app.services import entitlements
from app.services.billing import state
from app.services.billing import stripe_client as sc

logger = logging.getLogger(__name__)


def _id(value: object) -> str:
    """Accept a provider reference or an expanded object."""
    if isinstance(value, dict):
        value = value.get("id")
    return value if isinstance(value, str) else ""


def _subscription(kind: str, obj: sc.Payload) -> str:
    """Support invoice parent references and older invoice snapshots."""
    if kind.startswith("customer.subscription."):
        return _id(obj.get("id"))
    parent = obj.get("parent")
    details = (
        parent.get("subscription_details") if isinstance(parent, dict) else None
    )
    if isinstance(details, dict):
        return _id(details.get("subscription"))
    return _id(obj.get("subscription"))


def _mismatch(db: Session, tenant: str) -> str:
    """Record a failed association without copying untrusted identifiers."""
    db.add(AuditLog(workspace_id=tenant, action="billing.rejected_mismatch"))
    return "rejected_mismatch"


def _cancelled(sub: BillingSubscription) -> sc.Payload:
    """Retain previously verified terms when Stripe confirms deletion."""
    return dict(
        id=sub.stripe_subscription_id,
        status="canceled",
        livemode=config.settings.STRIPE_MODE == "live",
        current_period_end=int(
            sub.current_period_end.replace(tzinfo=timezone.utc).timestamp()
        ),
        items={"data": [{"price": sub.stripe_price_id}]},
    )


def _refresh(
    db: Session,
    customer: BillingCustomer,
    identifier: str,
    kind: str,
    client: sc.BillingClient,
    now: datetime | None,
) -> str:
    """Read under the customer lock before acquiring the workspace lock."""
    tenant = customer.workspace_id
    old = db.get(BillingSubscription, tenant, populate_existing=True)
    previous = old.status if old else None
    deleting = kind == "customer.subscription.deleted"
    try:
        data = client.retrieve_subscription(identifier)
    except sc.SubscriptionMissing:
        if not deleting:
            raise
        if not old or old.stripe_subscription_id != identifier:
            return "ignored"
        data = _cancelled(old)
    else:
        if (
            data.get("id") != identifier
            or _id(data.get("customer")) != customer.stripe_customer_id
        ):
            return _mismatch(db, tenant)
        if deleting:
            data = {**data, "status": "canceled"}
    # A delayed cancellation for an earlier contract cannot downgrade its
    # replacement. A canceled subscription cannot be reactivated in place.
    if (
        old
        and old.stripe_subscription_id != identifier
        and (
            old.status in {"active", "trialing", "past_due"}
            or data["status"] == "canceled"
        )
    ):
        return "ignored"
    if (
        old
        and old.stripe_subscription_id == identifier
        and previous == "canceled"
        and data["status"] != "canceled"
    ):
        return "ignored"
    result = state.apply_subscription(db, tenant, data, now=now)
    if result == "rejected":
        return "rejected_unknown_price"
    if result == "changed" and previous != data["status"]:
        action = None
        if kind == "invoice.payment_failed" and data["status"] == "past_due":
            action = "billing.payment_failed"
        elif (
            kind == "invoice.paid"
            and previous == "past_due"
            and data["status"] == "active"
        ):
            action = "billing.payment_recovered"
        if action:
            db.add(AuditLog(workspace_id=tenant, action=action))
    return result


def _handle(
    db: Session,
    event: sc.Payload,
    kind: str,
    client: sc.BillingClient | None,
    now: datetime | None,
) -> str:
    """Resolve the signed customer before spending a provider request."""
    if event["livemode"] is not (config.settings.STRIPE_MODE == "live"):
        logger.warning("Stripe event mode mismatch")
        return "mode_mismatch"
    if kind not in metrics.WEBHOOK_TYPES:
        return "ignored"
    data = event.get("data")
    obj = data.get("object") if isinstance(data, dict) else None
    if not isinstance(obj, dict):
        return "ignored"
    customer = db.scalar(
        select(BillingCustomer)
        .where(BillingCustomer.stripe_customer_id == _id(obj.get("customer")))
        .with_for_update()
    )
    if customer is None:
        return "unknown_customer"
    if (
        kind == "checkout.session.completed"
        and obj.get("client_reference_id") != customer.workspace_id
    ):
        return _mismatch(db, customer.workspace_id)
    identifier = _subscription(kind, obj)
    if not identifier:
        return "ignored"
    return _refresh(
        db, customer, identifier, kind, client or sc.StripeGateway(), now
    )


def process(
    db: Session,
    event: sc.Payload,
    *,
    client: sc.BillingClient | None = None,
    now: datetime | None = None,
) -> str:
    """Claim a verified envelope and atomically commit its effects.

    Args:
        db: Dedicated session. Roll back on failure before returning it.
        event: Signed event with validated ID, type and mode.
        client: Optional offline provider adapter.
        now: Optional UTC observation time for grace calculations.

    Returns:
        Fixed outcome for local metrics. Duplicate receipts stay unchanged.

    Raises:
        BillingError: Provider lookup failed and the receipt stays pending.
        SQLAlchemyError: Receipt or state could not be persisted.
    """
    identifier = str(event["id"])
    kind = str(event["type"])
    insert = (
        sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    )
    db.execute(
        insert(StripeEvent)
        .values(
            event_id=identifier, event_type=kind, livemode=event["livemode"]
        )
        .on_conflict_do_nothing(index_elements=["event_id"])
    )
    db.commit()
    receipt = db.get(
        StripeEvent, identifier, with_for_update=True, populate_existing=True
    )
    if receipt is None:
        raise RuntimeError("Missing receipt")
    if receipt.processed_at is not None:
        db.rollback()
        return "duplicate"
    outcome = _handle(db, event, kind, client, now)
    receipt.processed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    receipt.outcome = outcome
    db.commit()
    return outcome


class _Preview(Session):
    """Stage the real state transition without DML or sequence consumption.

    Only used on a separate read session that is rolled back after each
    tenant. Dirty objects stay in its identity map for effective-plan reads.
    """

    def flush(self, objects: object = None) -> None:
        """Leave the proposed changes in memory until rollback."""
        return


def reconcile(
    db: Session,
    workspace: str | None,
    *,
    dry_run: bool,
    client: sc.BillingClient | None = None,
    now: datetime | None = None,
) -> None:
    """Refresh known subscriptions and print only tenant IDs and decisions.

    Args:
        db: Operator session with one transaction per subscription.
        workspace: Optional tenant UUID filter.
        dry_run: Stage changes in memory without flushing them.
        client: Optional offline provider adapter.
        now: Optional UTC clock for effective access.

    Raises:
        BillingError: Disabled configuration or unavailable subscription.
    """
    if not config.settings.BILLING_ENABLED:
        raise sc.BillingError("Billing disabled")
    if dry_run:
        with _Preview(bind=db.get_bind(), autoflush=False) as preview:
            _run(preview, workspace, True, client or sc.StripeGateway(), now)
    else:
        _run(db, workspace, False, client or sc.StripeGateway(), now)


def _run(
    db: Session,
    workspace: str | None,
    dry_run: bool,
    provider: sc.BillingClient,
    now: datetime | None,
) -> None:
    """Process a stable tenant list in separate customer transactions."""
    query = select(BillingSubscription.workspace_id).order_by(
        BillingSubscription.workspace_id
    )
    if workspace:
        query = query.where(BillingSubscription.workspace_id == workspace)
    tenants = list(db.scalars(query))
    changed = 0
    for tenant in tenants:
        customer = db.get(BillingCustomer, tenant, with_for_update=True)
        sub = db.get(BillingSubscription, tenant, populate_existing=True)
        if not customer or not sub:
            raise sc.BillingError("Missing billing association")
        outcome = _refresh(
            db, customer, sub.stripe_subscription_id, "reconcile", provider, now
        )
        from_workspace = db.get(identity.Workspace, tenant)
        if from_workspace is None:
            raise sc.BillingError("Missing workspace")
        effective = entitlements.effective_plan(db, from_workspace, now=now).id
        if dry_run:
            db.rollback()
        else:
            db.commit()
        changed += int(outcome == "changed")
        print(tenant, outcome, "effective", effective)
    print(
        "Preview" if dry_run else "Reconciled", len(tenants), "changed", changed
    )
