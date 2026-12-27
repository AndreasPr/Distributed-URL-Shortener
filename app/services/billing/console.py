"""Project local workspace entitlements and Stripe invoices for the console.

The API authorizes the workspace before calling these operations. Sync
uses the same verified subscription transition as webhook delivery.
"""

from dataclasses import asdict
from datetime import datetime
from datetime import timedelta
from datetime import timezone
import hashlib
import re
import time
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import config
from app.models import billing
from app.models import identity
from app.models import trust
from app.schemas import billing as schema
from app.services import entitlements
from app.services.billing import state
from app.services.billing import stripe_client as provider


def _utc(value: datetime | None) -> datetime | None:
    """Mark naive UTC database timestamps for unambiguous JSON output."""
    return value.replace(tzinfo=timezone.utc) if value else None


def _catalog() -> list[schema.PaidPlan]:
    """Project active offers without sending Stripe identifiers."""
    offers = []
    for plan in entitlements.plans().values():
        if plan.id not in ("pro", "team") or plan.status != "active":
            continue
        fields = asdict(plan)
        fields.pop("status")
        fields["prices"] = [
            {"interval": p.interval, "currency": p.currency, "amount": p.amount}
            for p in entitlements.prices()
            if p.plan == plan.id
        ]
        offers.append(schema.PaidPlan.model_validate(fields))
    return offers


def summary(
    db: Session, workspace: identity.Workspace, *, now: datetime | None = None
) -> schema.BillingSummary:
    """Read local access without a provider round trip.

    Args:
        db: Request session scoped by the caller.
        workspace: Tenant visible to an owner or administrator.
        now: Optional UTC clock for evaluating grace eligibility.

    Returns:
        Stored and effective plans, plus billing details only when enabled.
    """
    effective = entitlements.effective_plan(db, workspace, now=now)
    if not config.settings.BILLING_ENABLED:
        return schema.BillingSummary(
            enabled=False, plan=workspace.plan, effective_plan=effective.id
        )
    sub = db.get(billing.BillingSubscription, workspace.id)
    since = (
        _utc(sub.past_due_since) if sub and sub.status == "past_due" else None
    )
    grace = timedelta(days=config.settings.BILLING_PAST_DUE_GRACE_DAYS)
    return schema.BillingSummary.model_validate(
        dict(
            enabled=True,
            checkout_paused=config.settings.BILLING_CHECKOUT_PAUSED,
            plan=workspace.plan,
            effective_plan=effective.id,
            mode=config.settings.STRIPE_MODE,
            status=sub.status if sub else None,
            interval=sub.billing_interval if sub else None,
            current_period_end=_utc(sub.current_period_end) if sub else None,
            cancel_at_period_end=sub.cancel_at_period_end if sub else False,
            past_due_since=since,
            grace_ends_at=since + grace if since else None,
            plans=_catalog(),
            has_customer=db.get(billing.BillingCustomer, workspace.id)
            is not None,
        )
    )


def _conflict(code: str, message: str) -> HTTPException:
    """Return a stable business error without provider identifiers."""
    return HTTPException(409, detail={"code": code, "message": message})


def _session_url(result: provider.Payload, host: str) -> schema.BillingURL:
    """Reject unexpected session destinations before auditing success."""
    url = result.get("url")
    if not isinstance(url, str) or not url.startswith("https://" + host + "/"):
        raise provider.BillingError("Invalid session")
    return schema.BillingURL(url=url)


