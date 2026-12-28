"""Exercise operator diagnostics with synthetic settings and SQLite only."""

import asyncio
from datetime import datetime
from datetime import timedelta
import logging
import os
import runpy
import subprocess
import sys
from unittest.mock import AsyncMock
from unittest.mock import Mock
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from app import cli
from app import main
from app.core.config import settings
from app.models.billing import BillingSubscription
from app.models.billing import StripeEvent
from app.models.identity import Workspace
from app.services import entitlements
from app.services.billing import readiness
from app.services.billing import stripe_client

PRICES = [
    f"STRIPE_PRICE_{tier}_{term}"
    for tier in ("PRO", "TEAM")
    for term in ("MONTHLY", "YEARLY")
]
MARK = uuid4().hex
WEB = "https://example.test"
ENV = {
    "BILLING_ENABLED": "true",
    "STRIPE_ALLOW_LIVE": "true",
    "STRIPE_SECRET_KEY": "_".join(("rk", "live", MARK)),
    "STRIPE_WEBHOOK_SECRET": "whsec_" + MARK,
    "PUBLIC_WEB_URL": WEB,
    "CORS_ORIGINS": WEB,
    **{k: f"price_{MARK}{i}" for i, k in enumerate(PRICES)},
}


@pytest.mark.parametrize(
    "name",
    [
        "BILLING_ENABLED",
        "BILLING_CHECKOUT_PAUSED",
        "STRIPE_SECRET_KEY",
        "STRIPE_WEBHOOK_SECRET",
        "STRIPE_ALLOW_LIVE",
        *PRICES,
        "BILLING_SUCCESS_URL",
        "BILLING_CANCEL_URL",
        "PUBLIC_WEB_URL",
        "CORS_ORIGINS",
    ],
)
def test_invalid(name, capsys):
    env = {**ENV, name: MARK}
    assert not readiness.offline(env)
    out = capsys.readouterr().out
    assert "FAIL" in out and MARK not in out


@pytest.mark.parametrize(
    "name,value",
    [
        ("PUBLIC_WEB_URL", "http://example.test"),
        ("PUBLIC_WEB_URL", "https://example.test:" + MARK),
        ("BILLING_SUCCESS_URL", "http://example.test/done"),
        ("BILLING_CANCEL_URL", "https://other.test/cancel"),
        ("BILLING_CHECKOUT_PAUSED", MARK),
        ("STRIPE_ALLOW_LIVE", "false"),
    ],
)
def test_guard(name, value):
    with patch.dict(os.environ, {**ENV, name: value}, clear=True):
        with pytest.raises(ValueError) as error:
            runpy.run_path("app/core/config.py")
        assert MARK not in str(error.value)


