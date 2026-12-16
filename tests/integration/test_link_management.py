"""Real PostgreSQL migration and Redis-backed archive lifecycle."""

from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy import text

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_migration_0010_roundtrip(pg_engine):
    with pg_engine.connect() as connection:
        transaction = connection.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = connection
            command.downgrade(cfg, "0009")
            connection.execute(
                text(
                    "INSERT INTO urls (short_code, long_url) "
                    "VALUES ('migration-kept', 'https://example.com')"
                )
            )
            command.upgrade(cfg, "0010")
            assert connection.execute(
                text(
                    "SELECT title, archived_at FROM urls "
                    "WHERE short_code='migration-kept'"
                )
            ).one() == (None, None)
            assert connection.scalar(
                text(
                    "SELECT relrowsecurity FROM pg_class "
                    "WHERE oid='link_tags'::regclass"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO link_tags(url_id,workspace_id,tag) "
                    "SELECT id,workspace_id,'test' FROM urls "
                    "WHERE short_code='migration-kept'"
                )
            )
            command.downgrade(cfg, "0009")
            assert (
                connection.scalar(
                    text(
                        (
                            "SELECT long_url FROM urls WHERE "
                            "short_code='migration-kept'"
                        )
                    )
                )
                == "https://example.com"
            )
            assert "link_tags" not in inspect(connection).get_table_names()
            command.upgrade(cfg, "head")
        finally:
            transaction.rollback()


def test_archive_real_cache_and_tags(stack):
    client = stack.client
    response = client.post(
        "/shorten", json={"long_url": "https://example.com/"}
    )
    assert response.status_code == 200
    code = response.json()["short_code"]
    assert client.get("/" + code, follow_redirects=False).status_code == 307
    response = client.patch(
        "/urls/" + code,
        json={"archived": True, "tags": [" News ", "news"], "title": "Sample"},
    )
    assert response.status_code == 200
    assert response.json()["tags"] == ["news"]
    assert client.get("/" + code, follow_redirects=False).status_code == 404
    assert (
        client.get(
            "/urls", params={"status": "archived", "tag": "news"}
        ).json()[0]["short_code"]
        == code
    )
    assert (
        client.patch("/urls/" + code, json={"archived": False}).status_code
        == 200
    )
    assert client.get("/" + code, follow_redirects=False).status_code == 307