def checkout(
    db: Session,
    workspace: identity.Workspace,
    owner: identity.User,
    choice: schema.CheckoutRequest,
    client: provider.BillingClient,
) -> schema.BillingURL:
    """Start a single-item checkout for a locked workspace.

    Args:
        db: Session releasing the workspace lock before both remote calls.
        workspace: Owner's tenant, locked before customer lookup.
        owner: Verified recipient of future invoices.
        choice: Validated tier and interval without client price data.
        client: Stripe adapter or test double.

    Returns:
        Temporary hosted checkout URL after mapping and audit commit.

    Raises:
        HTTPException: Checkout paused or a managed subscription exists.
        BillingError: Provider refusal or invalid configuration.
        SQLAlchemyError: Persistence failed. Retry with the same logical key.
    """
    if config.settings.BILLING_CHECKOUT_PAUSED:
        raise HTTPException(
            503,
            detail={
                "code": "billing_checkout_paused",
                "message": "New subscriptions are temporarily unavailable.",
            },
        )
    sub = db.get(billing.BillingSubscription, workspace.id)
    if sub and sub.status in {"active", "trialing", "past_due"}:
        raise _conflict(
            "billing_already_subscribed",
            "Use the billing portal to change your subscription.",
        )
    price = next(
        (
            p
            for p in entitlements.prices()
            if (p.plan, p.interval) == (choice.plan, choice.interval)
        ),
        None,
    )
    if price is None:
        raise provider.BillingMisconfigured("Missing offer")
    window = int(time.time()) // 600
    key = hashlib.sha256(
        f"{workspace.id}:{price.price_id}:{window}".encode()
    ).hexdigest()
    customer = db.get(billing.BillingCustomer, workspace.id)
    # Commit expires ORM attributes. Snapshot every input before releasing
    # the caller's workspace lock, including the audit actor.
    tenant, name, actor, email = (
        workspace.id,
        workspace.name,
        owner.id,
        owner.email,
    )
    identifier = customer.stripe_customer_id if customer else None
    db.commit()
    if identifier is None:
        result = client.create_customer(
            tenant, "customer:" + tenant, email=email, workspace_name=name
        )
        value = result.get("id")
        if not isinstance(value, str) or not value:
            raise provider.BillingError("Invalid customer")
        identifier = value
    session = _session_url(
        client.create_checkout(tenant, identifier, price.price_id, key),
        "checkout.stripe.com",
    )
    db.execute(
        select(identity.Workspace.id)
        .where(identity.Workspace.id == tenant)
        .with_for_update()
    ).scalar_one()
    stored = db.get(billing.BillingCustomer, tenant, populate_existing=True)
    if stored is None:
        try:
            with db.begin_nested():
                db.add(
                    billing.BillingCustomer(
                        workspace_id=tenant, stripe_customer_id=identifier
                    )
                )
                db.flush()
        except IntegrityError:
            stored = db.get(
                billing.BillingCustomer, tenant, populate_existing=True
            )
            if stored is None:
                raise
    # Never hand out a session belonging to a different customer.
    if stored and stored.stripe_customer_id != identifier:
        raise provider.BillingUnavailable("Customer mapping changed")
    db.add(
        trust.AuditLog(
            workspace_id=tenant,
            actor_id=actor,
            action="billing.checkout_started",
            details=choice.model_dump(),
        )
    )
    db.commit()
    return session


def portal(
    db: Session, workspace_id: str, actor: str, client: provider.BillingClient
) -> schema.BillingURL:
    """Create a fresh portal session and commit an identifier-free audit.

    Args:
        db: Request session for the authorized tenant.
        workspace_id: Tenant owning the customer mapping.
        actor: Verified owner opening the portal.
        client: Provider transport.

    Returns:
        The temporary portal URL.

    Raises:
        HTTPException: The tenant has no customer mapping.
        BillingError: Provider could not open the session.
    """
    customer = db.get(billing.BillingCustomer, workspace_id)
    if customer is None:
        raise _conflict("billing_no_customer", "No billing customer exists.")
    session = _session_url(
        client.create_portal(customer.stripe_customer_id, str(uuid4())),
        "billing.stripe.com",
    )
    db.add(
        trust.AuditLog(
            workspace_id=workspace_id,
            actor_id=actor,
            action="billing.portal_opened",
            details={},
        )
    )
    db.commit()
    return session


