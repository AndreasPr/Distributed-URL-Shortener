"""Real PostgreSQL locking and index evidence; disposable databases only."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

from fastapi import HTTPException
import pytest
from sqlalchemy import inspect
from sqlalchemy import select
from sqlalchemy import text

from alembic import command
from alembic.config import Config
from app.core.config import settings
from app.models.identity import Workspace
from app.models.identity import WorkspaceInvite
from app.services.api_keys import create_key
from app.services.entitlements import enforce_members
from app.services.entitlements import key_count
from app.services.entitlements import member_count

pytestmark = pytest.mark.integration


def test_indexes_upgrade_downgrade_and_explain(pg_engine):
    with pg_engine.connect() as connection:
        tx = connection.begin()
        try:
            cfg = Config(
                str(Path(__file__).resolve().parents[2] / "alembic.ini")
            )
            cfg.attributes["connection"] = connection
            command.downgrade(cfg, "0011")
            for table in ("urls", "api_keys"):
                assert not any(
                    i["column_names"][0] == "workspace_id"
                    for i in inspect(connection).get_indexes(table)
                )
            connection.execute(
                text(
                    "INSERT INTO urls(short_code,long_url,archived_at) "
                    "VALUES ('index-evidence','https://example.com',now())"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO api_keys(name,key_hash,prefix,scopes) "
                    "VALUES ('index-fixture',repeat('0',64),'fixture',"
                    "'[\"read\"]')"
                )
            )
            command.upgrade(cfg, "head")
            assert (
                connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
                == "0016"
            )
            plans = []
            for table, flag, name in [
                ("urls", "deleted_at", "ix_urls_workspace_deleted"),
                ("api_keys", "revoked_at", "ix_api_keys_workspace_revoked"),
            ]:
                idx = next(
                    i
                    for i in inspect(connection).get_indexes(table)
                    if i["name"] == name
                )
                assert idx["column_names"] == ["workspace_id", flag]
                query = (
                    f"SELECT count(*) FROM {table} WHERE "
                    "workspace_id='00000000-0000-0000-0000-000000000001' "
                    f"AND {flag} IS NULL"
                )
                plans += [query, *connection.scalars(text("EXPLAIN " + query))]
                assert connection.scalar(
                    text(
                        "SELECT relrowsecurity FROM pg_class "
                        f"WHERE oid='{table}'::regclass"
                    )
                )
            print(
                (
                    "\nREAL POSTGRESQL EXPLAIN (usage and creation "
                    "share URL predicate):\n"
                )
                + "\n".join(plans)
            )
            command.downgrade(cfg, "0011")
            assert (
                connection.scalar(
                    text(
                        (
                            "SELECT count(*) FROM api_keys WHERE "
                            "name='index-fixture'"
                        )
                    )
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        (
                            "SELECT count(*) FROM urls WHERE "
                            "short_code='index-evidence'"
                        )
                    )
                )
                == 1
            )
            for table in ("urls", "api_keys"):
                assert not any(
                    i["column_names"][0] == "workspace_id"
                    for i in inspect(connection).get_indexes(table)
                )
            command.upgrade(cfg, "head")
        finally:
            tx.rollback()


@pytest.mark.parametrize("kind", ["keys", "members"])
def test_parallel_additions_serialize(database, monkeypatch, kind):
    monkeypatch.setattr(settings, "FREE_WORKSPACE_API_KEYS", 1)
    monkeypatch.setattr(settings, "FREE_WORKSPACE_MEMBERS", 1)
    workspace_id = str(uuid4())
    with database() as db:
        db.add(
            Workspace(id=workspace_id, name="Race", slug="race-" + workspace_id)
        )
        db.commit()
    barrier = Barrier(2)

    def add(number):
        with database() as db:
            barrier.wait()
            try:
                if kind == "keys":
                    create_key(
                        db, "synthetic", ["read"], workspace_id=workspace_id
                    )
                else:
                    workspace = db.scalar(
                        select(Workspace)
                        .where(Workspace.id == workspace_id)
                        .with_for_update()
                    )
                    enforce_members(db, workspace)
                    db.add(
                        WorkspaceInvite(
                            workspace_id=workspace_id,
                            email=f"{number}@example.test",
                            role="member",
                        )
                    )
                    db.commit()
                return 201
            except HTTPException as exc:
                db.rollback()
                return exc.status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(add, [1, 2])) == [201, 402]
    with database() as db:
        assert (key_count if kind == "keys" else member_count)(
            db, workspace_id
        ) == 1


def test_smoke_prod_path_with_free_defaults(
    stack, analytics_worker, capsys, monkeypatch
):
    from scripts.smoke_prod import smoke

    monkeypatch.setattr(settings, "FREE_DAILY_LINKS", 20)
    monkeypatch.setattr(settings, "FREE_WORKSPACE_LINKS", 200)
    monkeypatch.setattr(settings, "FREE_WORKSPACE_API_KEYS", 5)

    class LocalSession:
        def request(self, method, url, *, timeout, allow_redirects, **kwargs):
            return stack.client.request(
                method, url, follow_redirects=allow_redirects, **kwargs
            )

    smoke(
        LocalSession(),
        "http://testserver",
        "http://testserver",
        stack.keys["admin"],
    )
    output = capsys.readouterr().out
    assert "PASS: livez, health, exact 307/Location, analytics" in output
    assert stack.keys["admin"] not in output
    from app.models.identity import DEFAULT_WORKSPACE_ID

    usage = stack.client.get(
        f"/workspaces/{DEFAULT_WORKSPACE_ID}/usage",
        headers={"X-API-Key": stack.keys["read"]},
    )
    assert usage.status_code == 200
    assert usage.headers["cache-control"] == "no-store"
    assert usage.json()["meters"][0]["used"] == 1
    assert (
        stack.client.get(
            f"/workspaces/{uuid4()}/usage",
            headers={"X-API-Key": stack.keys["read"]},
        ).status_code
        == 404
    )
