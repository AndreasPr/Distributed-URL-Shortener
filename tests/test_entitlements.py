from datetime import datetime

from fastapi import HTTPException
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.trust import AuditLog
from app.services import entitlements as e


def test_free_defaults_and_fail_to_free():
    free = e.resolve_plan()
    assert (free.daily, free.total, free.members, free.api_keys) == (
        settings.FREE_DAILY_LINKS,
        settings.FREE_WORKSPACE_LINKS,
        5,
        5,
    )
    assert free.bulk_rows == settings.BULK_IMPORT_MAX_ROWS
    for name in ("pro", "team", "developer", "unknown"):
        assert e.resolve_plan(name) == free
    assert all(
        row["enforced"] == (row["name"] == "link_in_bio_pages")
        for row in e.catalog()["declared"]
    )


def test_exact_boundaries_and_preserved_errors(monkeypatch):
    p = e.resolve_plan()
    now = datetime(2026, 12, 3, 12)
    e.enforce_daily(p, p.daily - 1, 1, now)
    e.enforce_workspace_links(p, p.total - 1, 1)
    for call, status, code in [
        (
            lambda: e.enforce_daily(p, p.daily, 1, now),
            429,
            "daily_creation_limit",
        ),
        (
            lambda: e.enforce_workspace_links(p, p.total, 1),
            402,
            "workspace_link_limit",
        ),
    ]:
        with pytest.raises(HTTPException) as exc:
            call()
        assert (
            exc.value.status_code == status and exc.value.detail["code"] == code
        )
    e.enforce_bulk_rows(p.bulk_rows)
    with pytest.raises(ValueError):
        e.enforce_bulk_rows(p.bulk_rows + 1)
    monkeypatch.setattr(settings, "PASSWORD_LINKS_ENABLED", False)
    with pytest.raises(HTTPException) as exc:
        e.enforce_password_set()
    assert exc.value.detail["code"] == "password_links_disabled"


def test_cli_plan_function_active_only_and_audit(db_session):
    for name in ("pro", "team", "developer", "unknown"):
        with pytest.raises(ValueError):
            e.set_workspace_plan(db_session, W, name)
    assert db_session.scalar(select(AuditLog)) is None
    e.set_workspace_plan(db_session, W, "free")
    audit = db_session.scalar(select(AuditLog))
    assert audit.action == "workspace.plan_changed" and audit.actor_id == "cli"
    assert audit.details == {"old_plan": "free", "new_plan": "free"}


def test_cli_rejects_planned_and_audits(db_session, monkeypatch, capsys):
    from contextlib import nullcontext

    import app.cli as cli

    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(db_session))
    for plan in ["pro", "unknown"]:
        monkeypatch.setattr(
            "sys.argv",
            ["app.cli", "plan", "set", "--workspace", W, "--plan", plan],
        )
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 2
        assert "Only an active plan" in capsys.readouterr().err
    monkeypatch.setattr(
        "sys.argv",
        ["app.cli", "plan", "set", "--workspace", W, "--plan", "free"],
    )
    cli.main()
    assert (
        capsys.readouterr().out.strip() == '{"plan": "free", "changed": true}'
    )
    assert db_session.scalar(select(AuditLog)).actor_id == "cli"


def test_key_cap_grandfather_and_revoke(db_session, monkeypatch):
    from app.models.api_key import APIKey
    from app.services.api_keys import create_key
    from app.services.api_keys import revoke_key

    monkeypatch.setattr(settings, "FREE_WORKSPACE_API_KEYS", 8)
    for i in range(8):
        create_key(db_session, "synthetic", ["read"])
    monkeypatch.setattr(settings, "FREE_WORKSPACE_API_KEYS", 5)
    with pytest.raises(HTTPException) as exc:
        create_key(db_session, "synthetic", ["read"])
    assert (
        exc.value.status_code == 402 and exc.value.detail["limit"] == "api_keys"
    )
    assert e.key_count(db_session, W) == 8
    for key in list(db_session.scalars(select(APIKey)))[:4]:
        revoke_key(db_session, key.id)
    create_key(db_session, "replacement", ["read"])
    assert e.key_count(db_session, W) == 5


