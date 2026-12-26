"""Probe workspace and mapping locks from a separate PostgreSQL connection."""

from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.billing import BillingCustomer
from app.models.identity import Workspace
from app.services.billing import console

pytestmark = pytest.mark.integration


def test_sync_releases_transaction(pg_engine, monkeypatch):
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    monkeypatch.setattr(settings, "STRIPE_MODE", "test")
    tenant, actor, customer, price = (str(uuid4()) for _ in range(4))
    monkeypatch.setattr(settings, "STRIPE_PRICE_TEAM_MONTHLY", price)
    with Session(pg_engine) as db:
        db.add(Workspace(id=tenant, name="Fixture", slug=tenant))
        db.flush()
        db.add(
            BillingCustomer(workspace_id=tenant, stripe_customer_id=customer)
        )
        db.commit()

        def fetch(identifier, limit):
            assert identifier == customer
            assert not db.in_transaction()
            with Session(pg_engine) as probe:
                for model in (Workspace, BillingCustomer):
                    assert probe.get(
                        model, tenant, with_for_update={"nowait": True}
                    )
            return {
                "data": [
                    dict(
                        customer=identifier,
                        status="active",
                        created=100,
                        id="sub_" + uuid4().hex,
                        livemode=False,
                        current_period_end=1900000000,
                        items={"data": [{"price": price}]},
                    )
                ]
            }

        client = Mock(list_subscriptions=fetch)
        assert console.sync(db, tenant, actor, client).effective_plan == "team"
        assert not db.in_transaction()
    with Session(pg_engine) as other:
        assert other.get(Workspace, tenant).plan == "team"
