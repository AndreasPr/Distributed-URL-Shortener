"""Additive attribution migration and workspace query evidence on PostgreSQL."""

from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_attribution_migration_roundtrip(pg_engine):
    with pg_engine.connect() as conn:
        tx = conn.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = conn
            command.downgrade(cfg, "0014")
            conn.execute(
                text(
                    "INSERT INTO urls(short_code,long_url) "
                    "VALUES ('origin-old','https://example.com')"
                )
            )
            command.upgrade(cfg, "0015")
            assert conn.execute(
                text(
                    "SELECT created_via,agent_label FROM urls "
                    "WHERE short_code='origin-old'"
                )
            ).one() == (None, None)
            assert conn.scalar(
                text("SELECT relrowsecurity FROM pg_class WHERE relname='urls'")
            )
            for value in ("human", "api", "agent"):
                conn.execute(
                    text(
                        "UPDATE urls SET created_via=:value "
                        "WHERE short_code='origin-old'"
                    ),
                    {"value": value},
                )
            with pytest.raises(IntegrityError), conn.begin_nested():
                conn.execute(
                    text(
                        "UPDATE urls SET created_via='imposter' "
                        "WHERE short_code='origin-old'"
                    )
                )
            for query in (
                "SELECT created_via,count(*) FROM urls "
                "WHERE workspace_id='00000000-0000-0000-0000-000000000001' "
                "AND deleted_at IS NULL GROUP BY created_via",
                "SELECT * FROM urls "
                "WHERE workspace_id='00000000-0000-0000-0000-000000000001' "
                "AND deleted_at IS NULL AND created_via='agent' LIMIT 20",
            ):
                print(
                    "\nATTRIBUTION EXPLAIN:\n"
                    + "\n".join(
                        conn.execute(text("EXPLAIN " + query)).scalars()
                    )
                )
            command.downgrade(cfg, "0014")
            assert "created_via" not in {
                c["name"] for c in inspect(conn).get_columns("urls")
            }
            assert (
                conn.scalar(
                    text(
                        (
                            "SELECT long_url FROM urls WHERE "
                            "short_code='origin-old'"
                        )
                    )
                )
                == "https://example.com"
            )
            command.upgrade(cfg, "0015")
        finally:
            tx.rollback()


def test_real_postgres_agent_creation_paths(stack):
    from app.core.config import settings
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from tests.integration.conftest import wait_for

    headers = {
        "X-Relaymark-Client": "mcp",
        "X-Relaymark-Agent-Label": "PG Agent",
    }
    single = stack.client.post(
        "/shorten", headers=headers, json={"long_url": "https://example.com"}
    )
    assert single.status_code == 200, single.text
    assert single.json()["created_via"] == "agent"
    bulk = stack.client.post(
        "/urls/bulk",
        headers=headers,
        json={"rows": [{"long_url": "https://example.com/bulk"}]},
    )
    assert bulk.status_code == 200, bulk.text
    assert bulk.json()["rows"][0]["agent_label"] == "PG Agent"
    bio = stack.client.put(
        f"/workspaces/{DEFAULT_WORKSPACE_ID}/bio",
        headers=headers,
        json={
            "handle": "pg-origin",
            "display_name": "PG origin",
            "links": [
                {"title": "Example", "long_url": "https://example.com/bio"}
            ],
        },
    )
    assert bio.status_code == 200, bio.text
    rows = stack.client.get("/urls?created_via=agent").json()
    assert len(rows) == 3 and all(r["agent_label"] == "PG Agent" for r in rows)
    counts = stack.client.get(
        f"/workspaces/{DEFAULT_WORKSPACE_ID}/usage"
    ).json()
    assert counts["attribution"] == {
        "human": 0,
        "api": 0,
        "agent": 3,
        "unknown": 0,
    }
    for row in rows:
        response = stack.client.get(
            "/" + row["short_code"], follow_redirects=False
        )
        assert response.status_code == 307
    # Only explicit redirect calls create clicks; the origin never enters
    # events.
    wait_for(lambda: stack.redis.xlen(settings.EVENT_TOPIC) == 3)
    assert all(
        "PG Agent" not in str(event)
        for event in stack.redis.xrange(settings.EVENT_TOPIC)
    )