def test_usage_roles_scopes_isolation_and_member_cap(db_session, monkeypatch):
    from uuid import uuid4

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.workspaces import router
    from app.db.database import get_db
    from app.models.identity import User
    from app.models.identity import WorkspaceInvite
    from app.models.identity import WorkspaceMember
    from app.models.trust import DailyCreation
    from app.models.url import URL
    from app.services.api_keys import create_key
    from app.services.api_keys import utcnow

    uid = str(uuid4())
    db_session.add(
        User(id=uid, email="private@example.test", email_verified=True)
    )
    db_session.add(WorkspaceMember(workspace_id=W, user_id=uid, role="owner"))
    db_session.add(DailyCreation(user_id=uid, day=utcnow().date(), count=7))
    db_session.add_all(
        [
            URL(
                short_code="private-alias",
                long_url="https://private.example.test",
                workspace_id=W,
                archived_at=utcnow(),
            ),
            URL(
                short_code="deleted",
                long_url="https://example.com",
                workspace_id=W,
                deleted_at=utcnow(),
            ),
        ]
    )
    db_session.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    principal = Principal(
        user_id=uid,
        workspace_id=W,
        role="viewer",
        scopes=frozenset({"read"}),
        auth_method="user",
        email_verified=True,
    )
    app.dependency_overrides[get_principal] = lambda: principal
    with TestClient(app) as client:
        result = client.get(f"/workspaces/{W}/usage")
        assert (
            result.status_code == 200
            and result.headers["cache-control"] == "no-store"
        )
        meters = {m["name"]: m for m in result.json()["meters"]}
        assert (
            meters["daily_links"]["used"] == 7
            and meters["workspace_links"]["used"] == 1
        )
        for private in (
            uid,
            "private-alias",
            "private@example.test",
            "private.example.test",
        ):
            assert private not in result.text
        assert client.get(f"/workspaces/{uuid4()}/usage").status_code == 404
        key, raw = create_key(
            db_session, "reader", ["read"], created_by_user_id=uid
        )
        from dataclasses import replace

        principal = replace(
            principal, user_id=None, api_key_id=key.id, auth_method="api_key"
        )
        assert (
            client.get(f"/workspaces/{W}/usage").json()["meters"][0]["used"]
            == 7
        )
        assert (
            client.get("/admin/usage").status_code == 404
        )  # not mounted, no new global endpoint
        principal = replace(
            principal,
            user_id=uid,
            api_key_id=None,
            auth_method="user",
            role="owner",
            scopes=frozenset({"admin"}),
        )
        monkeypatch.setattr(settings, "FREE_WORKSPACE_MEMBERS", 5)
        for i in range(4):
            assert (
                client.post(
                    f"/workspaces/{W}/members",
                    json={"email": f"invite{i}@example.test"},
                ).status_code
                == 201
            )
        denied = client.post(
            f"/workspaces/{W}/members", json={"email": "sixth@example.test"}
        )
        assert (
            denied.status_code == 402
            and denied.json()["detail"]["limit"] == "members"
        )
        assert e.member_count(db_session, W) == 5
        db_session.add_all(
            [
                WorkspaceInvite(
                    workspace_id=W,
                    email=f"legacy{i}@example.test",
                    role="member",
                )
                for i in range(3)
            ]
        )
        db_session.commit()
        assert e.member_count(db_session, W) == 8
        assert (
            client.post(
                f"/workspaces/{W}/members", json={"email": "ninth@example.test"}
            ).status_code
            == 402
        )


def test_free_catalog_artifact_matches_module(monkeypatch):
    import json
    from pathlib import Path

    for name, value in {
        "FREE_DAILY_LINKS": 20,
        "FREE_WORKSPACE_LINKS": 200,
        "FREE_WORKSPACE_MEMBERS": 5,
        "FREE_WORKSPACE_API_KEYS": 5,
        "BULK_IMPORT_MAX_ROWS": 100,
        "BULK_IMPORT_ENABLED": True,
        "PASSWORD_LINKS_ENABLED": True,
    }.items():
        monkeypatch.setattr(settings, name, value)
    from app.services.billing.console import _catalog
    from scripts.generate_plan_catalog import generate

    fixture = Path("frontend/lib/plan-catalog.json").read_text()
    assert json.loads(fixture) == json.loads(generate())
    catalog = json.loads(fixture)
    paid = catalog.pop("paid")
    assert catalog == e.catalog()
    monkeypatch.setattr(settings, "BILLING_ENABLED", True)
    assert paid == [plan.model_dump() for plan in _catalog()]


