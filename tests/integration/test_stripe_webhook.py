"""Check both billing races in independent PostgreSQL transactions."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.billing import BillingCustomer
from app.models.billing import StripeEvent
from app.models.identity import User
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.schemas.billing import CheckoutRequest
from app.services.billing import console
from app.services.billing import webhook

pytestmark = pytest.mark.integration


def test_billing_concurrency(pg_engine, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "test")
    price = uuid4().hex
    monkeypatch.setattr(settings, "STRIPE_PRICE_PRO_MONTHLY", price)
    tenant, actor, customer, event_id = (str(uuid4()) for _ in range(4))
    with Session(pg_engine) as db:
        db.add(Workspace(id=tenant, name="Fixture", slug=tenant))
        db.add(
            User(
                id=actor, email=actor + "@example.invalid", email_verified=True
            )
        )
        db.commit()
    barrier = Barrier(2, timeout=8)

    def checkout(_):
        with Session(pg_engine) as db:
            owner = db.get(User, actor)
            ws = db.get(Workspace, tenant, with_for_update=True)

            def check_free():
                assert not db.in_transaction()
                # Both callers must be in the fake network call before
                # probing, or the other caller may still be in phase one.
                if barrier.wait() == 0:
                    with Session(pg_engine) as probe:
                        assert probe.get(
                            Workspace, tenant, with_for_update={"nowait": True}
                        )
                barrier.wait()

            def create(*args, **kwargs):
                check_free()
                return {"id": customer}

            def start(*args):
                check_free()
                return {
                    "url": "https://" + "checkout.stripe.com/" + uuid4().hex
                }

            client = Mock(create_customer=create, create_checkout=start)
            return console.checkout(
                db,
                ws,
                owner,
                CheckoutRequest(plan="pro", interval="month"),
                client,
            )

    with ThreadPoolExecutor(2) as pool:
        assert len(list(pool.map(checkout, range(2)))) == 2
    with Session(pg_engine) as db:
        assert db.scalars(
            select(BillingCustomer.stripe_customer_id).where(
                BillingCustomer.workspace_id == tenant
            )
        ).all() == [customer]
    sub = "sub_" + uuid4().hex
    client = Mock()
    client.retrieve_subscription.return_value = dict(
        id=sub,
        customer=customer,
        status="active",
        items={"data": [{"price": price}]},
        current_period_end=1900000000,
        livemode=False,
    )
    event = dict(
        id=event_id,
        type="customer.subscription.created",
        livemode=False,
        data={"object": {"customer": customer, "id": sub}},
    )

    def deliver(_):
        with Session(pg_engine) as db:
            barrier.wait()
            return webhook.process(db, event, client=client)

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(deliver, range(2))) == ["changed", "duplicate"]
    client.retrieve_subscription.assert_called_once_with(sub)
    with Session(pg_engine) as db:
        assert db.get(StripeEvent, event_id).processed_at
        actions = db.scalars(
            select(AuditLog.action).where(AuditLog.workspace_id == tenant)
        ).all()
        assert actions.count("billing.subscription_changed") == 1
        assert actions.count("billing.checkout_started") == 2
