"""Inspect billing configuration and local receipts without changing state.

Only explicit online preflight may retrieve provider prices. Keep application
imports lazy so invalid settings can still be diagnosed without their values.
"""

from collections.abc import Mapping
from contextlib import redirect_stdout
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from io import StringIO
import os
import re
from urllib.parse import urlsplit

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session


def _origin(value: str, live: bool) -> bool:
    """Require an exact web origin with a valid authority."""
    try:
        url = urlsplit(value)
        return bool(
            url.scheme in ({"https"} if live else {"https", "http"})
            and url.hostname
            and url.port != 0
            and url.username is None
            and not (url.path or url.query or url.fragment)
            and not re.search(r"[\s\\]", value)
        )
    except ValueError:
        return False


def offline(env: Mapping[str, str] = os.environ) -> bool:
    """Print fixed diagnostics even if startup rejected the configuration.

    Args:
        env: Deployment variables, never echoed to the terminal.

    Returns:
        Whether the static checks permit the route and price checks.
    """
    failures = 0

    def check(label: str, valid: bool, warn: bool = False) -> None:
        """Count failures separately from actionable warnings."""
        nonlocal failures
        failures += int(not valid)
        print("FAIL" if not valid else "WARN" if warn else "PASS", label)

    def flag(name: str) -> bool | None:
        """Mirror billing_flag while distinguishing invalid input."""
        raw = env.get(name, "").strip().lower()
        if raw in ("", "false", "0"):
            return False
        return True if raw in ("true", "1") else None

    check("billing enabled", flag("BILLING_ENABLED") is True)
    paused = flag("BILLING_CHECKOUT_PAUSED")
    check(
        "checkout paused" if paused else "checkout available by switch",
        paused is not None,
        paused is True,
    )
    key = re.fullmatch(
        r"(sk|rk)_(live|test)_[a-zA-Z0-9]+", env.get("STRIPE_SECRET_KEY", "")
    )
    mode = key[2] if key else "unknown"
    live = mode == "live"
    check("mode " + mode, key is not None)
    check(
        "live permission matches mode",
        key is not None and flag("STRIPE_ALLOW_LIVE") is live,
    )
    full = bool(key and key[1] == "sk")
    check(
        "full key, use a restricted key" if full else "restricted key",
        key is not None,
        live and full,
    )
    check(
        "webhook signing secret",
        bool(
            re.fullmatch(
                r"whsec_[a-zA-Z0-9]+", env.get("STRIPE_WEBHOOK_SECRET", "")
            )
        ),
    )
    prices = set()
    for plan in ("PRO", "TEAM"):
        for interval in ("MONTHLY", "YEARLY"):
            price = env.get(f"STRIPE_PRICE_{plan}_{interval}", "")
            check(
                f"{plan} {interval} price",
                bool(re.fullmatch(r"price_[a-zA-Z0-9]+", price))
                and price not in prices,
            )
            prices.add(price)
    web = env.get("PUBLIC_WEB_URL", "http://localhost:3000").rstrip("/")
    valid = _origin(web, live)
    check("frontend origin", valid)
    for action in ("SUCCESS", "CANCEL"):
        url = env.get(f"BILLING_{action}_URL") or "/app/settings/billing"
        if url.startswith("/"):
            url = web + url
        check(
            action + " return origin",
            valid
            and url.startswith(web + "/")
            and url.isprintable()
            and "\\" not in url,
        )
    origins = env.get("CORS_ORIGINS")
    allowed = (
        {s.strip() for s in origins.split(",")}
        if origins is not None
        else {
            f"http://{host}:{port}"
            for host in ("localhost", "127.0.0.1")
            for port in range(3000, 3004)
        }
    )
    check("frontend allowed by CORS", web in allowed)
    return failures == 0


def preflight(online: bool) -> bool:
    """Check mounted webhook and optionally compare the four provider prices.

    Args:
        online: Permit read-only price requests after offline checks pass.

    Returns:
        False on any failed check, including unavailable provider access.
    """
    from fastapi.routing import APIRoute

    from app.main import app
    from app.services.billing import stripe_client

    ok = offline()
    registered = any(
        isinstance(route, APIRoute)
        and route.path == "/webhooks/stripe"
        and "POST" in route.methods
        for route in app.routes
    )
    print("PASS" if registered else "FAIL", "webhook POST registered")
    if not (ok and registered):
        return False
    if online:
        try:
            with redirect_stdout(StringIO()):
                ok = stripe_client.verify(dry_run=False)
        except stripe_client.BillingError:
            ok = False
        print("PASS" if ok else "FAIL", "online price verification")
    return ok


def health(db: Session, hours: int, now: datetime | None = None) -> bool:
    """Summarize recent outcomes and outstanding risks across all workspaces.

    Args:
        db: Dedicated operator session, closed without committing by the CLI.
        hours: Receipt window. Outstanding risks never age out of the report.
        now: Optional naive UTC reference for boundary tests.

    Returns:
        False for stale receipts or past-due workspaces outside grace.
    """
    from app.core.config import settings
    from app.models.billing import BillingSubscription as Sub
    from app.models.billing import StripeEvent as Event
    from app.models.identity import Workspace

    clock = now or datetime.now(timezone.utc).replace(tzinfo=None)
    start = clock - timedelta(hours=hours)
    print(f"Event outcomes ({hours}h)")
    outcomes = {
        "changed",
        "unchanged",
        "ignored",
        "unknown_customer",
        "rejected_mismatch",
        "rejected_unknown_price",
        "disabled",
        "duplicate",
    }
    for outcome, count in db.execute(
        select(Event.outcome, func.count())
        .where(Event.received_at >= start)
        .group_by(Event.outcome)
        .order_by(Event.outcome)
    ):
        label = outcome if outcome in outcomes else "other"
        print(" ", label if outcome is not None else "pending", count)
    newest = db.scalar(select(func.max(Event.received_at)))
    print("Newest event UTC", newest.isoformat() if newest else "none")
    stale, oldest = db.execute(
        select(func.count(), func.min(Event.received_at)).where(
            Event.processed_at.is_(None),
            Event.received_at < clock - timedelta(minutes=10),
        )
    ).one()
    print("Stale receipts", stale)
    if oldest:
        print(
            "Oldest pending age seconds", int((clock - oldest).total_seconds())
        )
    print("Subscriptions")
    for status, count in db.execute(
        select(Sub.status, func.count())
        .group_by(Sub.status)
        .order_by(Sub.status)
    ):
        print(" ", status, count)
    healthy = not stale
    grace = timedelta(days=settings.BILLING_PAST_DUE_GRACE_DAYS)
    for workspace, since in db.execute(
        select(Sub.workspace_id, Sub.past_due_since)
        .where(Sub.status == "past_due")
        .order_by(Sub.workspace_id)
    ):
        end = since + grace if since else None
        expired = end is None or clock >= end
        print(
            "Past due",
            workspace,
            "grace end UTC",
            end.isoformat() if end else "unknown",
            "outside grace" if expired else "in grace",
        )
        healthy = healthy and not expired
    for workspace in db.scalars(
        select(Workspace.id)
        .outerjoin(Sub, Workspace.id == Sub.workspace_id)
        .where(Workspace.plan.in_(("pro", "team")), Sub.workspace_id.is_(None))
        .order_by(Workspace.id)
    ):
        print("Operator comp", workspace)
    return healthy
