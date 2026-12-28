"""Exercise the billing boundary without a network or real credentials."""

from datetime import datetime
from datetime import timedelta
from datetime import timezone
import logging
import os
import runpy
import sys
from unittest.mock import Mock
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
import pytest
from sqlalchemy import select
import stripe
from test_bulk_links import bulk_client  # noqa: F401 - shared fixture
from test_bulk_links import rows

from app import cli
from app.api.workspaces import serialize_workspace
from app.core.config import settings
from app.models.billing import BillingSubscription
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.services import entitlements as e
from app.services.api_keys import create_key
from app.services.billing import stripe_client as sc
from app.services.billing.state import apply_subscription
from app.services.link_passwords import require_workspace_enabled

NOW = datetime(2026, 1, 1)
IDS = [
    f"STRIPE_PRICE_{p}_{i}"
    for p in ("PRO", "TEAM")
    for i in ("MONTHLY", "YEARLY")
]


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "test")
    for i, name in enumerate(IDS):
        monkeypatch.setattr(settings, name, f"price_fixture{i}")


@pytest.mark.parametrize(
    "prefix,allow,broken,valid",
    [
        ("sk", "false", "", True),
        ("rk", "false", "", True),
        ("live", "false", "", False),
        ("live", "true", "", True),
        ("restricted", "true", "", True),
        ("sk", "false", IDS[1], False),
        ("sk", "false", "STRIPE_WEBHOOK_SECRET", False),
        ("sk", "false", "STRIPE_SECRET_KEY", False),
        ("sk", "false", "BILLING_SUCCESS_URL", False),
        ("sk", "false", "PRO_BIO_LINKS", False),
        ("sk", "false", "STRIPE_API_VERSION", False),
        ("sk", "false", "TEAM_BULK_ENABLED", False),
        ("sk", "false", "BILLING_PAST_DUE_GRACE_DAYS", False),
        ("sk", "false", "missing", False),
    ],
)
def test_configuration(prefix, allow, broken, valid):
    sentinel = uuid4().hex
    kind = "rk" if prefix in {"rk", "restricted"} else "sk"
    mode = "live" if prefix in {"live", "restricted"} else "test"
    env = {
        "BILLING_ENABLED": "true",
        "STRIPE_ALLOW_LIVE": allow,
        "PUBLIC_WEB_URL": "https://example.test",
        "STRIPE_SECRET_KEY": "_".join((kind, mode, sentinel)),
        "STRIPE_WEBHOOK_SECRET": "whsec_" + sentinel,
        **{name: f"price_fixture{i}" for i, name in enumerate(IDS)},
    }
    if broken == "missing":
        env = {"BILLING_ENABLED": "true"}
    elif broken:
        env[broken] = sentinel
    with patch.dict(os.environ, env, clear=True):
        if valid:
            loaded = runpy.run_path("app/core/config.py")["settings"]
            assert loaded.STRIPE_MODE == mode
            assert (
                loaded.BILLING_SUCCESS_URL
                == loaded.PUBLIC_WEB_URL
                + "/app/settings/billing?checkout=success"
            )
            assert (
                loaded.BILLING_CANCEL_URL
                == loaded.PUBLIC_WEB_URL
                + "/app/settings/billing?checkout=cancel"
            )
        else:
            with pytest.raises(ValueError) as failure:
                runpy.run_path("app/core/config.py")
            assert sentinel not in str(failure.value)


def snapshot(status="active", index=0, cancel=False):
    return {
        "id": "sub_fixture",
        "status": status,
        "cancel_at_period_end": cancel,
        "items": {
            "data": [
                {
                    "price": {"id": f"price_fixture{index}"},
                    "current_period_end": 1800000000,
                }
            ]
        },
    }


