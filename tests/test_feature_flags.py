from threading import Event
from threading import Thread
from uuid import uuid4

from pydantic import ValidationError
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models.trust import FeatureFlag
from app.models.trust import FeatureFlagEvent
from app.services import feature_flags as flags


def test_registry_ceiling_missing_ttl_failure_and_privacy(monkeypatch, caplog):
    now = [0.0]
    calls = []
    data = {"llm": False}

    def loader():
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("private-reason actor@example.test")
        return data

    snap = flags.Snapshot(loader, lambda: now[0])
    monkeypatch.setattr(settings, "LLM_ENABLED", True)
    assert snap.effective("llm")
    assert snap.refresh() and not snap.effective("llm")
    assert not snap.refresh() and len(calls) == 1
    now[0] = 61
    assert not snap.refresh() and not snap.effective("llm")
    assert "private-reason" not in caplog.text and "actor@" not in caplog.text
    snap.publish("llm", True)
    monkeypatch.setattr(settings, "LLM_ENABLED", False)
    assert not snap.effective("llm")
    assert len(flags.REGISTRY) == 7
    with pytest.raises(KeyError):
        snap.effective("fake-control")


def test_refresh_singleflight_never_blocks_reads_and_late_refresh(monkeypatch):
    entered, release = Event(), Event()

    def loader():
        entered.set()
        assert release.wait(2)
        return {"llm": True}

    snap = flags.Snapshot(loader)
    thread = Thread(target=snap.refresh)
    thread.start()
    assert entered.wait(1)
    assert not snap.refresh(force=True)
    snap.publish("llm", False)
    assert not snap.effective("llm")
    release.set()
    thread.join(2)
    assert not thread.is_alive() and not snap.effective("llm")


def test_start_stop_failure_and_repeated_lifecycle():
    entered = Event()

    def loader():
        entered.set()
        raise RuntimeError("database down")

    snap = flags.Snapshot(loader)
    for _ in range(2):
        snap.next_refresh = float("-inf")
        entered.clear()
        snap.start()
        snap.start()
        assert entered.wait(1)
        snap.stop()
        snap.stop()
        assert not snap._thread.is_alive()


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"enabled": True},
        {"enabled": 1, "reason": "why"},
        {"enabled": False, "reason": ""},
        {"enabled": False, "reason": " "},
        {"enabled": False, "reason": "a" * 201},
        {"enabled": False, "reason": "why", "extra": True},
    ],
)
def test_strict_change(body):
    with pytest.raises(ValidationError):
        flags.FlagChange.model_validate(body)


def test_atomic_change_noop_and_second_snapshot(db_session, monkeypatch):
    one = flags.Snapshot(lambda: {})
    monkeypatch.setattr(flags, "snapshot", one)
    actor = str(uuid4())
    change = flags.FlagChange(enabled=False, reason="Incident response")
    assert flags.set_flag(db_session, "llm", change, actor)
    assert not one.effective("llm")
    assert not flags.set_flag(db_session, "llm", change, actor)
    events = db_session.scalars(select(FeatureFlagEvent)).all()
    assert len(events) == 1 and events[0].actor_user_id == actor
    assert events[0].old_value and not events[0].new_value
    now = [0.0]
    second = flags.Snapshot(
        lambda: dict(
            db_session.execute(
                select(FeatureFlag.name, FeatureFlag.enabled)
            ).all()
        ),
        lambda: now[0],
    )
    second.refresh()
    assert not second.effective("llm")
    flags.set_flag(
        db_session,
        "llm",
        flags.FlagChange(enabled=True, reason="Recovered"),
        actor,
    )
    assert not second.refresh()
    now[0] = 61
    second.refresh()
    monkeypatch.setattr(settings, "LLM_ENABLED", True)
    assert second.effective("llm")
    original = db_session.commit
    monkeypatch.setattr(
        db_session,
        "commit",
        lambda: (_ for _ in ()).throw(RuntimeError("failed commit")),
    )
    with pytest.raises(RuntimeError):
        flags.set_flag(db_session, "llm", change, actor)
    monkeypatch.setattr(db_session, "commit", original)
    assert db_session.get(FeatureFlag, "llm").enabled
    assert len(db_session.scalars(select(FeatureFlagEvent)).all()) == 2