def invoices(
    db: Session,
    workspace_id: str,
    client: provider.BillingClient,
    limit: int,
    starting_after: str | None,
) -> schema.InvoicePage:
    """Fetch one customer-scoped page and discard private invoice fields.

    Args:
        db: Authorized request session.
        workspace_id: Tenant selected from the session.
        client: Provider transport.
        limit: Maximum number of records, validated by the API.
        starting_after: Optional invoice cursor.

    Returns:
        A minimal invoice list with the last ID only when another page exists.

    Raises:
        BillingError: Invalid provider shape or failed request.
    """
    customer = db.get(billing.BillingCustomer, workspace_id)
    if customer is None:
        return schema.InvoicePage(items=[], has_more=False, next_cursor=None)
    response = client.list_invoices(
        customer.stripe_customer_id, limit, starting_after
    )
    data = response.get("data")
    more = response.get("has_more")
    if (
        not isinstance(data, list)
        or type(more) is not bool
        or len(data) > limit
        or (more and not data)
    ):
        raise provider.BillingError("Invalid invoice page")
    items = []
    for row in data:
        if not isinstance(row, dict):
            raise provider.BillingError("Invalid invoice")
        try:
            invoice = schema.Invoice.model_validate(
                {k: row.get(k) for k in schema.Invoice.model_fields}
            )
        except ValidationError:
            raise provider.BillingError("Invalid invoice") from None
        if not re.fullmatch(r"in_[A-Za-z0-9]{1,100}", invoice.id):
            raise provider.BillingError("Invalid invoice")
        for url in (invoice.hosted_invoice_url, invoice.invoice_pdf):
            if url and not url.startswith(
                ("https://invoice.stripe.com/", "https://pay.stripe.com/")
            ):
                raise provider.BillingError("Invalid invoice URL")
        items.append(invoice)
    return schema.InvoicePage(
        items=items, has_more=more, next_cursor=items[-1].id if more else None
    )


def _choose(page: provider.Payload, customer: str) -> provider.Payload | None:
    """Rank eligible contracts first, preserving provider order on ties."""
    rows = page.get("data")
    if not isinstance(rows, list) or page.get("has_more"):
        raise provider.BillingError("Incomplete subscription list")
    best = None
    rank = (False, -1)
    for row in rows:
        if not isinstance(row, dict) or row.get("customer") != customer:
            raise provider.BillingError("Invalid subscription association")
        created = row.get("created")
        status = row.get("status")
        if (
            type(created) is not int
            or created < 0
            or not isinstance(status, str)
        ):
            raise provider.BillingError("Invalid subscription data")
        priority = (status in {"active", "trialing", "past_due"}, created)
        if priority > rank:
            rank = priority
            best = row
    return best


def sync(
    db: Session, workspace_id: str, actor: str, client: provider.BillingClient
) -> schema.BillingSummary:
    """Repair a missed delivery without holding a transaction across Stripe.

    Args:
        db: Owner request session. Commits the read phase before network I/O.
        workspace_id: Authorized tenant with a customer mapping.
        actor: Verified human requesting the refresh.
        client: Provider transport or offline test double.

    Returns:
        Local summary after applying current terms. A racing local update
        wins over the in-flight snapshot.

    Raises:
        HTTPException: Checkout has not yet created a customer.
        BillingError: Provider failure, malformed terms or mapping change.
    """
    mapping = db.get(billing.BillingCustomer, workspace_id)
    if mapping is None:
        raise _conflict("billing_no_customer", "No billing customer exists.")
    customer = mapping.stripe_customer_id
    version = select(billing.BillingSubscription.updated_at).where(
        billing.BillingSubscription.workspace_id == workspace_id
    )
    before = db.scalar(version)
    db.commit()

    selected = _choose(client.list_subscriptions(customer, 100), customer)

    tenant = db.execute(
        select(identity.Workspace)
        .where(identity.Workspace.id == workspace_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()
    current = db.get(
        billing.BillingCustomer, workspace_id, populate_existing=True
    )
    if current is None or current.stripe_customer_id != customer:
        raise provider.BillingUnavailable("Customer mapping changed")
    # A webhook or a second sync may have committed during pagination.
    if selected is not None and before == db.scalar(version):
        try:
            outcome = state.apply_subscription(db, workspace_id, selected)
        except ValueError:
            raise provider.BillingError(
                "Invalid subscription snapshot"
            ) from None
        if outcome == "changed":
            db.add(
                trust.AuditLog(
                    workspace_id=workspace_id,
                    actor_id=actor,
                    action="billing.sync_requested",
                    details={},
                )
            )
    result = summary(db, tenant)
    db.commit()
    return result
