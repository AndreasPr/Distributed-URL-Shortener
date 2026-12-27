"""Serialize signed Stripe deliveries and operator refreshes by customer.

Only provider reads can supply subscription terms. Receipts never contain
event bodies and can survive an interrupted delivery.
"""

from collections.abc import Callable
from datetime import datetime
from datetime import timezone
import logging
from threading import Lock
from uuid import UUID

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

# Coalesce simultaneous redeliveries locally. The receipt remains the
# cross-process authority. Never retain a lock for every historical event.
_DELIVERIES = tuple(Lock() for _ in range(128))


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
    data = _read_subscription(client, identifier, kind)
    return _apply(db, customer, identifier, kind, data, now)


def _read_subscription(
    client: sc.BillingClient, identifier: str, kind: str
) -> sc.Payload | None:
    """Only a signed deletion may use locally recorded terms on a 404."""
    try:
        return client.retrieve_subscription(identifier)
    except sc.SubscriptionMissing:
        if kind != "customer.subscription.deleted":
            raise
        return None


def _apply(
    db: Session,
    customer: BillingCustomer,
    identifier: str,
    kind: str,
    data: sc.Payload | None,
    now: datetime | None,
) -> str:
    """Check ownership and ordering before staging the verified transition."""
    tenant = customer.workspace_id
    old = db.get(BillingSubscription, tenant, populate_existing=True)
    previous = old.status if old else None
    deleting = kind == "customer.subscription.deleted"
    if data is None:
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


def _recover(client: sc.BillingClient, customer_id: str) -> str | None:
    """Only trust the workspace UUID on the retrieved customer itself."""
    record = client.retrieve_customer(customer_id)
    metadata = record.get("metadata")
    value = metadata.get("workspace_id") if isinstance(metadata, dict) else None
    if (
        record.get("id") != customer_id
        or record.get("deleted")
        or record.get("livemode", config.settings.STRIPE_MODE == "live")
        is not (config.settings.STRIPE_MODE == "live")
        or not isinstance(value, str)
    ):
        return None
    try:
        tenant = str(UUID(value))
    except ValueError:
        return None
    return None if tenant == identity.ANONYMOUS_WORKSPACE_ID else tenant


def _prepare(
    db: Session,
    event: sc.Payload,
    kind: str,
    client: sc.BillingClient | None,
    now: datetime | None,
) -> Callable[[], str]:
    """Fetch outside transactions and defer writes until receipt recheck."""
    if event["livemode"] is not (config.settings.STRIPE_MODE == "live"):
        logger.warning("Stripe event mode mismatch")
        return lambda: "mode_mismatch"
    data = event.get("data")
    obj = data.get("object") if isinstance(data, dict) else None
    if kind not in metrics.WEBHOOK_TYPES or not isinstance(obj, dict):
        return lambda: "ignored"
    customer_id = _id(obj.get("customer"))
    if not customer_id:
        return lambda: "unknown_customer"
    gateway = client or sc.StripeGateway()
    tenant = db.scalar(
        select(BillingCustomer.workspace_id).where(
            BillingCustomer.stripe_customer_id == customer_id
        )
    )
    recovering = tenant is None
    if recovering:
        db.rollback()
        tenant = _recover(gateway, customer_id)
        if tenant is None or not db.get(identity.Workspace, tenant):
            return lambda: "unknown_customer"
        existing = db.get(BillingCustomer, tenant)
        if existing and existing.stripe_customer_id != customer_id:
            return lambda: "unknown_customer"
    if tenant is None:
        return lambda: "unknown_customer"
    workspace_id = tenant
    mismatch = (
        kind == "checkout.session.completed"
        and obj.get("client_reference_id") != workspace_id
    )
    identifier = _subscription(kind, obj)
    version = select(BillingSubscription.updated_at).where(
        BillingSubscription.workspace_id == workspace_id
    )
    before = db.scalar(version)
    db.rollback()
    snapshot = (
        _read_subscription(gateway, identifier, kind)
        if identifier and not mismatch
        else None
    )

    def apply() -> str:
        """Serialize mapping and state writes with checkout and sync."""
        # Match reconcile's customer-before-workspace order for known rows.
        customer = db.get(
            BillingCustomer,
            workspace_id,
            with_for_update=True,
            populate_existing=True,
        )
        if not db.get(
            identity.Workspace,
            workspace_id,
            with_for_update=True,
            populate_existing=True,
        ):
            return "unknown_customer"
        if recovering and customer is None:
            insert = (
                sqlite_insert
                if db.get_bind().dialect.name == "sqlite"
                else pg_insert
            )
            db.execute(
                insert(BillingCustomer)
                .values(
                    workspace_id=workspace_id, stripe_customer_id=customer_id
                )
                .on_conflict_do_nothing()
            )
            customer = db.get(
                BillingCustomer, workspace_id, populate_existing=True
            )
        if customer is None or customer.stripe_customer_id != customer_id:
            return "unknown_customer"
        if mismatch:
            return _mismatch(db, workspace_id)
        if not identifier:
            return "ignored"
        if db.scalar(version) != before:
            raise sc.BillingUnavailable("Subscription changed during lookup")
        return _apply(db, customer, identifier, kind, snapshot, now)

    return apply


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
    with _DELIVERIES[hash(identifier) % len(_DELIVERIES)]:
        current = db.get(StripeEvent, identifier, populate_existing=True)
        if current and current.processed_at is not None:
            db.rollback()
            return "duplicate"
        apply = _prepare(db, event, kind, client, now)
        receipt = db.get(
            StripeEvent,
            identifier,
            with_for_update=True,
            populate_existing=True,
        )
        if receipt is None:
            raise RuntimeError("Missing receipt")
        if receipt.processed_at is not None:
            db.rollback()
            return "duplicate"
        outcome = apply()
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