@pytest.fixture
def flag_client(db_session, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.routes import router
    from app.db.database import get_db
    from app.middleware.hardening import install_error_handlers
    from app.models.identity import DEFAULT_WORKSPACE_ID

    app = FastAPI()
    app.include_router(router)
    install_error_handlers(app)
    user = str(uuid4())
    identity = [
        Principal(
            DEFAULT_WORKSPACE_ID,
            "owner",
            frozenset(),
            "user",
            user_id=user,
            email_verified=True,
            platform_admin=True,
        )
    ]
    app.dependency_overrides[get_principal] = lambda: identity[0]
    app.dependency_overrides[get_db] = lambda: db_session
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    monkeypatch.setattr(flags, "snapshot", flags.Snapshot(lambda: {}))
    return TestClient(app), identity


@pytest.mark.parametrize("kind", ["owner", "admin", "key", "unverified"])
def test_api_authority(flag_client, kind):
    from dataclasses import replace

    client, identity = flag_client
    if kind == "key":
        identity[0] = replace(
            identity[0],
            auth_method="api_key",
            user_id=None,
            api_key_id=1,
            scopes=frozenset({"admin"}),
        )
    elif kind == "unverified":
        identity[0] = replace(identity[0], email_verified=False)
    else:
        identity[0] = replace(identity[0], platform_admin=False, role=kind)
    assert client.get("/admin/flags").status_code == 403
    assert (
        client.patch(
            "/admin/flags/llm", json={"enabled": False, "reason": "incident"}
        ).status_code
        == 403
    )


def test_api_contract_and_public_privacy(flag_client, db_session):
    client, identity = flag_client
    response = client.get("/admin/flags")
    assert (
        response.status_code == 200
        and response.headers["cache-control"] == "no-store"
    )
    assert len(response.json()["flags"]) == 7
    response = client.patch(
        "/admin/flags/llm",
        json={"enabled": False, "reason": "private incident text"},
    )
    assert response.status_code == 200 and response.json()["changed"]
    assert response.headers["cache-control"] == "no-store"
    public = client.get("/status")
    assert public.json()["llm_enabled"] is False
    assert (
        "private incident text" not in public.text
        and identity[0].user_id not in public.text
    )
    assert (
        client.patch(
            "/admin/flags/not-real", json={"enabled": True, "reason": "ok"}
        ).status_code
        == 404
    )
    assert (
        client.patch(
            "/admin/flags/llm", json={"enabled": False, "reason": "same"}
        ).json()["changed"]
        is False
    )
    assert len(db_session.scalars(select(FeatureFlagEvent)).all()) == 1
    for body in (
        {"enabled": "false", "reason": "x"},
        {"enabled": False, "reason": ""},
        {"enabled": False, "reason": "x" * 201},
        {"enabled": True, "reason": "x", "extra": 1},
    ):
        assert client.patch("/admin/flags/llm", json=body).status_code == 422
    for route in client.app.routes:
        assert not (
            getattr(route, "path", "").startswith("/admin/flag-events")
            and set(getattr(route, "methods", [])) & {"PATCH", "PUT", "DELETE"}
        )


def test_retention_keeps_latest_and_is_idempotent(db_session):
    from datetime import datetime
    from datetime import timedelta

    from app.services.data_rights import purge_due

    actor = str(uuid4())
    now = datetime.now()
    for name, days in [
        ("llm", 100),
        ("llm", 99),
        ("signups", 100),
        ("link_creation", 2),
        ("link_creation", 1),
    ]:
        db_session.add(
            FeatureFlagEvent(
                flag=name,
                old_value=True,
                new_value=False,
                reason="private",
                actor_user_id=actor,
                created_at=now - timedelta(days=days),
            )
        )
    db_session.commit()
    assert purge_due(db_session) == 0
    ids = list(db_session.scalars(select(FeatureFlagEvent.id)))
    assert len(ids) == 4
    assert purge_due(db_session) == 0
    assert list(db_session.scalars(select(FeatureFlagEvent.id))) == ids


@pytest.mark.parametrize(
    "module_name", ["app.workers.analytics_worker", "app.workers.abuse_worker"]
)
def test_worker_lifecycle(module_name, monkeypatch):
    import importlib
    from types import SimpleNamespace

    module = importlib.import_module(module_name)
    entered = Event()

    def loader():
        entered.set()
        raise RuntimeError("database down")

    snap = flags.Snapshot(loader)
    monkeypatch.setattr(flags, "snapshot", snap)
    monkeypatch.setattr(module, "SessionLocal", lambda: None)
    monkeypatch.setattr(
        module, "configure_logging_with_tracing", lambda *a: None
    )
    monkeypatch.setattr(module, "init_tracing", lambda **kw: None)
    monkeypatch.setattr(module, "shutdown_tracing", lambda: None)
    monkeypatch.setattr(module, "start_http_server", lambda *a: None)
    monkeypatch.setattr(module, "create_event_bus", lambda: None)
    monkeypatch.setattr(module.signal, "signal", lambda *a: None)
    worker = SimpleNamespace(stop=Event(), run=lambda: entered.wait(1))
    monkeypatch.setattr(
        module,
        "AnalyticsWorker" if "analytics" in module_name else "AbuseWorker",
        lambda *a: worker,
    )
    module.main()
    assert entered.is_set() and not snap._thread.is_alive()


def test_api_lifecycle_stops_refresher(monkeypatch):
    from fastapi.testclient import TestClient

    import app.main as main

    entered = Event()
    snap = flags.Snapshot(lambda: (entered.set() or {}))
    monkeypatch.setattr(main, "flag_snapshot", snap)
    monkeypatch.setattr(settings, "APP_ROLE", "api")

    async def noop():
        pass

    monkeypatch.setattr(main, "_on_startup", noop)
    monkeypatch.setattr(main, "_on_shutdown", noop)
    for _ in range(2):
        with TestClient(main.app):
            assert entered.wait(1)
        assert not snap._thread.is_alive()


def test_shutdown_waits_for_bounded_inflight_work():
    from threading import Timer

    entered, release = Event(), Event()

    def loader():
        entered.set()
        assert release.wait(1)
        return {}

    snap = flags.Snapshot(loader)
    snap.start()
    assert entered.wait(1)
    timer = Timer(0.05, release.set)
    timer.start()
    snap.stop()
    timer.join()
    assert not snap._thread.is_alive()


@pytest.mark.parametrize(
    "name,value",
    [
        ("FLAGS_CACHE_TTL_SECONDS", "0"),
        ("FLAGS_CACHE_TTL_SECONDS", "61"),
        ("FLAGS_STATEMENT_TIMEOUT_MS", "49"),
        ("FLAGS_STATEMENT_TIMEOUT_MS", "2001"),
        ("FLAGS_CACHE_TTL_SECONDS", "private-value"),
    ],
)
def test_invalid_refresh_config_is_redacted(name, value):
    import os
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-c", "import app.core.config"],
        env={**os.environ, name: value},
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Invalid feature-flag refresh limits" in result.stderr
    assert "private-value" not in result.stderr


def test_all_runtime_flags_read_environment_ceiling(monkeypatch):
    for name, definition in flags.REGISTRY.items():
        snap = flags.Snapshot(lambda: {})
        monkeypatch.setattr(settings, definition.env, False)
        snap.publish(name, True)
        assert not snap.effective(name)
        monkeypatch.setattr(settings, definition.env, True)
        assert snap.effective(name)
        snap.publish(name, False)
        assert not snap.effective(name)


def test_runtime_creation_switch_precedes_validation_but_not_other_routes(
    flag_client, db_session
):
    from app.models.url import URL
    from app.services.reliability import ReliabilityControls

    client, _ = flag_client
    client.app.add_middleware(ReliabilityControls)
    flags.snapshot.publish("link_creation", False)
    for path in ["/shorten", "/urls/bulk", "/urls/bulk/validate"]:
        response = client.post(path, json={})
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "link_creation_disabled"
        assert response.headers["retry-after"] == "300"
    assert db_session.query(URL).count() == 0
    for method, path in [
        ("delete", "/urls/missing"),
        ("patch", "/urls/missing"),
        ("post", "/unlock/missing"),
        ("get", "/missing"),
    ]:
        assert getattr(client, method)(path).status_code != 503
    assert (
        client.patch(
            "/admin/flags/llm", json={"enabled": False, "reason": "incident"}
        ).status_code
        == 200
    )


def test_runtime_signup_preserves_existing_user(db_session, monkeypatch):
    from fastapi import HTTPException

    from app.services.user_auth import user_principal

    monkeypatch.setattr(flags, "snapshot", flags.Snapshot(lambda: {}))
    monkeypatch.setattr(settings, "AUTH_MODE", "apikey_only")
    monkeypatch.setattr(settings, "SIGNUPS_ENABLED", True)
    monkeypatch.setattr(settings, "READ_ONLY_MODE", False)
    claims = {"sub": str(uuid4()), "email": "fixture@example.test"}
    user_principal(db_session, claims)
    flags.snapshot.publish("signups", False)
    assert user_principal(db_session, claims).user_id == claims["sub"]
    with pytest.raises(HTTPException) as exc:
        user_principal(db_session, {**claims, "sub": str(uuid4())})
    assert (
        exc.value.status_code == 503
        and exc.value.headers["Retry-After"] == "300"
    )


def test_runtime_feature_enforcement(monkeypatch):
    from unittest.mock import Mock

    from fastapi import HTTPException

    from app.abuse.classifier import Classifier
    from app.llm.base import NotConfigured
    from app.llm.providers import FakeProvider
    from app.services.entitlements import enforce_bulk_enabled
    from app.services.entitlements import enforce_password_set

    monkeypatch.setattr(flags, "snapshot", flags.Snapshot(lambda: {}))
    for name, function, code in [
        ("bulk_import", enforce_bulk_enabled, "bulk_import_disabled"),
        ("password_links_set", enforce_password_set, "password_links_disabled"),
    ]:
        flags.snapshot.publish(name, False)
        with pytest.raises(HTTPException) as exc:
            function()
        assert exc.value.status_code == 503 and exc.value.detail["code"] == code
        assert exc.value.headers["Retry-After"] == "300"
    flags.snapshot.publish("llm", False)
    factory = Mock(side_effect=AssertionError("model must not run"))
    assert (
        Classifier(factory=factory, variant="llm")
        .classify("https://example.com/login")
        .source
        == "heuristic"
    )
    factory.assert_not_called()
    with pytest.raises(NotConfigured):
        FakeProvider().classify_json("", "", object)


def test_registry_rejects_invalid_definitions():
    one = flags.DEFINITIONS[0]
    for definitions in [
        (one, one),
        (flags.Definition("unknown", "NO_SUCH_SETTING", "description"),),
        (flags.Definition("", "LLM_ENABLED", "description"),),
    ]:
        with pytest.raises(ValueError, match="Invalid feature-flag registry"):
            flags.registry(definitions)


def test_missing_initialized_flag_rolls_back(db_session, monkeypatch):
    monkeypatch.setattr(db_session, "scalar", lambda statement: None)
    change = flags.FlagChange(enabled=False, reason="Incident response")
    with pytest.raises(RuntimeError, match="missing after initialization"):
        flags.set_flag(db_session, "llm", change, str(uuid4()))
    assert not db_session.in_transaction()
