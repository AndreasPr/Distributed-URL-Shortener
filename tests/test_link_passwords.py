"""Destination disclosure, resource bounds and role isolation for\
 password links."""

from datetime import timedelta
import math
import os
import subprocess
import sys
import threading
from unittest.mock import Mock
from uuid import uuid4

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.api.auth import get_principal
from app.api.principal import Principal
from app.api.routes import router
from app.api.trust import router as trust_router
from app.core.config import settings
from app.db.database import get_db
from app.middleware.hardening import install_error_handlers
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceMember
from app.models.trust import AuditLog
from app.models.trust import DeniedDomain
from app.models.url import URL
from app.models.url_verdict import URLVerdict
from app.schemas.url_schema import BulkRow
from app.schemas.url_schema import URLCreate
from app.schemas.url_schema import URLPatch
from app.services import link_passwords as pw
from app.services.api_keys import utcnow
from app.services.data_rights import export_user
from app.services.reliability import ReliabilityControls

PASSWORD = "synthetic-sentinel-冬-password"


class CounterRedis:
    """Small clock-driven model; integration tests run the actual scripts."""

    def __init__(self):
        self.state = {}
        self.global_counts = {}
        self.down = False

    def eval(self, script, count, *args):
        if self.down:
            raise ConnectionError("unavailable")
        key = args[0]
        failures, until = self.state.get(key, (0, 0))
        if script == pw.ADMIT_LUA:
            _, global_key, now, cap = args
            if until > now:
                return [0, math.ceil(until - now)]
            self.global_counts[global_key] = (
                self.global_counts.get(global_key, 0) + 1
            )
            return (
                [1, 0]
                if self.global_counts[global_key] <= cap
                else [0, 60 - int(now) % 60]
            )
        assert script == pw.FAIL_LUA
        _, now, threshold, initial, maximum = args
        failures += 1
        delay = (
            min(maximum, initial * 2 ** min(20, failures // threshold - 1))
            if failures % threshold == 0
            else 0
        )
        self.state[key] = (failures, now + delay if delay else until)
        return delay

    def delete(self, key):
        if self.down:
            raise ConnectionError("unavailable")
        return int(self.state.pop(key, None) is not None)


@pytest.fixture
def counters(monkeypatch):
    fake = CounterRedis()
    monkeypatch.setattr(pw.cache, "redis_client", fake)
    monkeypatch.setattr(pw.cache, "read_cache", lambda fn: fn())
    clock = [1000.0]
    attempts = pw.Attempts(clock=lambda: clock[0])
    monkeypatch.setattr(pw, "attempts", attempts)
    return fake, clock, attempts


@pytest.fixture
def protected_client(db_session, monkeypatch, counters):
    user = User(
        id=str(uuid4()),
        email="owner@example.test",
        email_verified=True,
        created_at=utcnow() - timedelta(days=2),
    )
    db_session.add(user)
    db_session.add(
        WorkspaceMember(workspace_id=W, user_id=user.id, role="owner")
    )
    db_session.commit()
    identity = [
        Principal(
            W,
            "owner",
            frozenset(),
            "user",
            user_id=user.id,
            email_verified=True,
        )
    ]
    app = FastAPI()
    app.include_router(trust_router)
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: identity[0]
    app.add_middleware(ReliabilityControls)
    install_error_handlers(app)
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    monkeypatch.setattr(settings, "CLIENT_IP_MODE", "peer_only")
    # Counter fake does not emulate the destination cache. Cache behavior is
    # explicitly supplied by the bypass test and backed by Redis in integration.
    monkeypatch.setattr(
        "app.services.url_service.acquire_lock", lambda code: (None, False)
    )
    monkeypatch.setattr("app.services.url_service.get_cache", lambda code: None)
    monkeypatch.setattr(
        "app.services.url_service.delete_cache", lambda code: None
    )
    click = Mock()
    monkeypatch.setattr("app.services.url_service.publish_click_event", click)
    return TestClient(app), user, identity, click


def create(client, **extra):
    result = client.post(
        "/shorten",
        json={
            "long_url": "https://example.com/safe",
            "password": PASSWORD,
            **extra,
        },
    )
    assert result.status_code == 200, result.text
    return result.json()["short_code"]


def test_hash_roundtrip_salts_format_compare_and_bounds(monkeypatch):
    a, b = pw.hash_password(PASSWORD), pw.hash_password(PASSWORD)
    assert a != b and a.startswith("scrypt$1$15$8$1$") and len(a) < 255
    compare = Mock(wraps=pw.hmac.compare_digest)
    monkeypatch.setattr(pw.hmac, "compare_digest", compare)
    assert pw.verify_password(PASSWORD, a)
    assert not pw.verify_password("wrong-password", a)
    assert not pw.verify_password(PASSWORD, None)
    assert not pw.verify_password(PASSWORD, "malformed")
    assert compare.call_count == 4
    for value in ["12345", "x" * 129, "\ud800" * 6]:
        with pytest.raises(ValueError):
            pw.validate_password(value)
    for value in [" " * 6, "🙂" * 128, "\0" * 6]:
        assert pw.validate_password(value) == value
    assert (
        "password"
        not in URLCreate(
            long_url="https://example.com", password=PASSWORD
        ).model_dump()
    )
    assert PASSWORD not in repr(URLPatch(password=PASSWORD))
    for body in [{"password": PASSWORD}, {"password": None}]:
        with pytest.raises(ValidationError):
            BulkRow(long_url="https://example.com", **body)


def test_semaphore_saturation(monkeypatch):
    semaphore = threading.BoundedSemaphore(1)
    monkeypatch.setattr(pw, "slots", semaphore)
    semaphore.acquire()
    try:
        with pytest.raises(HTTPException) as exc:
            pw.verify_password(PASSWORD, None)
        assert exc.value.status_code == 503
    finally:
        semaphore.release()
    assert not pw.verify_password(PASSWORD, None)


def test_lockout_math_cap_reset_generation_and_global(counters, monkeypatch):
    fake, clock, attempts = counters
    for level, expected in enumerate([30, 60, 120, 240, 480, 900, 900]):
        for i in range(5):
            attempts.admit("code", "generation")
            assert attempts.failed("code", "generation") == (
                expected if i == 4 else 0
            )
        with pytest.raises(HTTPException) as exc:
            attempts.admit("code", "generation")
        assert exc.value.status_code == 429
        assert exc.value.headers["Retry-After"] == str(expected)
        clock[0] += expected
    attempts.clear("code", "generation")
    assert attempts.failed("code", "generation") == 0
    # A changed password is a new generation, even with an old request in
    # flight.
    attempts.admit("code", "replacement")
    monkeypatch.setattr(settings, "PASSWORD_GLOBAL_PER_MINUTE", 1)
    clock[0] = 10000
    attempts.admit("a", None)
    with pytest.raises(HTTPException) as exc:
        attempts.admit("b", None)
    assert exc.value.status_code == 429
    fake.down = True
    for operation in [
        lambda: attempts.admit("a", None),
        lambda: attempts.failed("a", None),
        lambda: attempts.clear("a", None),
    ]:
        with pytest.raises(HTTPException) as exc:
            operation()
        assert exc.value.status_code == 503


def test_cold_warm_new_password_and_warning_bypasses(
    protected_client, db_session, monkeypatch
):
    import json

    client, user, _, click = protected_client
    code = create(client)
    row = db_session.query(URL).filter_by(short_code=code).one()
    for cached in [
        None,
        json.dumps(
            {
                "version": 1,
                "kind": "url",
                "url": row.long_url,
                "expires_at": None,
            }
        ),
    ]:
        monkeypatch.setattr(
            "app.services.url_service.get_cache", lambda c: cached
        )
        response = client.get("/" + code, follow_redirects=False)
        assert response.status_code == 307
        assert (
            response.headers["location"]
            == settings.PUBLIC_WEB_URL + "/unlock/" + code
        )
        assert response.headers["cache-control"] == "no-store"
        assert row.long_url not in response.text
        assert client.get("/warnings/" + code).status_code == 404
        assert client.post("/warnings/" + code + "/continue").status_code == 404
    click.assert_not_called()
    assert (
        client.post(
            "/unlock/" + code, json={"password": "wrong-one"}
        ).status_code
        == 401
    )
    click.assert_not_called()
    response = client.post("/unlock/" + code, json={"password": PASSWORD})
    assert response.status_code == 200 and response.json() == {
        "redirect_url": row.long_url
    }
    assert response.headers["cache-control"] == "no-store"
    click.assert_called_once()
    encoded = row.password_hash
    for path in ["/urls", "/urls/" + code, "/urls/" + code + "/status"]:
        response = client.get(path)
        assert response.status_code == 200
        assert PASSWORD not in response.text and encoded not in response.text
    assert "password_hash" not in str(export_user(db_session, user.id))
    assert client.get("/urls/" + code).json()["password_protected"]
    assert (
        client.patch("/urls/" + code, json={"password": None}).status_code
        == 200
    )
    assert (
        client.get("/" + code, follow_redirects=False).headers["location"]
        == row.long_url
    )
    assert (
        client.patch("/urls/" + code, json={"password": PASSWORD}).status_code
        == 200
    )
    assert (
        client.get("/" + code, follow_redirects=False)
        .headers["location"]
        .endswith("/unlock/" + code)
    )
    assert row.password_hash != encoded


@pytest.mark.parametrize(
    "state,status",
    [
        ("deleted", 404),
        ("archived", 404),
        ("expired", 410),
        ("malicious", 451),
        ("block", 451),
        ("deny", 451),
    ],
)
def test_precedence(protected_client, db_session, state, status):
    client, _, _, click = protected_client
    code = create(client)
    row = db_session.query(URL).filter_by(short_code=code).one()
    if state in {"deleted", "archived", "expired"}:
        setattr(
            row,
            {
                "deleted": "deleted_at",
                "archived": "archived_at",
                "expired": "expires_at",
            }[state],
            utcnow() - timedelta(days=1),
        )
    elif state == "deny":
        db_session.add(DeniedDomain(domain="example.com"))
    else:
        db_session.add(
            URLVerdict(
                short_code=code,
                workspace_id=W,
                verdict="malicious" if state == "malicious" else "clean",
                review_decision="block" if state == "block" else None,
                score=0.9,
                reasons=[],
                source="heuristic",
            )
        )
    db_session.commit()
    assert client.get("/" + code, follow_redirects=False).status_code == status
    assert (
        client.post("/unlock/" + code, json={"password": PASSWORD}).status_code
        == status
    )
    assert client.get("/warnings/" + code).status_code == 404
    click.assert_not_called()


def test_review_required_then_allow_block(protected_client, db_session):
    client, _, _, click = protected_client
    code = create(client)
    verdict = URLVerdict(
        short_code=code,
        workspace_id=W,
        verdict="suspicious",
        score=0.5,
        reasons=[],
        source="heuristic",
    )
    db_session.add(verdict)
    db_session.commit()
    assert (
        client.get("/" + code, follow_redirects=False)
        .headers["location"]
        .endswith("/unlock/" + code)
    )
    response = client.post("/unlock/" + code, json={"password": PASSWORD})
    assert (
        response.status_code == 451
        and response.json()["detail"]["code"] == "review_required"
    )
    click.assert_not_called()
    verdict.review_decision = "allow"
    db_session.commit()
    assert (
        client.post("/unlock/" + code, json={"password": PASSWORD}).status_code
        == 200
    )
    assert click.call_count == 1
    verdict.review_decision = "block"
    db_session.commit()
    assert (
        client.post("/unlock/" + code, json={"password": PASSWORD}).status_code
        == 451
    )
    assert click.call_count == 1


def test_missing_dummy_locked_no_hash_readonly_and_redis_down(
    protected_client, db_session, monkeypatch, counters
):
    client, _, _, click = protected_client
    verify = Mock(wraps=pw.verify_password)
    monkeypatch.setattr(pw, "verify_password", verify)
    codes = ["unknown"]
    for state in ["deleted_at", "archived_at", "unprotected"]:
        row = URL(
            short_code=state,
            long_url="https://example.com",
            password_hash=(
                pw.hash_password(PASSWORD) if state != "unprotected" else None
            ),
        )
        if state != "unprotected":
            setattr(row, state, utcnow())
        db_session.add(row)
        codes.append(state)
    db_session.commit()
    bodies = [
        client.post("/unlock/" + code, json={"password": PASSWORD}).json()
        for code in codes
    ]
    assert all(body == {"detail": "Link not found"} for body in bodies)
    assert verify.call_count == 4 and all(
        call.args[1] is None for call in verify.call_args_list
    )
    code = create(client)
    for _ in range(5):
        client.post("/unlock/" + code, json={"password": "wrong-password"})
    calls = verify.call_count
    response = client.post("/unlock/" + code, json={"password": PASSWORD})
    assert (
        response.status_code == 429 and response.headers["retry-after"] == "30"
    )
    assert verify.call_count == calls
    assert (
        client.patch("/urls/" + code, json={"password": PASSWORD}).status_code
        == 200
    )
    monkeypatch.setattr(settings, "READ_ONLY_MODE", True)
    assert (
        client.post("/unlock/" + code, json={"password": PASSWORD}).status_code
        == 200
    )
    counters[0].down = True
    assert (
        client.post("/unlock/" + code, json={"password": PASSWORD}).status_code
        == 503
    )
    assert click.call_count == 1


@pytest.mark.parametrize(
    "role,own,method,status",
    [
        ("viewer", True, "user", 403),
        ("member", True, "user", 200),
        ("member", False, "user", 404),
        ("admin", False, "user", 200),
        ("owner", False, "user", 200),
        ("member", True, "write", 200),
        ("member", True, "read", 403),
        ("member", False, "write", 404),
    ],
)
def test_password_edit_authorization(
    protected_client, db_session, role, own, method, status
):
    client, user, identity, _ = protected_client
    code = create(client)
    row = db_session.query(URL).filter_by(short_code=code).one()
    if method != "user":
        row.created_by = "77" if own else "88"
    elif not own:
        row.created_by_user_id = str(uuid4())
    db_session.commit()
    identity[0] = Principal(
        W,
        role,
        frozenset({method}) if method != "user" else frozenset(),
        "api_key" if method != "user" else "user",
        user_id=user.id if method == "user" else None,
        api_key_id=77 if method != "user" else None,
        email_verified=True,
    )
    for password in ["new-password", "changed-password", None]:
        assert (
            client.patch(
                "/urls/" + code, json={"password": password}
            ).status_code
            == status
        )


def test_cross_tenant_flag_and_privacy(
    protected_client, db_session, monkeypatch, caplog
):
    client, user, identity, _ = protected_client
    code = create(client)
    encoded = (
        db_session.query(URL).filter_by(short_code=code).one().password_hash
    )
    other = str(uuid4())
    db_session.add(Workspace(id=other, name="Other", slug="other"))
    db_session.commit()
    identity[0] = Principal(
        other,
        "owner",
        frozenset(),
        "user",
        user_id=user.id,
        email_verified=True,
    )
    assert (
        client.patch("/urls/" + code, json={"password": None}).status_code
        == 404
    )
    identity[0] = Principal(
        W, "owner", frozenset(), "user", user_id=user.id, email_verified=True
    )
    monkeypatch.setattr(settings, "PASSWORD_LINKS_ENABLED", False)
    assert (
        client.patch("/urls/" + code, json={"password": PASSWORD}).status_code
        == 503
    )
    assert (
        client.patch("/urls/" + code, json={"password": None}).status_code
        == 200
    )
    for body in [
        {"password": PASSWORD, "extra": PASSWORD},
        {"password": PASSWORD * 20},
        {PASSWORD: PASSWORD},
    ]:
        response = client.post("/unlock/" + code, json=body)
        assert response.status_code == 422 and PASSWORD not in response.text
    for row in db_session.query(AuditLog):
        assert PASSWORD not in str(row.__dict__) and encoded not in str(
            row.__dict__
        )
    assert PASSWORD not in caplog.text and encoded not in caplog.text


@pytest.mark.parametrize(
    "key,value",
    [
        ("PASSWORD_FAILURE_THRESHOLD", "0"),
        ("PASSWORD_LOCK_SECONDS", "901"),
        ("PASSWORD_MAX_LOCK_SECONDS", "901"),
        ("PASSWORD_GLOBAL_PER_MINUTE", "0"),
        ("PASSWORD_VERIFY_CONCURRENCY", "3"),
        ("PASSWORD_VERIFY_CONCURRENCY", "secret-sentinel"),
    ],
)
def test_settings_fail_safely(key, value):
    result = subprocess.run(
        [sys.executable, "-c", "import app.core.config"],
        env={**os.environ, key: value},
        capture_output=True,
        text=True,
    )
    assert (
        result.returncode != 0
        and "Invalid password-link limits" in result.stderr
    )
    assert "secret-sentinel" not in result.stderr


def test_password_settings_defaults():
    names = [
        "PASSWORD_LINKS_ENABLED",
        "PASSWORD_FAILURE_THRESHOLD",
        "PASSWORD_LOCK_SECONDS",
        "PASSWORD_MAX_LOCK_SECONDS",
        "PASSWORD_GLOBAL_PER_MINUTE",
        "PASSWORD_VERIFY_CONCURRENCY",
    ]
    environment = {
        key: value for key, value in os.environ.items() if key not in names
    }
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from app.core.config import settings; "
                "print(settings.PASSWORD_LINKS_ENABLED, "
                "settings.PASSWORD_FAILURE_THRESHOLD, "
                "settings.PASSWORD_LOCK_SECONDS, "
                "settings.PASSWORD_MAX_LOCK_SECONDS, "
                "settings.PASSWORD_GLOBAL_PER_MINUTE, "
                "settings.PASSWORD_VERIFY_CONCURRENCY)"
            ),
        ],
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "True 5 30 900 60 2"