@pytest.mark.parametrize("value", ["0", "-1", "100001", "secret-not-a-number"])
def test_cap_settings_fail_safely(value):
    import os
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-c", "from app.core.config import settings"],
        env={**os.environ, "FREE_WORKSPACE_MEMBERS": value},
        capture_output=True,
        text=True,
    )
    assert (
        result.returncode != 0
        and "Invalid Free workspace limits" in result.stderr
    )
    assert "secret-not-a-number" not in result.stderr


def test_usage_trace_privacy(db_session, caplog):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.workspaces import router
    from app.db.database import get_db
    from app.observability.privacy import PrivacySpanProcessor

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: Principal(
        workspace_id=W,
        role="viewer",
        scopes=frozenset({"read"}),
        auth_method="user",
        user_id="00000000-0000-0000-0000-000000000099",
    )
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    try:
        with TestClient(app) as client:
            response = client.get(
                f"/workspaces/{W}/usage",
                headers={"Authorization": "Bearer synthetic-private-token"},
            )
        assert response.status_code == 200
        spans = exporter.get_finished_spans()
        assert any(
            (s.attributes or {}).get("http.route")
            == "/workspaces/{workspace_id}/usage"
            for s in spans
        )
        output = (
            str([(s.name, dict(s.attributes or {})) for s in spans])
            + caplog.text
            + response.text
        )
        assert W not in output and "synthetic-private-token" not in output
    finally:
        provider.shutdown()


def test_existing_eight_members_keep_access_and_can_return_to_cap(
    db_session, monkeypatch
):
    from uuid import UUID
    from uuid import uuid4

    from app.api.principal import Principal
    from app.api.workspaces import change_member
    from app.models.identity import User
    from app.models.identity import Workspace
    from app.models.identity import WorkspaceMember

    ids = [str(uuid4()) for _ in range(8)]
    for i, uid in enumerate(ids):
        db_session.add(
            User(id=uid, email=f"{i}@example.test", email_verified=True)
        )
        db_session.add(
            WorkspaceMember(
                workspace_id=W,
                user_id=uid,
                role="owner" if i == 0 else "member",
            )
        )
    db_session.commit()
    monkeypatch.setattr(settings, "FREE_WORKSPACE_MEMBERS", 5)
    workspace = db_session.get(Workspace, W)
    with pytest.raises(HTTPException):
        e.enforce_members(db_session, workspace)
    assert e.member_count(db_session, W) == 8
    principal = Principal(
        user_id=ids[0],
        workspace_id=W,
        role="owner",
        scopes=frozenset({"admin"}),
        auth_method="user",
        email_verified=True,
    )
    for uid in ids[-4:]:
        change_member(db_session, principal, UUID(W), UUID(uid), None)
    e.enforce_members(db_session, workspace)
    db_session.add(
        WorkspaceMember(workspace_id=W, user_id=ids[-1], role="member")
    )
    db_session.commit()
    assert e.member_count(db_session, W) == 5
    with pytest.raises(HTTPException):
        e.enforce_members(db_session, workspace)


def test_cli_database_failure_does_not_print_credentials(
    db_session, monkeypatch, capsys
):
    from contextlib import nullcontext

    import app.cli as cli

    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(db_session))

    def fail(*args):
        raise RuntimeError("postgresql://private-secret@example.invalid/db")

    monkeypatch.setattr(e, "set_workspace_plan", fail)
    monkeypatch.setattr(
        "sys.argv",
        ["app.cli", "plan", "set", "--workspace", W, "--plan", "free"],
    )
    with pytest.raises(SystemExit):
        cli.main()
    output = capsys.readouterr()
    assert "Plan change failed" in output.err
    assert "private-secret" not in output.err + output.out


def test_key_cap_settings_fail_safely():
    import os
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-c", "from app.core.config import settings"],
        env={**os.environ, "FREE_WORKSPACE_API_KEYS": "secret-not-a-number"},
        capture_output=True,
        text=True,
    )
    assert (
        result.returncode != 0
        and "Invalid Free workspace limits" in result.stderr
    )
    assert "secret-not-a-number" not in result.stderr
