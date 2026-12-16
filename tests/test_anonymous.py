from datetime import datetime
from datetime import timedelta
from datetime import timezone
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app.api import routes
from app.api import trust
from app.api import workspaces
from app.api.auth import get_principal
from app.api.principal import Principal
from app.core.config import settings
from app.db.database import get_db
from app.middleware.hardening import BodyLimitMiddleware
from app.middleware.hardening import install_error_handlers
from app.models.identity import ANONYMOUS_WORKSPACE_ID as SYSTEM
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.models.url import URL
from app.observability.metrics import links_created_total
from app.services import anonymous as anon
from app.services import feature_flags as flags
from app.services.feature_flags import REGISTRY
from app.services.feature_flags import Snapshot
from app.services.reliability import ReliabilityControls


def test_default_off():
    assert not REGISTRY["anonymous_shorten"].default
    assert not settings.ANONYMOUS_SHORTEN_ENABLED
    assert not Snapshot().effective("anonymous_shorten")


@pytest.mark.parametrize(
    "name",
    ["ANON_ATTEMPTS_PER_MINUTE", "ANON_CREATES_PER_MINUTE", "ANON_DAILY_CAP"],
)
def test_bad_limits(name):
    import os
    import subprocess
    import sys

    for value in ("0", "private-value", "999999999"):
        result = subprocess.run(
            [sys.executable, "-c", "import app.core.config"],
            env={**os.environ, name: value},
            capture_output=True,
            text=True,
        )
        assert (
            result.returncode
            and "Invalid anonymous shortening limits" in result.stderr
            and "private-value" not in result.stderr
        )


PATH = "/shorten/anonymous"
BODY = {
    "long_url": "https://example.org/private-sentinel",
    "turnstile_token": "secret-sentinel",
}


@pytest.fixture
def web(db_session, monkeypatch, auth_key):
    db_session.add(
        Workspace(id=SYSTEM, name="System", slug="_anonymous_system")
    )
    db_session.commit()
    monkeypatch.setattr(flags, "snapshot", Snapshot())
    for k, v in dict(
        ANONYMOUS_SHORTEN_ENABLED=True,
        LINK_CREATION_ENABLED=True,
        READ_ONLY_MODE=False,
        TURNSTILE_SECRET_KEY="fixture",
        TURNSTILE_HOSTNAMES=["example.org"],
    ).items():
        monkeypatch.setattr(settings, k, v)
    app = FastAPI()
    for router in (trust.router, workspaces.router, routes.router):
        app.include_router(router)
    install_error_handlers(app)
    app.add_middleware(BodyLimitMiddleware, limit=16384)
    app.add_middleware(ReliabilityControls)
    app.dependency_overrides[get_db] = lambda: db_session
    user = Principal(
        user_id=auth_key[0].created_by_user_id,
        workspace_id=DEFAULT_WORKSPACE_ID,
        role="owner",
        auth_method="user",
        scopes=frozenset(),
        email_verified=True,
    )
    app.dependency_overrides[get_principal] = lambda: user
    monkeypatch.setattr("app.api.auth.limit_write", Mock())
    monkeypatch.setattr("app.services.url_service.publish_click_event", Mock())
    monkeypatch.setattr(anon, "verify_captcha", Mock())
    monkeypatch.setattr(
        anon.cache.redis_client, "eval", Mock(return_value=0), raising=False
    )
    return TestClient(app)


@pytest.mark.parametrize(
    "switch",
    [
        "READ_ONLY_MODE",
        "LINK_CREATION_ENABLED",
        "ANONYMOUS_SHORTEN_ENABLED",
        "database",
    ],
)
def test_gate(web, switch, monkeypatch):
    assert web.get("/status").json()["anonymous_shorten_enabled"]
    if switch == "database":
        flags.snapshot.publish("anonymous_shorten", False)
    else:
        monkeypatch.setattr(settings, switch, switch == "READ_ONLY_MODE")
    assert not web.get("/status").json()["anonymous_shorten_enabled"]
    response = web.post(PATH, json={})
    assert response.status_code == 404 and response.json() == {
        "detail": "Not Found"
    }
    anon.verify_captcha.assert_not_called()
    anon.cache.redis_client.eval.assert_not_called()