def test_diagnostics_before_import():
    env = {
        **ENV,
        "PUBLIC_WEB_URL": "http://example.test",
        "DATABASE_URL": "postgresql://" + MARK + "@invalid.test/db",
        "SUPABASE_URL": "https://" + MARK + ".test",
    }
    result = subprocess.run(
        [sys.executable, "-m", "app.cli", "billing", "preflight"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "FAIL frontend origin" in result.stdout
    assert MARK not in result.stdout + result.stderr and not result.stderr


@pytest.mark.parametrize("mode", ["live", "test", "disabled"])
def test_startup(mode, monkeypatch, caplog):
    monkeypatch.setattr(settings, "BILLING_ENABLED", mode != "disabled")
    monkeypatch.setattr(settings, "STRIPE_MODE", mode)
    monkeypatch.setattr(settings, "APP_ROLE", "api")
    monkeypatch.setattr(main, "_on_startup", AsyncMock())
    monkeypatch.setattr(main, "_on_shutdown", AsyncMock())
    monkeypatch.setattr(main, "flag_snapshot", Mock())

    async def start():
        async with main.lifespan(main.app):
            pass

    with caplog.at_level(logging.INFO):
        asyncio.run(start())
    lines = [m for m in caplog.messages if m.startswith("billing ")]
    assert lines == (
        [] if mode == "disabled" else [f"billing {mode} mode active"]
    )


def command(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["cli", "billing", *args])
    cli.main()


def test_preflight(monkeypatch, capsys):
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    gateway = Mock(side_effect=AssertionError("unexpected provider access"))
    monkeypatch.setattr(stripe_client, "StripeGateway", gateway)
    command(monkeypatch, "preflight")
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 15 and all(line.startswith("PASS") for line in lines)
    assert MARK not in str(lines)
    monkeypatch.setenv("STRIPE_SECRET_KEY", "_".join(("sk", "live", MARK)))
    monkeypatch.setenv("BILLING_CHECKOUT_PAUSED", "true")
    command(monkeypatch, "preflight")
    text = capsys.readouterr().out
    assert "WARN checkout paused" in text and "use a restricted key" in text
    monkeypatch.setattr(main.app.router, "routes", [])
    with pytest.raises(SystemExit) as error:
        command(monkeypatch, "preflight", "--online")
    assert error.value.code == 1
    assert "FAIL webhook POST" in capsys.readouterr().out
    gateway.assert_not_called()


@pytest.mark.parametrize(
    "bad", ["", "interval", "currency", "amount", "provider"]
)
def test_online(monkeypatch, capsys, bad):
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
        if name in PRICES:
            monkeypatch.setattr(settings, name, value)
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "live")
    prices = {p.price_id: p for p in entitlements.prices()}

    def fetch(key):
        p = prices[key]
        if bad == "provider":
            raise stripe_client.BillingError(MARK)
        return {
            "currency": "bad" if bad == "currency" else p.currency,
            "livemode": True,
            "unit_amount": 0 if bad == "amount" else p.amount,
            "recurring": {
                "interval_count": 1,
                "interval": "bad" if bad == "interval" else p.interval,
            },
        }

    fake = Mock()
    fake.retrieve_price.side_effect = fetch
    monkeypatch.setattr(stripe_client, "StripeGateway", lambda: fake)
    if bad:
        with pytest.raises(SystemExit) as error:
            command(monkeypatch, "preflight", "--online")
        assert error.value.code == 1
    else:
        command(monkeypatch, "preflight", "--online")
        assert fake.retrieve_price.call_count == 4
    out = capsys.readouterr().out
    assert MARK not in out and ("FAIL" in out) == bool(bad)


@pytest.mark.parametrize("age,days", [(10, 1), (11, 1), (10, 8), (1500, 9)])
def test_health(db_session, monkeypatch, capsys, age, days):
    now = datetime(2026, 1, 15, 12)
    db = db_session
    comp = Workspace(name="comp", slug="comp", plan="team")
    paid = Workspace(name="paid", slug="paid", plan="pro")
    db.add_all([comp, paid])
    db.flush()
    db.add(
        BillingSubscription(
            workspace_id=paid.id,
            stripe_subscription_id="sub_" + MARK,
            stripe_price_id="price_" + MARK,
            plan="pro",
            billing_interval="month",
            status="past_due",
            current_period_end=now,
            past_due_since=now - timedelta(days=days),
        )
    )
    for i, minutes in enumerate([age, 5, 130]):
        db.add(
            StripeEvent(
                event_id=MARK + str(i),
                event_type=MARK,
                livemode=False,
                received_at=now - timedelta(minutes=minutes),
                processed_at=now if i else None,
                outcome="changed" if i else None,
            )
        )
    db.commit()
    monkeypatch.setattr(settings, "BILLING_PAST_DUE_GRACE_DAYS", 7)
    monkeypatch.setattr(cli, "SessionLocal", sessionmaker(bind=db.get_bind()))
    clock = Mock()
    clock.now.return_value = now
    monkeypatch.setattr(readiness, "datetime", clock)
    if age > 10 or days >= 7:
        with pytest.raises(SystemExit) as error:
            command(monkeypatch, "health", "--hours", "1")
        assert error.value.code == 1
    else:
        command(monkeypatch, "health", "--hours", "1")
    out = capsys.readouterr().out
    assert MARK not in out and "changed 1" in out and "past_due 1" in out
    assert "Newest event UTC 2026-01-15T11:55:00" in out
    assert (
        f"Operator comp {comp.id}" in out
        and f"Operator comp {paid.id}" not in out
    )
    assert f"Past due {paid.id}" in out
    assert (now + timedelta(days=7 - days)).isoformat() in out
    assert f"Stale receipts {int(age>10)}" in out
    if age > 10:
        assert f"age seconds {age*60}" in out
    assert db.query(StripeEvent).count() == 3


def test_empty(db_session, monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "SessionLocal", sessionmaker(bind=db_session.get_bind())
    )
    command(monkeypatch, "health")
    assert "Event outcomes (24h)" in capsys.readouterr().out


def test_sandbox_and_offline_failures(monkeypatch, capsys):
    env = {
        **ENV,
        "STRIPE_SECRET_KEY": "_".join(("rk", "test", MARK)),
        "STRIPE_ALLOW_LIVE": "false",
        "PUBLIC_WEB_URL": "http://localhost:3000",
        "CORS_ORIGINS": "http://localhost:3000",
    }
    assert readiness.offline(env)
    assert "PASS mode test" in capsys.readouterr().out
    for name, value in (
        ("BILLING_ENABLED", "false"),
        ("STRIPE_ALLOW_LIVE", "true"),
        (PRICES[0], ""),
        (PRICES[0], env[PRICES[1]]),
        ("STRIPE_WEBHOOK_SECRET", ""),
        ("CORS_ORIGINS", WEB),
    ):
        assert not readiness.offline({**env, name: value})
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("BILLING_ENABLED", "false")
    verify = Mock(side_effect=AssertionError("unexpected verification"))
    monkeypatch.setattr(stripe_client, "verify", verify)
    with pytest.raises(SystemExit) as error:
        command(monkeypatch, "preflight", "--online")
    assert error.value.code == 1
    verify.assert_not_called()
    assert MARK not in capsys.readouterr().out


def test_health_redacts_database_error(monkeypatch, capsys):
    from sqlalchemy.exc import SQLAlchemyError

    monkeypatch.setattr(
        cli, "SessionLocal", Mock(side_effect=SQLAlchemyError(MARK))
    )
    with pytest.raises(SystemExit) as error:
        command(monkeypatch, "health")
    assert error.value.code == 1
    assert capsys.readouterr().out == "FAIL billing health unavailable\n"
