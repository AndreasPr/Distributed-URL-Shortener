"""Exercise the workspace billing surface with offline Stripe doubles."""

from datetime import datetime
from datetime import timedelta
import logging
from types import SimpleNamespace
from unittest.mock import call
from unittest.mock import Mock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
import stripe

from app.api import billing
from app.api import principal
from app.core.config import settings
from app.db import database
from app.middleware import rate_limiter
from app.models.billing import BillingCustomer
from app.models.billing import BillingSubscription
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.identity import User
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.services import entitlements
from app.services.billing import console
from app.services.billing import stripe_client

LIMITS = {
    "sync": 10,
    "checkout": 10,
    "portal": 10,
    "invoices": 60,
    "summary": 120,
}
NOW = datetime(2026, 1, 1)


@pytest.fixture
def api(db_session, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "test")
    for p in ("PRO", "TEAM"):
        for i in ("MONTHLY", "YEARLY"):
            monkeypatch.setattr(settings, f"STRIPE_PRICE_{p}_{i}", uuid4().hex)
    app = FastAPI()
    app.include_router(billing.router)
    app.add_middleware(billing.BillingNoStore)
    actor = str(uuid4())
    db_session.add(
        User(id=actor, email="owner@example.invalid", email_verified=True)
    )
    db_session.commit()
    provider = Mock(spec=stripe_client.BillingClient)
    provider.create_customer.return_value = {"id": uuid4().hex}
    for op, subdomain in (("checkout", "checkout"), ("portal", "billing")):
        getattr(provider, "create_" + op).return_value = {
            "url": "https://" + subdomain + ".stripe.com/" + uuid4().hex
        }
    bucket = Mock(return_value=rate_limiter.BucketResult(True, 1, 0, 1, 10))
    monkeypatch.setattr(rate_limiter, "check_bucket", bucket)
    app.dependency_overrides[database.get_db] = lambda: db_session
    app.dependency_overrides[billing.gateway] = lambda: provider
    state = SimpleNamespace(
        role="owner",
        verified=True,
        actor=actor,
        provider=provider,
        db=db_session,
        bucket=bucket,
        app=app,
    )

    def subject():
        key = state.role == "key"
        return principal.Principal(
            W,
            "owner" if key else state.role,
            frozenset(),
            "api_key" if key else "user",
            user_id=None if key else actor,
            api_key_id=actor if key else None,
            email_verified=state.verified,
        )

    app.dependency_overrides[billing.session_principal] = subject
    with TestClient(app) as http:

        def send(op, tenant=W, **kwargs):
            path = f"/workspaces/{tenant}/billing/{op}"
            if op == "checkout":
                kwargs.setdefault("json", dict(plan="pro", interval="month"))
            response = http.request(
                "GET" if op in ("summary", "invoices") else "POST",
                path,
                **kwargs,
            )
            assert response.headers["cache-control"] == "no-store"
            return response

        state.send = send
        yield state


@pytest.mark.parametrize("op", LIMITS)
@pytest.mark.parametrize(
    "role",
    [
        "admin",
        "member",
        "viewer",
        "key",
        "unverified",
        "foreign",
        "missing",
        "owner",
    ],
)
def test_access(api, op, role):
    expected = 403
    target = W
    if role == "foreign":
        target = str(uuid4())
        expected = 404
    elif role == "missing":
        del api.app.dependency_overrides[billing.session_principal]
        expected = 401
    elif role == "unverified":
        api.verified = False
        expected = 200 if op == "summary" else 403
    else:
        api.role = role
        if role == "owner":
            expected = 409 if op in ("portal", "sync") else 200
        elif role == "admin" and op == "summary":
            expected = 200
    assert api.send(op, target).status_code == expected
    if expected != 200 or op == "summary":
        assert not api.provider.mock_calls