def metric(label):
    return anon.counter.labels(label)._value.get()


def test_invalid(web, caplog):
    invalid = [
        {},
        {"long_url": 1},
        {"long_url": "mailto:x"},
        {"long_url": "https://example.org/" + "a" * 2048},
        {"turnstile_token": ""},
        {"turnstile_token": "x" * 2049},
        {"turnstile_token": False},
    ]
    invalid += [
        {k: "private-sentinel"}
        for k in (
            "password",
            "alias",
            "custom_alias",
            "expires_at",
            "tags",
            "utm",
            "secret-sentinel",
        )
    ]
    before = metric("invalid")
    responses = [
        web.post(PATH, json={**BODY, **item} if item else {})
        for item in invalid
    ]
    responses.extend(
        web.post(
            PATH, content=raw, headers={"content-type": "application/json"}
        )
        for raw in ("{", "x" * 17000)
    )
    for r in responses:
        assert r.status_code == 422 and r.json() == {
            "detail": {
                "code": "anonymous_request_invalid",
                "message": "Check the URL and security check.",
            }
        }
    assert metric("invalid") == before + len(responses)
    assert "sentinel" not in caplog.text
    anon.verify_captcha.assert_not_called()
    anon.cache.redis_client.eval.assert_not_called()


@pytest.mark.parametrize("status", [400, 503])
def test_captcha(web, status, db_session):
    anon.verify_captcha.side_effect = HTTPException(status, "secret-sentinel")
    r = web.post(PATH, json=BODY)
    assert r.status_code == status and "sentinel" not in r.text
    anon.verify_captcha.assert_called_once_with(
        BODY["turnstile_token"], "anonymous_shorten"
    )
    assert (
        anon.cache.redis_client.eval.call_count == 1
        and not db_session.query(URL).count()
    )


@pytest.mark.parametrize(
    "values,label,status",
    [
        ([1], "attempt_limited", 429),
        ([0, 1], "rate_limited", 429),
        ([0, 2], "cap_reached", 429),
        ([ConnectionError()], "store_unavailable", 503),
        ([0, TimeoutError()], "store_unavailable", 503),
    ],
)
def test_limit(web, values, label, status, db_session):
    anon.cache.redis_client.eval.side_effect = values
    before = metric(label), links_created_total._value.get()
    r = web.post(PATH, json=BODY)
    assert r.status_code == status and int(r.headers["Retry-After"]) > 0
    assert (
        metric(label) == before[0] + 1
        and links_created_total._value.get() == before[1]
    )
    assert (
        anon.verify_captcha.call_count == len(values) - 1
        and not db_session.query(URL).count()
    )


def test_lifecycle(web, db_session, caplog):
    from prometheus_client import generate_latest

    from app.services.data_rights import export_user
    from app.services.data_rights import purge_due

    before = metric("created"), links_created_total._value.get()
    start = datetime.now(timezone.utc)
    r = web.post(
        PATH,
        json=BODY,
        headers={
            "Authorization": "Bearer ignored",
            "X-API-Key": "ignored",
            "X-Relaymark-Client": "mcp",
            "Cookie": "session=ignored",
        },
    )
    assert r.status_code == 200 and set(r.json()) == {
        "short_code",
        "short_url",
        "expires_at",
    }
    assert (metric("created"), links_created_total._value.get()) == (
        before[0] + 1,
        before[1] + 1,
    )
    row = db_session.query(URL).one()
    assert (
        row.workspace_id == SYSTEM
        and row.created_via == "anonymous"
        and row.created_by_user_id is None
        and row.agent_label is None
    )
    assert (
        start + timedelta(days=7)
        <= datetime.fromisoformat(r.json()["expires_at"])
        <= datetime.now(timezone.utc) + timedelta(days=7)
    )
    code = row.short_code
    assert web.get("/" + code, follow_redirects=False).status_code == 307
    assert not web.get("/urls").json()
    for path in (
        "/urls/" + code,
        "/analytics/" + code,
        "/urls/" + code + "/status",
        f"/workspaces/{SYSTEM}/usage",
        f"/workspaces/{SYSTEM}/bio",
    ):
        assert web.get(path).status_code == 404
    assert web.patch("/urls/" + code, json={"title": "test"}).status_code == 404
    assert web.delete("/urls/" + code).status_code == 404
    assert SYSTEM not in web.get("/workspaces").text
    principal = web.app.dependency_overrides[get_principal]()
    assert not export_user(db_session, principal.user_id)["links"]
    assert (
        sum(
            web.get(f"/workspaces/{DEFAULT_WORKSPACE_ID}/usage")
            .json()["attribution"]
            .values()
        )
        == 0
    )
    assert (
        "sentinel"
        not in caplog.text
        + generate_latest().decode()
        + r.text
        + str([a.details for a in db_session.query(AuditLog)])
    )
    row.expires_at = datetime.utcnow() - timedelta(seconds=1)
    db_session.commit()
    assert web.get("/" + code, follow_redirects=False).status_code == 410
    purge_due(db_session)
    assert not db_session.query(URL).count()


