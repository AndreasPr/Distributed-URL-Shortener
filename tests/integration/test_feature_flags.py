"""Disposable PostgreSQL audit protections and transactional flag changes."""

from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import inspect
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.integration


def test_flag_migration_and_immutable_audit(pg_engine):
    with pg_engine.connect() as connection:
        tx = connection.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = connection
            command.downgrade(cfg, "0012")
            connection.execute(
                text(
                    "INSERT INTO urls(short_code,long_url) "
                    "VALUES ('flag-migration','https://example.com')"
                )
            )
            command.upgrade(cfg, "0013")
            assert (
                connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
                == "0013"
            )
            actor = str(uuid4())
            for name, age in [
                ("llm", 100),
                ("llm", 40),
                ("llm", 39),
                ("signups", 1),
                ("signups", 0),
            ]:
                connection.execute(
                    text(
                        "INSERT INTO feature_flag_events(flag,old_value,ne"
                        "w_value,"
                        "reason,actor_user_id,created_at) VALUES "
                        "(:name,true,false,"
                        "'private',:actor,CURRENT_TIMESTAMP - "
                        "(:age * INTERVAL '1 day'))"
                    ),
                    {"name": name, "actor": actor, "age": age},
                )
            ids = connection.execute(
                text("SELECT id,flag FROM feature_flag_events ORDER BY id")
            ).all()
            for statement in [
                (
                    f"UPDATE feature_flag_events SET reason='changed' "
                    f"WHERE id={ids[0].id}"
                ),
                f"DELETE FROM feature_flag_events WHERE id={ids[2].id}",
                f"DELETE FROM feature_flag_events WHERE id={ids[3].id}",
                "TRUNCATE feature_flag_events",
            ]:
                with pytest.raises(DBAPIError):
                    with connection.begin_nested():
                        connection.execute(text(statement))
            connection.execute(
                text("DELETE FROM feature_flag_events WHERE id=:id"),
                {"id": ids[0].id},
            )
            # Forty days is eligible for the trigger floor, not app retention.
            connection.execute(
                text("DELETE FROM feature_flag_events WHERE id=:id"),
                {"id": ids[1].id},
            )
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM feature_flag_events")
                )
                == 3
            )
            assert connection.scalar(
                text(
                    "SELECT relrowsecurity FROM pg_class "
                    "WHERE oid='feature_flag_events'::regclass"
                )
            )
            command.downgrade(cfg, "0012")
            assert "feature_flags" not in inspect(connection).get_table_names()
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM pg_proc "
                        "WHERE proname='protect_feature_flag_events'"
                    )
                )
                == 0
            )
            assert (
                connection.scalar(
                    text(
                        (
                            "SELECT count(*) FROM urls WHERE "
                            "short_code='flag-migration'"
                        )
                    )
                )
                == 1
            )
            command.upgrade(cfg, "head")
        finally:
            tx.rollback()


def test_refresher_statement_timeout_returns_connection_and_stops(
    database, monkeypatch
):
    from threading import Event

    from sqlalchemy import event

    from app.core.config import settings
    import app.db.database as db_module
    from app.services.feature_flags import Snapshot

    monkeypatch.setattr(db_module, "SessionLocal", database)
    monkeypatch.setattr(settings, "FLAGS_STATEMENT_TIMEOUT_MS", 50)
    engine = database.kw["bind"]
    entered = Event()

    def stall(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("SELECT feature_flags.name"):
            entered.set()
            return "SELECT pg_sleep(5)", ()
        return statement, parameters

    event.listen(engine, "before_cursor_execute", stall, retval=True)
    snapshot = Snapshot()
    before = engine.pool.checkedout()
    try:
        snapshot.start()
        assert entered.wait(2)
        snapshot.stop()
        assert snapshot._thread is not None and not snapshot._thread.is_alive()
        assert engine.pool.checkedout() == before
        assert snapshot.values == {}
    finally:
        snapshot.stop()
        event.remove(engine, "before_cursor_execute", stall)
