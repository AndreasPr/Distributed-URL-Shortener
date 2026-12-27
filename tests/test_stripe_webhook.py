"""Sign synthetic deliveries locally and stub all provider reads."""

from datetime import datetime
from datetime import timedelta
import hashlib
import hmac
import json
import sys
import time
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event as sql_event
from sqlalchemy.orm import Session

from app import cli
from app.core.config import settings
from app.db.database import get_db
from app.main import app
from app.models.billing import BillingCustomer
from app.models.billing import BillingSubscription
from app.models.billing import StripeEvent
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.observability import metrics
from app.services import data_rights
from app.services import entitlements
from app.services.billing import stripe_client as sc

PATH = "/webhooks/stripe"
CREATED = "customer.subscription.created"
UPDATED = "customer.subscription.updated"
DELETED = "customer.subscription.deleted"
CHECKOUT = "checkout.session.completed"
FAILED = "invoice.payment_failed"
PAID = "invoice.paid"


@pytest.fixture
def env(db_session, monkeypatch):
    db = db_session
    secret, customer, price = (uuid4().hex for _ in range(3))
    sub = "sub_" + uuid4().hex
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "test")
    monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", secret)
    monkeypatch.setattr(settings, "STRIPE_PRICE_PRO_MONTHLY", price)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    db.add(BillingCustomer(workspace_id=W, stripe_customer_id=customer))
    db.commit()
    client = Mock()
    monkeypatch.setattr(sc, "StripeGateway", lambda: client)
    snapshot = dict(
        id=sub,
        customer=customer,
        status="active",
        items={"data": [{"price": price}]},
        current_period_end=1900000000,
        livemode=False,
    )
    client.retrieve_subscription.return_value = snapshot
    http = TestClient(app)

    def event(kind=CREATED, **extra):
        obj = dict(
            id=sub,
            customer=customer,
            client_reference_id=W,
            subscription=sub,
            status="unpaid",
        )
        if kind.startswith("invoice."):
            obj.pop("subscription")
            obj["parent"] = {"subscription_details": {"subscription": sub}}
        obj.update(extra)
        return dict(
            id=uuid4().hex, type=kind, livemode=False, data={"object": obj}
        )

    def send(payload, *, age=0, key=secret, header=None, pad=0):
        body = json.dumps(payload).encode() + b" " * pad
        t = int(time.time()) - age
        digest = hmac.new(
            key.encode(), str(t).encode() + b"." + body, hashlib.sha256
        ).hexdigest()
        sig = f"t={t},v1={digest}" if header is None else header
        headers = {"Origin": settings.CORS_ORIGINS[0]}
        if sig:
            headers["Stripe-Signature"] = sig
        r = http.post(PATH, content=body, headers=headers)
        assert "access-control-allow-origin" not in r.headers
        if r.status_code == 200:
            assert r.json() == {"received": True}
        assert secret not in r.text and payload["id"] not in r.text
        return r

    def outcome(payload):
        assert send(payload).status_code == 200
        return db.get(StripeEvent, payload["id"]).outcome

    yield SimpleNamespace(**locals())
    http.close()


@pytest.mark.parametrize(
    "options",
    [dict(header=""), dict(header="invalid"), dict(age=350), dict(key="wrong")],
)
def test_signature(env, options, caplog):
    sentinel = uuid4().hex
    r = env.send(env.event(email=sentinel), **options)
    assert r.status_code == 400 and r.json() == {"error": "Invalid delivery"}
    assert env.db.query(StripeEvent).count() == 0
    assert not env.client.mock_calls
    assert sentinel not in caplog.text and env.secret not in caplog.text