def test_screen(web, db_session, monkeypatch):
    from dataclasses import replace

    from app.models.trust import DeniedDomain

    db_session.add(DeniedDomain(domain="deny.example.org"))
    db_session.commit()
    monkeypatch.setattr(settings, "PRODUCT_HOSTS", ["self.example.org"])
    for host in ("deny", "self"):
        assert (
            web.post(
                PATH, json={**BODY, "long_url": f"https://{host}.example.org"}
            ).status_code
            == 422
        )
    features = anon.analyze(BODY["long_url"])
    monkeypatch.setattr(
        anon,
        "analyze",
        lambda _: replace(features, score=settings.ABUSE_GRAY_HIGH),
    )
    assert web.post(PATH, json=BODY).json() == {
        "detail": "destination_not_allowed"
    }
    assert not db_session.query(URL).count()
    monkeypatch.setattr(
        anon,
        "analyze",
        lambda _: replace(features, score=settings.ABUSE_GRAY_LOW),
    )
    code = web.post(PATH, json=BODY).json()["short_code"]
    assert (
        web.get("/" + code, follow_redirects=False)
        .headers["location"]
        .endswith("/warn/" + code)
    )


def test_moderation(web, db_session, monkeypatch):
    from dataclasses import replace

    from app.models.url_verdict import URLVerdict

    monkeypatch.setattr(trust, "public_limit", Mock())
    monkeypatch.setattr(trust, "verify_captcha", Mock())
    code = web.post(PATH, json=BODY).json()["short_code"]
    assert (
        web.post(
            "/reports",
            json={
                "short_code": code,
                "category": "spam",
                "captcha_token": "fixture",
            },
        ).status_code
        == 202
    )
    for i, via in enumerate(["human", "api", "agent", None]):
        alias = f"regular{i}"
        db_session.add(
            URL(
                short_code=alias,
                long_url="https://example.org",
                created_via=via,
            )
        )
        db_session.flush()
        db_session.add(
            URLVerdict(
                short_code=alias,
                verdict="suspicious",
                reasons=[],
                score=0.5,
                source="heuristic",
            )
        )
    db_session.commit()
    user = web.app.dependency_overrides[get_principal]()
    for role in ("owner", "admin"):
        web.app.dependency_overrides[get_principal] = lambda: replace(
            user, role=role
        )
        assert web.get("/admin/flagged").status_code == 403
        assert web.get("/admin/reports/" + code).status_code == 403
    web.app.dependency_overrides[get_principal] = lambda: replace(
        user, platform_admin=True
    )
    rows = web.get("/admin/flagged").json()
    assert len(rows) == 5
    for r in rows:
        if r["short_code"] == code:
            assert r["created_via"] == "anonymous"
        else:
            assert "created_via" not in r
        assert "agent_label" not in r
    assert web.get("/admin/reports/" + code).json()[0]["category"] == "spam"
    assert web.get("/admin/activity/" + code).status_code == 404
    assert (
        web.post(
            f"/admin/flagged/{code}/review", json={"decision": "block"}
        ).status_code
        == 204
    )
    assert web.post(f"/admin/links/{code}/disable").status_code == 204


