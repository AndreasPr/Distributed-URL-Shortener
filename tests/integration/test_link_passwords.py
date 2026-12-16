"""Password migration and enforcement against disposable PostgreSQL/Redis."""

from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy import text

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_password_migration_existing_rows(pg_engine):
    with pg_engine.connect() as connection:
        transaction = connection.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = connection
            command.downgrade(cfg, "0010")
            connection.execute(
                text(
                    "INSERT INTO urls(short_code,long_url) "
                    "VALUES ('password-migration','https://example.com')"
                )
            )
            command.upgrade(cfg, "head")
            assert connection.execute(
                text(
                    "SELECT password_hash,password_set_at FROM urls "
                    "WHERE short_code='password-migration'"
                )
            ).one() == (None, None)
            assert connection.scalar(
                text(
                    (
                        "SELECT relrowsecurity FROM pg_class WHERE "
                        "oid='urls'::regclass"
                    )
                )
            )
            command.downgrade(cfg, "0010")
            assert "password_hash" not in {
                column["name"]
                for column in inspect(connection).get_columns("urls")
            }
            assert (
                connection.scalar(
                    text(
                        "SELECT long_url FROM urls "
                        "WHERE short_code='password-migration'"
                    )
                )
                == "https://example.com"
            )
            command.upgrade(cfg, "head")
        finally:
            transaction.rollback()


def test_real_redis_password_lifecycle(stack, monkeypatch):
    from app.core.config import settings
    from app.services import link_passwords as pw

    monkeypatch.setattr(settings, "CLIENT_IP_MODE", "peer_only")
    client = stack.client
    response = client.post(
        "/shorten",
        json={"long_url": "https://example.com/", "password": "synthetic-only"},
    )
    assert response.status_code == 200, response.text
    code = response.json()["short_code"]
    for path in [
        "/urls",
        "/urls/" + code,
        "/urls/" + code + "/status",
        "/analytics/" + code,
    ]:
        public = client.get(path, headers={"X-API-Key": ""})
        assert public.status_code == 401
        assert (
            "example.com" not in public.text
            and "password_hash" not in public.text
        )
    for _ in range(2):
        prompt = client.get("/" + code, follow_redirects=False)
        assert prompt.status_code == 307 and prompt.headers[
            "location"
        ].endswith("/unlock/" + code)
    assert client.get("/warnings/" + code).status_code == 404
    assert client.post("/warnings/" + code + "/continue").status_code == 404
    for index in range(5):
        result = client.post("/unlock/" + code, json={"password": "wrong-only"})
        assert result.status_code == (429 if index == 4 else 401)
    assert int(result.headers["retry-after"]) == 30
    assert (
        client.post(
            "/unlock/" + code, json={"password": "synthetic-only"}
        ).status_code
        == 429
    )
    assert (
        client.patch(
            "/urls/" + code, json={"password": "replacement-only"}
        ).status_code
        == 200
    )
    assert client.post(
        "/unlock/" + code, json={"password": "replacement-only"}
    ).json() == {"redirect_url": "https://example.com/"}
    assert (
        client.patch("/urls/" + code, json={"password": None}).status_code
        == 200
    )
    assert (
        client.get("/" + code, follow_redirects=False).headers["location"]
        == "https://example.com/"
    )
    # Exercise actual Lua math with a controlled clock, including the cap.
    now = [1000.0]
    attempts = pw.Attempts(clock=lambda: now[0])
    for delay in [30, 60, 120, 240, 480, 900, 900]:
        for index in range(5):
            attempts.admit("synthetic-counter", None)
            assert attempts.failed("synthetic-counter", None) == (
                delay if index == 4 else 0
            )
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            attempts.admit("synthetic-counter", None)
        assert exc.value.status_code == 429
        now[0] += delay
    attempts.clear("synthetic-counter", None)
    attempts.admit("synthetic-counter", None)


def test_unlock_redis_outage_fails_closed_with_real_client(stack, monkeypatch):
    import redis

    from app.cache import redis_client as cache
    from app.core.config import settings

    monkeypatch.setattr(settings, "CLIENT_IP_MODE", "peer_only")
    result = stack.client.post(
        "/shorten",
        json={"long_url": "https://example.com/", "password": "synthetic-only"},
    )
    assert result.status_code == 200
    code = result.json()["short_code"]
    # Keep the healthy container for fixture cleanup; a real Redis client
    # targets
    # a deliberately unused loopback port, proving no local-limit fallback.
    failed = redis.Redis(
        host="127.0.0.1", port=1, socket_connect_timeout=0.1, socket_timeout=0.1
    )
    monkeypatch.setattr(cache, "redis_client", failed)
    try:
        response = stack.client.post(
            "/unlock/" + code, json={"password": "synthetic-only"}
        )
        assert response.status_code == 503
        assert response.headers["cache-control"] == "no-store"
        assert "example.com" not in response.text
    finally:
        failed.close()