def test_disabled_billing(db_session, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", False)
    assert not e.prices()
    assert e.resolve_plan("team").id == "free"
    assert apply_subscription(db_session, W, {}) == "disabled"
    with pytest.raises(sc.BillingError):
        sc.StripeGateway()
    with pytest.raises(sc.BillingError):
        sc.verify(dry_run=True)


def test_tiers_and_comp(db_session, enabled, monkeypatch):
    pro, team = e.resolve_plan("pro"), e.resolve_plan("team")
    assert (
        pro.daily,
        pro.total,
        pro.members,
        pro.api_keys,
        pro.bulk_rows,
        pro.bio_pages,
        pro.bio_links,
    ) == (200, 5000, 10, 10, 1000, 1, 25)
    assert (
        team.daily,
        team.total,
        team.members,
        team.api_keys,
        team.bulk_rows,
        team.bio_pages,
        team.bio_links,
    ) == (1000, 50000, 50, 50, 5000, 1, 50)
    assert e.plans()["developer"].status == "planned"
    assert [p.amount for p in e.prices()] == [900, 9000, 2900, 29000]
    e.set_workspace_plan(db_session, W, "team")
    workspace = db_session.get(Workspace, W)
    assert e.effective_plan(db_session, workspace) == team
    assert serialize_workspace(db_session, workspace)["plan"] == "team"
    assert db_session.scalar(select(AuditLog)).actor_id == "cli"
    monkeypatch.setattr(settings, "TEAM_PASSWORD_ENABLED", False)
    with pytest.raises(HTTPException):
        require_workspace_enabled(db_session, W)
    e.enforce_bio_limits(team, 50, False)
    with pytest.raises(HTTPException):
        e.enforce_bio_limits(team, 51, True)


@pytest.mark.parametrize(
    "status",
    ["canceled", "unpaid", "incomplete_expired", "incomplete", "paused"],
)
def test_transition_and_replay(db_session, enabled, status):
    db = db_session
    for s, i in [("trialing", 0), ("active", 3), (status, 3)]:
        data = snapshot(s, i, True)
        assert apply_subscription(db, W, data, now=NOW) == "changed"
        assert apply_subscription(db, W, data) == "unchanged"
        sub = db.get(BillingSubscription, W)
        assert sub.updated_at == NOW and sub.cancel_at_period_end
        assert e.effective_plan(db, db.get(Workspace, W)).id == (
            "pro" if i == 0 else "team" if s == "active" else "free"
        )
    assert db.get(Workspace, W).plan == "free"
    assert db.query(AuditLog).count() == 3
    for audit in db.query(AuditLog):
        assert audit.target == W
        assert data["id"] not in str(audit.details)
    assert sub.plan == "team" and sub.billing_interval == "year"
    with pytest.raises(ValueError):
        e.set_workspace_plan(db, W, "pro")
    db.get(Workspace, W).plan = "team"
    assert e.effective_plan(db, db.get(Workspace, W)).id == "free"
    db.rollback()
    assert not db.get(BillingSubscription, W)
    assert db.query(AuditLog).count() == 0


def test_grace_window(db_session, enabled):
    db = db_session
    apply_subscription(db, W, snapshot(), now=NOW)
    apply_subscription(db, W, snapshot("past_due"), now=NOW)
    apply_subscription(
        db, W, snapshot("past_due", 0, True), now=NOW + timedelta(days=4)
    )
    assert db.get(BillingSubscription, W).past_due_since == NOW
    for day in (6, 7, 8):
        clock = NOW.replace(tzinfo=timezone.utc) + timedelta(days=day)
        assert e.effective_plan(db, db.get(Workspace, W), now=clock).id == (
            "pro" if day == 6 else "free"
        )
    apply_subscription(db, W, snapshot(), now=NOW + timedelta(days=8))
    assert db.get(BillingSubscription, W).past_due_since is None


def test_reject_unknown_without_downgrade(db_session, enabled):
    db = db_session
    apply_subscription(db, W, snapshot())
    assert apply_subscription(db, W, snapshot(index=8)) == "rejected"
    db.commit()
    assert db.get(Workspace, W).plan == "pro"
    assert db.get(BillingSubscription, W).stripe_price_id == "price_fixture0"
    assert db.scalar(
        select(AuditLog).where(AuditLog.action == "billing.unknown_price")
    )
    assert all(row.target == W for row in db.query(AuditLog))
    for bad in ({}, snapshot("invalid"), dict(snapshot(), livemode=True)):
        with pytest.raises(ValueError):
            apply_subscription(db, W, bad)


def test_downgrade_keeps_keys(db_session, enabled):
    db = db_session
    apply_subscription(db, W, snapshot())
    for _ in range(6):
        create_key(db, "fixture", ["read"])
    apply_subscription(db, W, snapshot("canceled"))
    db.commit()
    with pytest.raises(HTTPException) as err:
        create_key(db, "new", ["read"])
    assert err.value.status_code == 402
    assert e.key_count(db, W) == 6


def test_bulk_bounds(bulk_client, db_session, enabled):  # noqa: F811 - fixture
    client, _, _ = bulk_client

    def preview(n):
        return client.post("/urls/bulk/validate", json={"rows": rows(n)})

    refused = preview(101)
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "invalid_bulk_request"
    e.set_workspace_plan(db_session, W, "pro")
    assert preview(101).status_code == 200
    assert preview(1001).json() == refused.json()


def test_wrapper(enabled, monkeypatch, caplog):
    factory = Mock()
    monkeypatch.setattr(stripe, "StripeClient", factory)
    http = Mock()
    monkeypatch.setattr(stripe, "RequestsClient", http)
    monkeypatch.setattr(logging.getLogger("stripe"), "disabled", False)
    client = sc.StripeGateway()
    http.assert_called_once_with(timeout=10)
    opts = factory.call_args.kwargs
    assert opts["stripe_version"] == "2026-12-16.endive"
    assert opts["max_network_retries"] == 2 and opts["http_client"] == http()
    api = factory.return_value.v1
    client.create_customer(W, "one")
    client.create_checkout(W, "fixture", e.prices()[0].price_id, "two")
    client.create_portal("fixture", "three")
    for method, key in [
        (api.customers.create, "one"),
        (api.checkout.sessions.create, "two"),
        (api.billing_portal.sessions.create, "three"),
    ]:
        assert method.call_args.kwargs["options"] == {"idempotency_key": key}
    args = api.checkout.sessions.create.call_args.args[0]
    assert args["client_reference_id"] == args["metadata"]["workspace_id"] == W
    assert args["mode"] == "subscription" and not args["allow_promotion_codes"]
    assert args["line_items"] == [
        {"price": e.prices()[0].price_id, "quantity": 1}
    ]
    client.retrieve_subscription("fixture")
    client.list_invoices("fixture", 2, "cursor")
    api.invoices.list.assert_called_once_with(
        {"customer": "fixture", "limit": 2, "starting_after": "cursor"}
    )
    with pytest.raises(sc.BillingError):
        client.create_customer(W, "")
    sentinel = uuid4().hex
    for err in (stripe.APIConnectionError, stripe.StripeError):
        api.prices.retrieve.side_effect = err(sentinel)
        with pytest.raises(sc.BillingError) as failure:
            client.retrieve_price("fixture")
        assert sentinel not in str(failure.value) + caplog.text
        assert failure.value.__context__ is None


def test_operator_offline(enabled, monkeypatch, capsys):
    monkeypatch.setattr(sc, "StripeGateway", Mock(side_effect=AssertionError))
    monkeypatch.setattr(sys, "argv", ["cli", "billing", "verify", "--dry-run"])
    cli.main()
    assert "unchecked" in capsys.readouterr().out
    fake = Mock(spec=sc.BillingClient)
    for currency in ("usd", "eur"):
        fake.retrieve_price.side_effect = [
            {
                "currency": currency,
                "livemode": False,
                "unit_amount": p.amount,
                "recurring": {"interval": p.interval, "interval_count": 1},
            }
            for p in e.prices()
        ]
        assert sc.verify(dry_run=False, client=fake) == (currency == "usd")
        assert "price_fixture" not in capsys.readouterr().out


def test_clean_migration_roundtrip():
    from sqlalchemy import create_engine
    from sqlalchemy import inspect

    from alembic import command
    from alembic.config import Config

    with create_engine("sqlite://").begin() as conn:
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        assert "stripe_events" in inspect(conn).get_table_names()
        command.downgrade(cfg, "0016")
        assert "stripe_events" not in inspect(conn).get_table_names()
        command.upgrade(cfg, "head")
        assert "stripe_events" in inspect(conn).get_table_names()


def test_grandfather_workspace_inventory(db_session, enabled, monkeypatch):
    from app.models.identity import User
    from app.models.identity import WorkspaceMember
    from app.models.trust import BioPage
    from app.models.url import URL

    db = db_session
    monkeypatch.setattr(settings, "FREE_WORKSPACE_MEMBERS", 1)
    monkeypatch.setattr(settings, "FREE_WORKSPACE_LINKS", 1)
    apply_subscription(db, W, snapshot())
    for i in range(2):
        uid = str(uuid4())
        db.add(User(id=uid, email=f"billing{i}@example.test"))
        db.add(WorkspaceMember(user_id=uid, workspace_id=W, role="member"))
        db.add(URL(workspace_id=W, long_url="https://example.test"))
    db.add(
        BioPage(
            workspace_id=W,
            handle="example",
            theme="light",
            display_name="Example",
        )
    )
    db.commit()
    apply_subscription(db, W, snapshot("unpaid"))
    db.commit()
    tenant = db.get(Workspace, W)
    assert db.query(BioPage).count() == 1
    assert e.link_count(db, W) == e.member_count(db, W) == 2
    with pytest.raises(HTTPException):
        e.enforce_members(db, tenant)
    with pytest.raises(HTTPException):
        e.enforce_workspace_links(e.effective_plan(db, tenant), 2, 1)


def test_cli_operator_comp(db_session, enabled, monkeypatch, capsys):
    from contextlib import nullcontext

    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(
        sys, "argv", ["cli", "plan", "set", "--workspace", W, "--plan", "pro"]
    )
    cli.main()
    assert '"plan": "pro"' in capsys.readouterr().out
    assert db_session.get(Workspace, W).plan == "pro"


def test_usage_matches_largest_tenant(db_session, enabled, monkeypatch):
    from app.models.url import URL
    from app.services import usage

    monkeypatch.setattr(usage, "read_cache", lambda _: {})
    db = db_session
    apply_subscription(db, W, snapshot())
    db.add(URL(workspace_id=W, long_url="https://example.test/"))
    db.commit()
    report = usage.usage_snapshot(db)
    item = next(
        m for m in report["limits"] if m["name"] == "largest_workspace_links"
    )
    assert (item["used"], item["limit"]) == (1, 5000)


def test_sdk_transport_is_offline_and_private(enabled, monkeypatch, caplog):
    sentinel = uuid4().hex
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", sentinel)
    monkeypatch.setattr(logging.getLogger("stripe"), "disabled", False)
    caplog.set_level(logging.DEBUG)
    transport = Mock(
        return_value=(b'{"object":"price","id":"price_fixture"}', 200, {})
    )
    monkeypatch.setattr(stripe.RequestsClient, "request", transport)
    gateway = sc.StripeGateway()
    gateway.create_customer(W, "one")
    gateway.create_checkout(W, "customer", e.prices()[0].price_id, "two")
    gateway.create_portal("customer", "three")
    gateway.retrieve_subscription("fixture")
    gateway.list_invoices("customer", 1)
    gateway.retrieve_price("price_fixture")
    assert transport.call_count == 6
    assert "price_fixture" not in caplog.text and sentinel not in caplog.text
    with pytest.raises(sc.BillingError):
        gateway.create_checkout(W, "fixture", "unknown", "retry")
    monkeypatch.setenv("STRIPE_LOG", "debug")
    with pytest.raises(sc.BillingError):
        gateway.retrieve_price("fixture")
    monkeypatch.setattr(settings, "BILLING_ENABLED", False)
    with pytest.raises(sc.BillingError):
        gateway.retrieve_price("fixture")
    assert transport.call_count == 6


def test_rollback_retains_paid_state(db_session, enabled, monkeypatch):
    from app.services.billing.console import summary

    assert apply_subscription(db_session, W, snapshot()) == "changed"
    db_session.commit()
    workspace = db_session.get(Workspace, W)
    assert e.effective_plan(db_session, workspace).id == "pro"
    monkeypatch.setattr(settings, "BILLING_ENABLED", False)
    assert e.effective_plan(db_session, workspace).id == "free"
    assert summary(db_session, workspace).model_dump(exclude_unset=True) == {
        "enabled": False,
        "plan": "pro",
        "effective_plan": "free",
    }
    assert apply_subscription(db_session, W, snapshot("canceled")) == "disabled"
    db_session.expire_all()
    assert db_session.get(BillingSubscription, W).status == "active"
    assert workspace.plan == "pro"
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    assert e.effective_plan(db_session, workspace).id == "pro"


def test_pause_configuration():
    with patch.dict(os.environ, {}, clear=True):
        config = "app/core/config.py"
        assert not runpy.run_path(config)["settings"].BILLING_CHECKOUT_PAUSED
        os.environ["BILLING_CHECKOUT_PAUSED"] = "true"
        assert runpy.run_path(config)["settings"].BILLING_CHECKOUT_PAUSED
        os.environ["BILLING_CHECKOUT_PAUSED"] = "invalid"
        with pytest.raises(ValueError, match="Invalid BILLING_CHECKOUT_PAUSED"):
            runpy.run_path(config)