def test_disabled(api, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", False)
    assert api.send("summary").json() == dict(
        enabled=False, plan="free", effective_plan="free"
    )
    for op in ("checkout", "portal", "invoices", "sync"):
        response = api.send(op)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "billing_not_enabled"
    assert not api.provider.mock_calls


@pytest.mark.parametrize("op,capacity", LIMITS.items())
@pytest.mark.parametrize("denied", [0, 1])
def test_limits(api, op, capacity, denied):
    api.bucket.side_effect = [
        rate_limiter.BucketResult(i != denied, 0, 17, 20, capacity)
        for i in range(2)
    ]
    r = api.send(op)
    assert r.status_code == 429
    assert r.json() == {"detail": "Rate limit exceeded"}
    assert r.headers["retry-after"] == "17"
    assert r.headers["ratelimit-limit"] == str(capacity)
    assert api.bucket.call_args_list == [
        call(billing.PREFIX + "/" + op, identity, capacity, capacity / 3600)
        for identity in ("user:" + api.actor, "workspace:" + W)[: denied + 1]
    ]
    assert not api.provider.mock_calls


def test_checkout_and_portal(api, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    clock = Mock()
    monkeypatch.setattr(console, "time", clock)
    fake = api.provider
    no_customer = api.send("portal")
    assert no_customer.status_code == 409
    assert no_customer.json()["detail"]["code"] == "billing_no_customer"
    customer = fake.create_customer.return_value["id"]
    keys = set()
    for offer in entitlements.prices():
        choice = dict(plan=offer.plan, interval=offer.interval)
        for second in (600, 1199, 1200):
            clock.time.return_value = second
            assert (
                api.send("checkout", json=choice).json()
                == fake.create_checkout.return_value
            )
            tenant, identifier, price, key = fake.create_checkout.call_args.args
            assert (tenant, identifier, price) == (W, customer, offer.price_id)
            assert (key in keys) == (second == 1199)
            keys.add(key)
    assert len(keys) == 8
    fake.create_customer.assert_called_once_with(
        W,
        "customer:" + W,
        email="owner@example.invalid",
        workspace_name="Legacy workspace",
    )
    assert api.db.get(BillingCustomer, W).stripe_customer_id == customer
    assert api.send("portal").json() == fake.create_portal.return_value
    assert fake.create_portal.call_args.args[0] == customer
    audit = api.db.query(AuditLog).all()
    assert len(audit) == 13
    for row in audit:
        assert (row.actor_id, row.workspace_id, row.target) == (
            api.actor,
            W,
            None,
        )
        if row.action == "billing.portal_opened":
            assert row.details == {}
        else:
            assert row.action == "billing.checkout_started"
            assert row.details in [
                dict(plan=p.plan, interval=p.interval)
                for p in entitlements.prices()
            ]
    assert sum(r.action == "billing.portal_opened" for r in audit) == 1
    summary = api.send("summary")
    assert summary.json()["has_customer"]
    for value in [
        customer,
        *keys,
        fake.create_checkout.return_value["url"],
        fake.create_portal.return_value["url"],
        *[p.price_id for p in entitlements.prices()],
    ]:
        assert value not in caplog.text + summary.text


@pytest.mark.parametrize(
    "status",
    [
        "active",
        "trialing",
        "past_due",
        "incomplete",
        "incomplete_expired",
        "paused",
        "unpaid",
        "canceled",
    ],
)
def test_summary_and_duplicates(api, status, monkeypatch):
    workspace = api.db.get(Workspace, W)
    workspace.plan = "pro"
    sub = BillingSubscription(
        workspace_id=W,
        stripe_subscription_id=uuid4().hex,
        stripe_price_id=uuid4().hex,
        status=status,
        plan="pro",
        billing_interval="year",
        current_period_end=NOW,
        cancel_at_period_end=True,
        past_due_since=NOW if status == "past_due" else None,
    )
    api.db.add(sub)
    api.db.commit()
    original = console.summary
    monkeypatch.setattr(
        console, "summary", lambda db, w: original(db, w, now=NOW)
    )
    r = api.send("summary")
    data = r.json()
    assert (
        sub.stripe_subscription_id not in r.text
        and sub.stripe_price_id not in r.text
    )
    assert (
        data["enabled"] and data["mode"] == "test" and not data["has_customer"]
    )
    assert data["plan"] == "pro" and data["status"] == status
    assert data["interval"] == "year" and data["cancel_at_period_end"]
    assert data["current_period_end"] == NOW.isoformat() + "Z"
    assert [p["id"] for p in data["plans"]] == ["pro", "team"]
    for p in data["plans"]:
        assert p["total"] == entitlements.plans()[p["id"]].total
        assert [v["amount"] for v in p["prices"]] == [
            o.amount for o in entitlements.prices() if o.plan == p["id"]
        ]
    if status == "past_due":
        end = NOW + timedelta(days=settings.BILLING_PAST_DUE_GRACE_DAYS)
        assert data["past_due_since"] == NOW.isoformat() + "Z"
        assert data["grace_ends_at"] == end.isoformat() + "Z"
        assert original(api.db, workspace, now=end).effective_plan == "free"
    else:
        assert data["past_due_since"] is data["grace_ends_at"] is None
    if status in {"active", "trialing", "past_due"}:
        assert data["effective_plan"] == "pro"
        response = api.send("checkout")
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "billing_already_subscribed"
    else:
        assert data["effective_plan"] == "free"
    assert not api.provider.mock_calls


def test_invoices(api):
    empty = dict(items=[], has_more=False, next_cursor=None)
    assert api.send("invoices").json() == empty
    assert not api.provider.mock_calls
    customer = uuid4().hex
    api.db.add(BillingCustomer(workspace_id=W, stripe_customer_id=customer))
    api.db.commit()
    for params in (
        {"limit": 0},
        {"limit": 25},
        {"starting_after": "bad/"},
        {"starting_after": "in_"},
    ):
        assert api.send("invoices", params=params).status_code == 422
    get = api.provider.list_invoices
    get.assert_not_called()
    item = dict(
        id="in_" + uuid4().hex,
        number=None,
        status="paid",
        created=100,
        currency="usd",
        amount_due=50,
        amount_paid=50,
        hosted_invoice_url=None,
        invoice_pdf=None,
    )
    get.return_value = dict(
        data=[
            dict(item, email="private", address={}, payment_method={}, tax=10)
        ],
        has_more=True,
    )
    assert api.send("invoices").json() == dict(
        items=[item], has_more=True, next_cursor=item["id"]
    )
    get.assert_called_once_with(customer, 12, None)
    get.return_value = dict(data=[], has_more=False)
    assert (
        api.send(
            "invoices", params=dict(limit=24, starting_after=item["id"])
        ).json()
        == empty
    )
    get.assert_called_with(customer, 24, item["id"])


@pytest.mark.parametrize(
    "failure,status,code",
    [
        (TimeoutError, 503, "billing_unavailable"),
        (stripe.APIConnectionError, 503, "billing_unavailable"),
        (stripe.AuthenticationError, 503, "billing_misconfigured"),
        (stripe.InvalidRequestError, 502, "billing_request_failed"),
    ],
)
def test_errors(api, monkeypatch, caplog, failure, status, code):
    private = uuid4().hex
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", private)
    sdk = Mock()
    monkeypatch.setattr(stripe, "StripeClient", sdk)
    error = (
        failure(private, None)
        if failure is stripe.InvalidRequestError
        else failure(private)
    )
    sdk.return_value.v1.customers.create.side_effect = error
    del api.app.dependency_overrides[billing.gateway]
    r = api.send("checkout")
    assert r.status_code == status and r.json()["detail"]["code"] == code
    assert private not in caplog.text + r.text
    if code == "billing_unavailable":
        assert int(r.headers["retry-after"]) > 0
    if code == "billing_misconfigured":
        assert "configuration rejected" in caplog.text
    assert not api.db.query(AuditLog).count()


def test_checkout_rejects_overrides(api):
    private = uuid4().hex
    for field in ("price_id", "success_url", private):
        r = api.send(
            "checkout",
            json={"plan": "pro", "interval": "month", field: private},
        )
        assert r.status_code == 422 and private not in r.text
    assert not api.provider.mock_calls


def test_bearer_only_contract(api):
    for path in api.app.openapi()["paths"].values():
        assert next(iter(path.values()))["security"] == [{"HTTPBearer": []}]


@pytest.fixture
def mapped(api):
    customer = uuid4().hex
    api.db.add(BillingCustomer(workspace_id=W, stripe_customer_id=customer))
    api.db.commit()
    api.customer = customer
    api.fetch = api.provider.list_subscriptions
    api.fetch.return_value = {"data": []}
    return api


def subscription(api, status="active", created=100, **extra):
    return dict(
        dict(
            customer=api.customer,
            id="sub_" + uuid4().hex,
            created=created,
            status=status,
            livemode=False,
            current_period_end=1900000000,
            items={"data": [{"price": settings.STRIPE_PRICE_PRO_MONTHLY}]},
        ),
        **extra,
    )


def test_sync_without_customer(api):
    r = api.send("sync")
    assert (
        r.status_code == 409
        and r.json()["detail"]["code"] == "billing_no_customer"
    )
    assert not api.provider.mock_calls


def test_sync_empty_preserves_plan(mapped):
    api = mapped
    api.db.get(Workspace, W).plan = "team"
    api.db.commit()
    original = api.send("summary").json()
    assert api.send("sync").json() == original
    assert original["effective_plan"] == "team"
    assert api.db.query(AuditLog).count() == 0


@pytest.mark.parametrize(
    "older,newer,choice",
    [
        ("active", "canceled", 0),
        ("canceled", "past_due", 1),
        ("trialing", "active", 1),
        ("active", "past_due", 1),
        ("past_due", "unpaid", 0),
        ("canceled", "incomplete_expired", 1),
    ],
)
@pytest.mark.parametrize("reverse", [False, True])
def test_sync_priority(mapped, older, newer, choice, reverse):
    rows = [subscription(mapped, older, 100), subscription(mapped, newer, 200)]
    mapped.fetch.return_value = {"data": rows[::-1] if reverse else rows}
    r = mapped.send("sync")
    assert r.status_code == 200
    assert r.json() == mapped.send("summary").json()
    assert (
        mapped.db.get(BillingSubscription, W).stripe_subscription_id
        == rows[choice]["id"]
    )


def test_sync_missed_checkout_and_replay(mapped, caplog):
    api = mapped
    caplog.set_level(logging.DEBUG)
    private = uuid4().hex
    row = subscription(api, metadata={"secret": private})
    assert api.db.get(BillingSubscription, W) is None
    api.fetch.return_value = {"data": [row]}
    response = api.send("sync")
    api.fetch.assert_called_once_with(api.customer, 100)
    assert response.status_code == 200
    assert response.json()["effective_plan"] == "pro"
    assert (
        response.json() == api.send("summary").json() == api.send("sync").json()
    )
    audits = api.db.query(AuditLog).all()
    for audit in audits:
        assert audit.target in (None, W)
        for value in (
            row["id"],
            api.customer,
            settings.STRIPE_PRICE_PRO_MONTHLY,
        ):
            assert value not in str(audit.details)
    assert sorted(a.action for a in audits) == [
        "billing.subscription_changed",
        "billing.sync_requested",
    ]
    request = next(a for a in audits if a.action == "billing.sync_requested")
    assert (request.actor_id, request.workspace_id) == (api.actor, W)
    assert request.details == {} and request.target is None
    for value in (
        private,
        row["id"],
        api.customer,
        settings.STRIPE_PRICE_PRO_MONTHLY,
        api.actor,
        W,
    ):
        assert value not in caplog.text + response.text


def test_sync_unknown_price(mapped):
    mapped.fetch.return_value = {
        "data": [subscription(mapped, items={"data": [{"price": uuid4().hex}]})]
    }
    original = mapped.send("summary").json()
    assert mapped.send("sync").json() == original
    assert mapped.db.get(BillingSubscription, W) is None
    assert mapped.db.query(AuditLog).one().action == "billing.unknown_price"


def test_sync_racing_update_wins(mapped):
    from app.services.billing import state

    def fetch(customer, limit):
        assert not mapped.db.in_transaction()
        state.apply_subscription(mapped.db, W, subscription(mapped, "trialing"))
        mapped.db.commit()
        return {"data": [subscription(mapped, "canceled")]}

    mapped.fetch.side_effect = fetch
    assert mapped.send("sync").json()["status"] == "trialing"
    assert (
        mapped.db.query(AuditLog).one().action == "billing.subscription_changed"
    )


@pytest.mark.parametrize(
    "reason", ["foreign", "malformed", "partial", "timeout"]
)
def test_sync_provider_failure(mapped, reason, caplog):
    marker = uuid4().hex
    if reason == "timeout":
        mapped.fetch.side_effect = TimeoutError(marker)
    elif reason == "partial":
        mapped.fetch.return_value = {"data": [], "has_more": True}
    else:
        field = "customer" if reason == "foreign" else "status"
        mapped.fetch.return_value = {
            "data": [subscription(mapped, **{field: marker})]
        }
    r = mapped.send("sync")
    assert r.status_code == (503 if reason == "timeout" else 502)
    assert marker not in caplog.text + r.text
    assert mapped.db.query(AuditLog).count() == 0


def test_sync_sdk_lists_every_status(mapped, monkeypatch):
    sdk = Mock()
    monkeypatch.setattr(stripe, "StripeClient", sdk)
    listing = sdk.return_value.v1.subscriptions.list
    row = subscription(mapped)
    item = Mock()
    item.to_dict.return_value = row
    listing.return_value.auto_paging_iter.return_value = iter([item])
    result = stripe_client.StripeGateway().list_subscriptions(
        mapped.customer, 100
    )
    assert result == {"data": [row]}
    listing.assert_called_once_with(
        {"customer": mapped.customer, "status": "all", "limit": 100}
    )


def test_pause_checkout_only(mapped, monkeypatch):
    api = mapped
    assert api.send("summary").json()["checkout_paused"] is False
    monkeypatch.setattr(settings, "BILLING_CHECKOUT_PAUSED", True)
    response = api.send("checkout")
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "billing_checkout_paused"
    assert "Retry-After" not in response.headers
    assert not api.provider.mock_calls
    api.fetch.return_value = {"data": [subscription(api)]}
    summary = api.send("sync").json()
    assert summary["checkout_paused"] is True
    assert summary["effective_plan"] == "pro"
    assert summary == api.send("summary").json()
    api.provider.list_invoices.return_value = {"data": [], "has_more": False}
    assert api.send("invoices").status_code == 200
    assert api.send("portal").status_code == 200