def test_cap_disabled_mode(env, monkeypatch, caplog):
    payload = env.event()
    length = len(json.dumps(payload).encode())
    assert env.send(payload, pad=256 * 1024 - length + 1).status_code == 413
    monkeypatch.setattr(settings, "BILLING_ENABLED", False)
    r = env.send(payload)
    assert (
        r.status_code == 503
        and r.json()["detail"]["code"] == "billing_not_enabled"
    )
    assert env.db.query(StripeEvent).count() == 0
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    payload["livemode"] = True
    assert env.send(payload, pad=256 * 1024 - length + 1).status_code == 200
    assert env.db.get(StripeEvent, payload["id"]).outcome == "mode_mismatch"
    assert "mode mismatch" in caplog.text
    assert not env.client.mock_calls
    assert (
        env.http.options(
            PATH,
            headers={
                "Origin": settings.CORS_ORIGINS[0],
                "Access-Control-Request-Method": "POST",
            },
        ).status_code
        == 405
    )


def test_duplicate_recovery_order(env):
    payload = env.event(UPDATED)
    env.db.add(
        StripeEvent(event_id=payload["id"], event_type=UPDATED, livemode=False)
    )
    env.db.commit()
    assert env.outcome(payload) == "changed"
    count = metrics._webhook_counts[UPDATED, "duplicate"]._value.get()
    assert env.send(payload).status_code == 200
    assert (
        metrics._webhook_counts[UPDATED, "duplicate"]._value.get() == count + 1
    )
    env.client.retrieve_subscription.assert_called_once_with(env.sub)
    assert env.outcome(env.event()) == "unchanged"
    assert env.db.query(AuditLog).count() == 1
    assert env.outcome(env.event(DELETED)) == "changed"
    env.snapshot["status"] = "canceled"
    assert env.outcome(env.event(UPDATED)) == "unchanged"
    assert env.db.get(Workspace, W).plan == "free"


def test_missing_deleted(env):
    assert env.outcome(env.event()) == "changed"
    env.client.retrieve_subscription.side_effect = sc.SubscriptionMissing()
    assert env.outcome(env.event(DELETED)) == "changed"
    assert env.db.get(BillingSubscription, W).status == "canceled"


def test_associations(env):
    assert (
        env.outcome(env.event(CHECKOUT, client_reference_id=str(uuid4())))
        == "rejected_mismatch"
    )
    other = uuid4().hex
    env.client.retrieve_customer.return_value = {"id": other}
    assert env.outcome(env.event(customer=other)) == "unknown_customer"
    assert env.db.query(AuditLog).one().action == "billing.rejected_mismatch"
    env.client.retrieve_customer.assert_called_once_with(other)
    env.client.retrieve_subscription.assert_not_called()
    assert env.outcome(env.event(CHECKOUT)) == "changed"
    env.snapshot["customer"] = uuid4().hex
    assert env.outcome(env.event()) == "rejected_mismatch"
    env.snapshot["customer"] = env.customer
    env.snapshot["items"]["data"][0]["price"] = uuid4().hex
    assert env.outcome(env.event()) == "rejected_unknown_price"
    assert (
        env.db.query(AuditLog).filter_by(action="billing.unknown_price").count()
        == 1
    )
    assert env.db.get(Workspace, W).plan == "pro"


def test_payment_transitions(env):
    assert env.outcome(env.event()) == "changed"
    env.snapshot["status"] = "past_due"
    assert env.outcome(env.event(FAILED)) == "changed"
    assert env.outcome(env.event(FAILED)) == "unchanged"
    ws = env.db.get(Workspace, W)
    since = env.db.get(BillingSubscription, W).past_due_since
    end = since + timedelta(days=settings.BILLING_PAST_DUE_GRACE_DAYS)
    assert entitlements.effective_plan(env.db, ws, now=since).id == "pro"
    assert entitlements.effective_plan(env.db, ws, now=end).id == "free"
    env.snapshot["status"] = "active"
    assert env.outcome(env.event(PAID)) == "changed"
    assert env.outcome(env.event(PAID)) == "unchanged"
    assert entitlements.effective_plan(env.db, ws, now=end).id == "pro"
    for name in ("billing.payment_failed", "billing.payment_recovered"):
        assert env.db.query(AuditLog).filter_by(action=name).one().details == {}