def test_existing_unlock_alias_remains_resolvable(protected_client, db_session):
    from app.schemas.url_schema import RESERVED_CODES

    client, _, _, _ = protected_client
    assert "unlock" in RESERVED_CODES
    with pytest.raises(ValidationError):
        URLCreate(long_url="https://example.com", custom_alias="unlock")
    db_session.add(URL(short_code="unlock", long_url="https://example.com"))
    db_session.commit()
    result = client.get("/unlock", follow_redirects=False)
    assert (
        result.status_code == 307
        and result.headers["location"] == "https://example.com"
    )


def test_lifecycle_rechecked_after_shared_load(
    protected_client, db_session, monkeypatch
):
    from app.services.url_service import Destination

    client, _, _, click = protected_client
    code = create(client)
    # Model a waiter receiving the destination loaded before a password was set.
    monkeypatch.setattr(
        "app.services.url_service.loads.run",
        lambda *a: Destination("https://example.com/safe"),
    )
    result = client.get("/" + code, follow_redirects=False)
    assert result.headers["location"].endswith("/unlock/" + code)
    click.assert_not_called()


def test_password_validation_and_database_errors_are_safe(
    protected_client, monkeypatch, db_session, caplog
):
    from sqlalchemy.exc import OperationalError

    client, _, _, _ = protected_client
    code = create(client)
    for path in ["/shorten", "/urls/" + code]:
        call = client.post if path == "/shorten" else client.patch
        response = call(
            path,
            json={
                "long_url": "https://example.com",
                "password": PASSWORD * 100,
                PASSWORD: 1,
            },
        )
        assert response.status_code == 422 and PASSWORD not in response.text
    monkeypatch.setattr(
        db_session,
        "scalar",
        Mock(
            side_effect=OperationalError(
                "private sql", {}, Exception("private error")
            )
        ),
    )
    result = client.post("/unlock/" + code, json={"password": PASSWORD})
    assert (
        result.status_code == 503
        and result.headers["cache-control"] == "no-store"
    )
    assert "private sql" not in result.text + caplog.text


def test_protected_warning_returns_missing_even_if_ip_bucket_is_unavailable(
    protected_client, monkeypatch
):
    client, _, _, _ = protected_client
    code = create(client)
    monkeypatch.setattr(
        "app.api.trust.public_limit",
        Mock(side_effect=HTTPException(503, "unavailable")),
    )
    assert client.get("/warnings/" + code).json() == {
        "detail": "Link not found"
    }
    result = client.post("/warnings/" + code + "/continue")
    assert result.status_code == 404 and result.json() == {
        "detail": "Link not found"
    }
