"""Bio migration against disposable PostgreSQL, preserving existing records."""

from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy import text

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_bio_migration_roundtrip(pg_engine):
    with pg_engine.connect() as conn:
        tx = conn.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = conn
            command.downgrade(cfg, "0013")
            conn.execute(
                text(
                    "INSERT INTO urls(short_code,long_url) "
                    "VALUES ('bio-migrate','https://example.com')"
                )
            )
            command.upgrade(cfg, "0014")
            assert (
                conn.scalar(text("SELECT version_num FROM alembic_version"))
                == "0014"
            )
            assert (
                conn.scalar(
                    text(
                        "SELECT count(*) FROM pg_class "
                        "WHERE relname IN ('bio_pages','bio_links') AND "
                        "relrowsecurity"
                    )
                )
                == 2
            )
            assert not any(
                f["constrained_columns"] == ["created_by_user_id"]
                for f in inspect(conn).get_foreign_keys("bio_pages")
            )
            command.downgrade(cfg, "0013")
            assert "bio_pages" not in inspect(conn).get_table_names()
            assert (
                conn.scalar(
                    text(
                        (
                            "SELECT long_url FROM urls WHERE "
                            "short_code='bio-migrate'"
                        )
                    )
                )
                == "https://example.com"
            )
            command.upgrade(cfg, "0014")
        finally:
            tx.rollback()


def test_parallel_bio_saves_respect_daily_cap(database, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    from uuid import uuid4

    from fastapi import HTTPException
    from sqlalchemy import func
    from sqlalchemy import select

    from app.api.principal import Principal
    from app.core.config import settings
    from app.models.identity import User
    from app.models.identity import Workspace
    from app.models.identity import WorkspaceMember
    from app.models.trust import BioPage
    from app.models.trust import DailyCreation
    from app.models.url import URL
    from app.services import bio_pages as bio
    from app.services.api_keys import utcnow

    user, workspace = str(uuid4()), str(uuid4())
    with database() as db:
        db.add(
            User(
                id=user,
                email="race@example.test",
                email_verified=True,
                created_at=utcnow() - timedelta(days=3),
            )
        )
        db.add(Workspace(id=workspace, name="Race", slug="bio-" + workspace))
        db.flush()
        db.add(
            WorkspaceMember(workspace_id=workspace, user_id=user, role="owner")
        )
        db.commit()
    monkeypatch.setattr(settings, "FREE_DAILY_LINKS", 1)
    monkeypatch.setattr(bio, "daily_views", lambda _: [])
    monkeypatch.setattr(bio, "delete_cache", lambda _: None)
    principal = Principal(
        workspace,
        "owner",
        frozenset(),
        "user",
        user_id=user,
        email_verified=True,
    )
    payload = bio.BioInput.model_validate(
        {
            "handle": "race-" + workspace[:8],
            "display_name": "Race",
            "links": [{"title": "x", "long_url": "https://example.com"}],
        }
    )

    def save():
        with database() as db:
            try:
                bio.save_page(db, principal, payload)
                return 200
            except HTTPException as exc:
                return exc.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: save(), range(2)))
    assert sorted(results) == [200, 429]
    with database() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(URL)
                .where(URL.workspace_id == workspace)
            )
            == 1
        )
        assert (
            db.scalar(
                select(func.count())
                .select_from(BioPage)
                .where(BioPage.workspace_id == workspace)
            )
            == 1
        )
        assert (
            db.scalar(
                select(DailyCreation.count).where(DailyCreation.user_id == user)
            )
            == 1
        )
