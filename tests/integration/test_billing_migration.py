"""Round-trip billing DDL with PostgreSQL and preserve existing tenants."""

from uuid import uuid4

import pytest
from sqlalchemy import inspect
from sqlalchemy import text

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_billing_migration(pg_engine):
    with pg_engine.connect() as conn:
        tx = conn.begin()
        try:
            cfg = Config("alembic.ini")
            cfg.attributes["connection"] = conn
            names = {
                "billing_customers",
                "billing_subscriptions",
                "stripe_events",
            }
            command.downgrade(cfg, "0016")
            assert names.isdisjoint(inspect(conn).get_table_names())
            ws = str(uuid4())
            conn.execute(
                text(
                    "INSERT INTO workspaces(id,name,slug) "
                    "VALUES (:id,'fixture','billingfixture')"
                ),
                {"id": ws},
            )
            command.upgrade(cfg, "head")
            for table in names:
                assert conn.scalar(
                    text(
                        "SELECT relrowsecurity FROM pg_class "
                        "WHERE relname=:name"
                    ),
                    {"name": table},
                )
            assert any(
                i["column_names"] == ["received_at"]
                for i in inspect(conn).get_indexes("stripe_events")
            )
            conn.execute(
                text(
                    "INSERT INTO billing_customers "
                    "(workspace_id,stripe_customer_id) VALUES (:id,'fixture')"
                ),
                {"id": ws},
            )
            command.downgrade(cfg, "0016")
            assert names.isdisjoint(inspect(conn).get_table_names())
            assert (
                conn.scalar(
                    text("SELECT plan FROM workspaces WHERE id=:id"), {"id": ws}
                )
                == "free"
            )
        finally:
            tx.rollback()