@pytest.mark.parametrize(
    "exc,status",
    [(TimeoutError, 503), (sc.BillingUnavailable, 503), (RuntimeError, 500)],
)
def test_retry_private(env, exc, status, caplog):
    marker = uuid4().hex
    payload = env.event(email=marker)
    env.client.retrieve_subscription.side_effect = exc(marker)
    r = env.send(payload)
    assert r.status_code == status
    assert env.db.get(StripeEvent, payload["id"]).processed_at is None
    assert env.db.query(AuditLog).count() == 0
    for text in (marker, env.secret, env.customer, "v1="):
        assert text not in caplog.text + r.text
    if status == 500:
        assert "processing failed" in caplog.text
    env.client.retrieve_subscription.side_effect = None
    assert env.outcome(payload) == "changed"


def test_closed_labels(env):
    counter = metrics._webhook_counts["other", "ignored"]
    before = counter._value.get()
    assert env.outcome(env.event(uuid4().hex)) == "ignored"
    assert counter._value.get() == before + 1
    actual = {
        (s.labels["event_type"], s.labels["outcome"])
        for s in metrics._webhook_events.collect()[0].samples
    }
    assert actual == {
        (kind, outcome)
        for kind in (*metrics.WEBHOOK_TYPES, "other")
        for outcome in metrics.WEBHOOK_OUTCOMES
    }


def test_reconcile_cli(env, monkeypatch, capsys):
    assert env.outcome(env.event()) == "changed"
    env.snapshot["status"] = "past_due"
    monkeypatch.setattr(cli, "SessionLocal", lambda: Session(env.db.get_bind()))
    args = ["app.cli", "billing", "reconcile"]
    monkeypatch.setattr(sys, "argv", args + ["--dry-run", "--workspace", W])
    statements = []

    def record(conn, cursor, statement, params, context, many):
        statements.append(statement.split()[0].upper())

    engine = env.db.get_bind()
    sql_event.listen(engine, "before_cursor_execute", record)
    try:
        cli.main()
    finally:
        sql_event.remove(engine, "before_cursor_execute", record)
    assert set(statements) == {"SELECT"}
    assert env.db.get(BillingSubscription, W).status == "active"
    assert env.db.query(AuditLog).count() == 1
    env.db.rollback()
    monkeypatch.setattr(sys, "argv", args)
    cli.main()
    assert env.db.get(BillingSubscription, W).status == "past_due"
    output = capsys.readouterr().out
    assert (
        W in output
        and "Preview 1 changed 1" in output
        and "Reconciled 1 changed 1" in output
    )
    assert env.sub not in output and env.customer not in output


def test_retention(env):
    now = datetime.utcnow()
    for name, days, processed in [
        ("old", 91, now),
        ("recent", 89, now),
        ("pending", 100, None),
    ]:
        env.db.add(
            StripeEvent(
                event_id=name,
                event_type=UPDATED,
                livemode=False,
                received_at=now - timedelta(days=days),
                processed_at=processed,
            )
        )
    env.db.commit()
    for _ in range(2):
        data_rights.purge_due(env.db)
        assert {row.event_id for row in env.db.query(StripeEvent)} == {
            "recent",
            "pending",
        }


def test_crash_after_state_flush_is_atomic(env, monkeypatch):
    from app.services.billing import state

    original = state.apply_subscription

    def crash(*args, **kwargs):
        assert original(*args, **kwargs) == "changed"
        raise RuntimeError("synthetic failure")

    payload = env.event()
    with monkeypatch.context() as patch:
        patch.setattr(state, "apply_subscription", crash)
        assert env.send(payload).status_code == 500
    assert env.db.get(Workspace, W).plan == "free"
    assert env.db.get(BillingSubscription, W) is None
    assert env.db.query(AuditLog).count() == 0
    assert env.db.get(StripeEvent, payload["id"]).processed_at is None
    assert env.outcome(payload) == "changed"
    assert env.db.query(AuditLog).count() == 1