def test_operator_guards_and_usage(web, db_session, monkeypatch):
    from contextlib import nullcontext
    import sys

    from app import cli
    from app.services import usage
    from app.services.api_keys import create_key
    from app.services.entitlements import resolve_plan
    from app.services.entitlements import set_workspace_plan

    monkeypatch.setattr(usage, "read_cache", lambda _: None)
    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "app.cli",
            "keys",
            "create",
            "--name",
            "fixture",
            "--workspace",
            SYSTEM,
        ],
    )
    n = db_session.query(AuditLog).count()
    for call in (
        cli.main,
        lambda: create_key(
            db_session, "fixture", ["read"], workspace_id=SYSTEM
        ),
        lambda: set_workspace_plan(db_session, SYSTEM, "free"),
        lambda: set_workspace_plan(db_session, SYSTEM.replace("-", ""), "free"),
        lambda: create_key(
            db_session,
            "fixture",
            ["read"],
            workspace_id=SYSTEM.replace("-", ""),
        ),
    ):
        with pytest.raises(
            ValueError, match="This workspace cannot be modified"
        ):
            call()
    assert db_session.query(AuditLog).count() == n
    assert resolve_plan(db_session.get(Workspace, SYSTEM).plan).id == "free"
    db_session.add(URL(short_code="regular", long_url="https://example.org"))
    for i in range(5):
        db_session.add(
            URL(
                short_code=f"anon{i}",
                workspace_id=SYSTEM,
                long_url="https://example.org",
                created_via="anonymous",
                deleted_at=datetime.utcnow() if i == 1 else None,
                expires_at=(
                    datetime.utcnow() - timedelta(days=1) if i == 2 else None
                ),
            )
        )
    db_session.commit()
    values = {
        x["name"]: x["used"] for x in usage.usage_snapshot(db_session)["limits"]
    }
    assert values["active_links"] == values["largest_workspace_links"] == 1


def test_existing_invalid_responses(web):
    import json

    for path, fields in (
        ("/shorten", ["long_url"]),
        ("/reports", ["short_code", "category", "captcha_token"]),
    ):
        response = web.post(path, json={})
        expected = {
            "detail": [
                {
                    "loc": ["body", field],
                    "msg": "Field required",
                    "type": "missing",
                }
                for field in fields
            ]
        }
        assert response.status_code == 422
        assert (
            response.content
            == json.dumps(expected, separators=(",", ":")).encode()
        )


def test_missing_server_captcha_hides_card_and_fails_closed(
    web, monkeypatch, db_session
):
    from app.services import turnstile

    monkeypatch.setattr(settings, "TURNSTILE_SECRET_KEY", "")
    monkeypatch.setattr(anon, "verify_captcha", turnstile.verify_captcha)
    assert web.get("/status").json()["anonymous_shorten_enabled"] is False
    response = web.post(PATH, json=BODY)
    assert response.status_code == 503
    assert anon.cache.redis_client.eval.call_count == 1
    assert not db_session.query(URL).count()


@pytest.mark.parametrize(
    "change",
    [{"hostname": "wrong.example"}, {"action": "wrong"}, {"success": False}],
)
def test_real_verifier_with_fake_provider(web, monkeypatch, change):
    import json
    from unittest.mock import MagicMock

    from app.services import turnstile

    monkeypatch.setattr(anon, "verify_captcha", turnstile.verify_captcha)
    post = MagicMock()
    response = post.return_value.__enter__.return_value
    response.status_code = 200
    response.iter_content.return_value = [
        json.dumps(
            {
                "success": True,
                "hostname": "example.org",
                "action": "anonymous_shorten",
                **change,
            }
        ).encode()
    ]
    monkeypatch.setattr(turnstile.requests, "post", post)
    assert web.post(PATH, json=BODY).status_code == 400
    assert anon.cache.redis_client.eval.call_count == 1
