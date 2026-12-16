from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from alembic import command
from alembic.config import Config
from app.models.identity import ANONYMOUS_WORKSPACE_ID as SYSTEM
from app.services import anonymous as anon

pytestmark = pytest.mark.integration


def test_anonymous_migration(pg_engine):
    with pg_engine.connect() as conn:
        tx = conn.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = conn
            command.downgrade(cfg, "0015")
            conn.execute(
                text(
                    "INSERT INTO urls(short_code,long_url,created_via) "
                    "VALUES ('prior16','https://example.org','human')"
                )
            )
            command.upgrade(cfg, "0016")
            assert (
                conn.scalar(
                    text("SELECT plan FROM workspaces WHERE id=:id"),
                    {"id": SYSTEM},
                )
                == "free"
            )
            assert not conn.scalar(
                text(
                    (
                        "SELECT count(*) FROM workspace_members WHERE "
                        "workspace_id=:id"
                    )
                ),
                {"id": SYSTEM},
            )
            assert conn.scalar(
                text(
                    (
                        "SELECT relrowsecurity FROM pg_class WHERE "
                        "oid='urls'::regclass"
                    )
                )
            )
            conn.execute(
                text(
                    "INSERT INTO urls(short_code,long_url,created_via,"
                    "workspace_id) "
                    "VALUES ('anon16','https://example.org','anonymous',:id)"
                ),
                {"id": SYSTEM},
            )
            with pytest.raises(IntegrityError), conn.begin_nested():
                conn.execute(
                    text(
                        "UPDATE urls SET created_via='invalid' "
                        "WHERE short_code='anon16'"
                    )
                )
            command.downgrade(cfg, "0015")
            assert not conn.scalar(
                text("SELECT count(*) FROM workspaces WHERE id=:id"),
                {"id": SYSTEM},
            )
            assert not conn.scalar(
                text("SELECT count(*) FROM urls WHERE short_code='anon16'")
            )
            assert (
                conn.scalar(
                    text(
                        (
                            "SELECT created_via FROM urls WHERE "
                            "short_code='prior16'"
                        )
                    )
                )
                == "human"
            )
            with pytest.raises(IntegrityError), conn.begin_nested():
                conn.execute(
                    text(
                        "UPDATE urls SET created_via='anonymous' "
                        "WHERE short_code='prior16'"
                    )
                )
        finally:
            tx.rollback()


def test_redis_windows(stack, monkeypatch):
    from app.core.config import settings

    now = [86400 * 19000 + 10]
    monkeypatch.setattr(anon, "time", SimpleNamespace(time=lambda: now[0]))
    monkeypatch.setattr(anon, "verify_captcha", Mock())
    for name, value in dict(
        ANONYMOUS_SHORTEN_ENABLED=True,
        ANON_ATTEMPTS_PER_MINUTE=2,
        ANON_CREATES_PER_MINUTE=1,
        ANON_DAILY_CAP=2,
    ).items():
        monkeypatch.setattr(settings, name, value)

    def post(peer):
        monkeypatch.setattr(stack.client._transport, "client", (peer, 50000))
        return stack.client.post(
            "/shorten/anonymous",
            json={
                "turnstile_token": "fixture",
                "long_url": "https://example.org/",
            },
            headers={"X-Forwarded-For": peer},
        )

    assert post("192.0.2.1").status_code == 200
    assert post("192.0.2.2").headers["retry-after"] == "50"
    assert post("192.0.2.3").status_code == 429
    assert anon.verify_captcha.call_count == 2
    now[0] += 60
    assert post("192.0.2.1").status_code == 200
    now[0] += 60
    assert post("192.0.2.2").headers["retry-after"] == str(86400 - 130)
    assert all(stack.redis.ttl(k) > 0 for k in stack.redis.scan_iter("anon:*"))
    now[0] += 86400 - 130
    assert post("192.0.2.2").status_code == 200