def test_sdk_distinguishes_missing_from_invalid(monkeypatch):
    import stripe

    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    sdk = Mock()
    monkeypatch.setattr(stripe, "StripeClient", sdk)
    retrieve = sdk.return_value.v1.subscriptions.retrieve
    gateway = sc.StripeGateway()
    for code in ("resource_missing", "something_else"):
        retrieve.side_effect = stripe.InvalidRequestError(
            "private", None, code=code, http_status=404
        )
        with pytest.raises(sc.BillingError) as error:
            gateway.retrieve_subscription(uuid4().hex)
        assert isinstance(error.value, sc.SubscriptionMissing) == (
            code == "resource_missing"
        )
        assert "private" not in str(error.value)


@pytest.mark.parametrize(
    "case", ["recover", "missing", "absent", "conflict", "error", "invalid"]
)
def test_customer_recovery(env, case, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_CHECKOUT_PAUSED", True)
    if case != "conflict":
        env.db.delete(env.db.get(BillingCustomer, W))
        env.db.commit()
    customer = uuid4().hex
    env.snapshot["customer"] = customer
    payload = env.event(CHECKOUT, customer=customer)

    def lookup(identifier):
        assert identifier == customer
        assert not env.db.in_transaction()
        if case == "error":
            raise sc.BillingUnavailable("Unavailable")
        tenant = {"absent": str(uuid4()), "invalid": "invalid"}.get(case, W)
        metadata = {} if case == "missing" else {"workspace_id": tenant}
        return {"id": customer, "metadata": metadata}

    def read(identifier):
        assert not env.db.in_transaction()
        return env.snapshot

    env.client.retrieve_customer.side_effect = lookup
    env.client.retrieve_subscription.side_effect = read
    if case == "error":
        assert env.send(payload).status_code == 503
        assert env.db.get(StripeEvent, payload["id"]).processed_at is None
        assert env.db.get(BillingCustomer, W) is None
        return
    if case != "recover":
        assert env.outcome(payload) == "unknown_customer"
        env.client.retrieve_subscription.assert_not_called()
        mapping = env.db.get(BillingCustomer, W)
        if case == "conflict":
            assert mapping.stripe_customer_id == env.customer
        else:
            assert mapping is None
        return
    assert env.outcome(payload) == "changed"
    assert env.db.get(BillingCustomer, W).stripe_customer_id == customer
    assert env.db.get(Workspace, W).plan == "pro"
    assert env.send(payload).status_code == 200
    env.client.retrieve_customer.assert_called_once_with(customer)
    env.client.retrieve_subscription.assert_called_once_with(env.sub)
    audit = env.db.query(AuditLog).one()
    assert audit.target == W
    for value in (customer, env.sub, env.price):
        assert value not in str(audit.details)


def test_webhook_retries_racing_update(env):
    event = env.event(UPDATED)

    def race(identifier):
        assert not env.db.in_transaction()
        with Session(env.db.get_bind()) as other:
            from app.services.billing.state import apply_subscription

            apply_subscription(other, W, dict(env.snapshot, status="past_due"))
            other.commit()
        return env.snapshot

    env.client.retrieve_subscription.side_effect = race
    assert env.send(event).status_code == 503
    assert env.db.get(StripeEvent, event["id"]).processed_at is None
    assert env.db.get(BillingSubscription, W).status == "past_due"
    env.client.retrieve_subscription.side_effect = None
    assert env.outcome(event) == "changed"


def test_customer_sdk(monkeypatch):
    import stripe

    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    sdk = Mock()
    monkeypatch.setattr(stripe, "StripeClient", sdk)
    retrieve = sdk.return_value.v1.customers.retrieve
    customer = uuid4().hex
    retrieve.return_value.to_dict.return_value = {"id": customer}
    assert sc.StripeGateway().retrieve_customer(customer) == {"id": customer}
    retrieve.assert_called_once_with(customer)
