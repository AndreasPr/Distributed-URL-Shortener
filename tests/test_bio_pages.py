from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
import pytest
from sqlalchemy import func
from sqlalchemy import select

from app.api.principal import Principal
from app.core.config import settings
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.identity import User
from app.models.identity import WorkspaceMember
from app.models.trust import AuditLog
from app.models.trust import BioLink
from app.models.trust import BioPage
from app.models.trust import DailyCreation
from app.models.url import URL
from app.models.url_verdict import AbuseOutbox
from app.services import bio_pages as bio
from app.services.api_keys import utcnow


@pytest.fixture
def owner(db_session, monkeypatch):
    user = User(
        id=str(uuid4()),
        email="bio@example.test",
        email_verified=True,
        created_at=utcnow() - timedelta(days=3),
    )
    db_session.add(user)
    db_session.add(
        WorkspaceMember(
            workspace_id=DEFAULT_WORKSPACE_ID, user_id=user.id, role="owner"
        )
    )
    db_session.commit()
    monkeypatch.setattr(bio, "daily_views", lambda _: [])
    monkeypatch.setattr(bio, "delete_cache", lambda _: None)
    return Principal(
        user_id=user.id,
        workspace_id=DEFAULT_WORKSPACE_ID,
        role="owner",
        scopes=frozenset(),
        auth_method="user",
        email_verified=True,
    )


def payload(**kw):
    return bio.BioInput.model_validate(
        {
            "handle": "my-profile",
            "display_name": "A person",
            "published": True,
            "links": [{"title": "Example", "long_url": "https://example.com"}],
            **kw,
        }
    )


@pytest.mark.parametrize(
    "handle",
    [
        "admin",
        "a-d-m-i-n",
        "12345",
        "-hello",
        "hello-",
        "hello--world",
        "a",
        "école",
        "Ｓupport",
        "hello/world",
    ],
)
def test_bad_handles(handle):
    with pytest.raises(ValueError):
        bio.handle_value(handle)


@pytest.mark.parametrize(
    "value",
    [
        "x\x00",
        "x\u202e",
        "x\u200b",
        "https://example.com",
        "me@example.com",
        "+1 555 123 4567",
    ],
)
def test_bad_text(value):
    with pytest.raises(ValueError):
        bio.text_value(value, 280)


def test_plain_text_and_normalization():
    assert (
        bio.text_value(" <script>alert(1)</script> ", 60)
        == "<script>alert(1)</script>"
    )
    assert bio.text_value("e\u0301", 60) == "é"
    assert bio.handle_value("My-Profile") == "my-profile"
    with pytest.raises(ValidationError):
        payload(theme="custom")
    with pytest.raises(ValidationError):
        payload(extra="secret")


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "http://127.0.0.1",
        "http://10.0.0.1",
        "http://[::1]",
        "http://169.254.169.254",
        "http://[::ffff:127.0.0.1]",
        "javascript:alert(1)",
        "data:text/plain,x",
        "file:///tmp/x",
        "ftp://example.com",
        "https://u:p@example.com",
        "https://example.com/" + "x" * 2048,
    ],
)
def test_unsafe_destinations(url, db_session, owner):
    with pytest.raises(ValidationError):
        payload(links=[{"title": "x", "long_url": url}])
    assert db_session.scalar(select(func.count()).select_from(BioPage)) == 0


def test_save_reuses_outbox_quota_and_public_redaction(db_session, owner):
    result = bio.save_page(db_session, owner, payload())
    assert result["page"]["links"][0]["status"] == "active"
    assert db_session.scalar(select(func.count()).select_from(AbuseOutbox)) == 1
    assert db_session.scalar(select(DailyCreation)).count == 1
    page_id, public = bio.public_view(db_session, "my-profile")
    assert set(public) == {"display_name", "bio", "theme", "links"}
    assert set(public["links"][0]) == {"title", "short_code"}
    assert "example.com" not in str(public)
    row = db_session.scalar(select(URL))
    row.archived_at = utcnow()
    db_session.commit()
    assert bio.public_view(db_session, "my-profile")[1]["links"] == []


def test_atomic_late_failure(db_session, owner, monkeypatch):
    def fail(*a, **k):
        raise RuntimeError("sentinel")

    monkeypatch.setattr(bio, "probation", fail)
    with pytest.raises(RuntimeError):
        bio.save_page(db_session, owner, payload())
    for model in (URL, BioPage, BioLink, AbuseOutbox, AuditLog, DailyCreation):
        assert db_session.scalar(select(func.count()).select_from(model)) == 0


def test_cap_and_flag(db_session, owner, monkeypatch):
    monkeypatch.setattr(settings, "FREE_BIO_LINKS", 1)
    with pytest.raises(HTTPException) as exc:
        bio.save_page(
            db_session,
            owner,
            payload(
                links=[{"title": "x", "long_url": "https://example.com"}] * 2
            ),
        )
    assert exc.value.status_code == 402
    monkeypatch.setattr(settings, "BIO_PUBLISHING_ENABLED", False)
    with pytest.raises(HTTPException) as exc:
        bio.save_page(db_session, owner, payload())
    assert exc.value.status_code == 503
    bio.save_page(db_session, owner, payload(published=False))
    with pytest.raises(HTTPException) as exc:
        bio.public_view(db_session, "my-profile")
    assert exc.value.status_code == 404


def test_replacement_archives_and_delete(db_session, owner):
    bio.save_page(db_session, owner, payload())
    first = db_session.scalar(select(URL))
    bio.save_page(
        db_session,
        owner,
        payload(links=[{"title": "Second", "long_url": "https://example.org"}]),
    )
    assert first.archived_at is not None
    bio.save_page(db_session, owner, payload(delete=True, links=[]))
    assert bio.page_for(db_session, DEFAULT_WORKSPACE_ID) is None
    assert all(row.archived_at for row in db_session.scalars(select(URL)))


def test_shared_validation_fixture():
    import json
    from pathlib import Path

    data = json.loads(Path("frontend/lib/bio-validation.json").read_text())
    assert sorted(bio.RESERVED) == data["reserved"]
    for value, valid in data["handles"]:
        if valid:
            bio.handle_value(value)
        else:
            with pytest.raises(ValueError):
                bio.handle_value(value)
    for value, valid in data["texts"]:
        if valid:
            bio.text_value(value, 280)
        else:
            with pytest.raises(ValueError):
                bio.text_value(value, 280)


def test_creator_suspension_and_delete_hide(db_session, owner):
    bio.save_page(db_session, owner, payload())
    user = db_session.get(User, owner.user_id)
    user.suspended_at = utcnow()
    db_session.commit()
    with pytest.raises(HTTPException):
        bio.public_view(db_session, "my-profile")
    user.suspended_at = None
    db_session.commit()
    assert bio.public_view(db_session, "my-profile")[1]["links"]
    user.deleted_at = utcnow()
    db_session.commit()
    with pytest.raises(HTTPException):
        bio.public_view(db_session, "my-profile")


def test_data_rights_bio(db_session, owner):
    from app.services.data_rights import export_user
    from app.services.data_rights import purge_due

    bio.save_page(db_session, owner, payload())
    result = export_user(db_session, owner.user_id)["bio_pages"]
    assert (
        len(result) == 1
        and "long_url" not in str(result)
        and "views" not in str(result)
    )
    assert export_user(db_session, str(uuid4()))["bio_pages"] == []
    user = db_session.get(User, owner.user_id)
    user.deleted_at = utcnow() - timedelta(days=31)
    db_session.commit()
    assert purge_due(db_session) == 1
    assert bio.page_for(db_session, DEFAULT_WORKSPACE_ID) is None
    assert purge_due(db_session) == 0


def test_purge_preserves_shared_page(db_session, owner):
    from app.services.data_rights import purge_due

    bio.save_page(db_session, owner, payload())
    other = User(
        id=str(uuid4()), email="other@example.test", email_verified=True
    )
    db_session.add(other)
    db_session.flush()
    db_session.add(
        WorkspaceMember(
            workspace_id=DEFAULT_WORKSPACE_ID, user_id=other.id, role="admin"
        )
    )
    db_session.get(User, owner.user_id).deleted_at = utcnow() - timedelta(
        days=31
    )
    db_session.commit()
    assert purge_due(db_session) == 1
    page = bio.page_for(db_session, DEFAULT_WORKSPACE_ID)
    assert page.created_by_user_id is None and not page.published
    assert purge_due(db_session) == 0


@pytest.mark.parametrize(
    "role,allowed",
    [("viewer", False), ("member", False), ("admin", True), ("owner", True)],
)
def test_route_authorization(db_session, owner, role, allowed):
    from dataclasses import replace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.auth import get_principal
    from app.api.workspaces import router
    from app.db.database import get_db

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_principal] = lambda: replace(owner, role=role)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        response = client.put(
            f"/workspaces/{owner.workspace_id}/bio", json=payload().model_dump()
        )
        assert response.status_code == (200 if allowed else 403)
        assert client.get(f"/workspaces/{uuid4()}/bio").status_code == 404


def test_public_counter_outage_and_operator(
    db_session, owner, monkeypatch, capsys
):
    bio.save_page(db_session, owner, payload())

    class Down:
        def pipeline(self, **kw):
            raise ConnectionError("secret")

        def mget(self, *a):
            raise ConnectionError("secret")

    monkeypatch.setattr(bio.cache, "redis_client", Down())
    bio.count_view("page")
    assert bio.daily_views("page") == []  # fixture replaces reader
    bio.set_disabled(db_session, "my-profile", True)
    with pytest.raises(HTTPException):
        bio.public_view(db_session, "my-profile")
    bio.set_disabled(db_session, "my-profile", False)
    assert bio.public_view(db_session, "my-profile")[1]["links"]
    events = list(
        db_session.scalars(select(AuditLog).where(AuditLog.actor_id == "cli"))
    )
    assert [e.action for e in events] == ["bio.disabled", "bio.enabled"]
    assert "secret" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "state",
    ["unknown", "unpublished", "disabled", "flag_off", "deleted_creator"],
)
def test_public_missing_body_identical(db_session, owner, monkeypatch, state):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.routes import router
    from app.db.database import get_db

    bio.save_page(db_session, owner, payload())
    page = bio.page_for(db_session, owner.workspace_id)
    handle = "missing" if state == "unknown" else page.handle
    if state == "unpublished":
        page.published = False
    if state == "disabled":
        page.disabled_at = utcnow()
    if state == "flag_off":
        monkeypatch.setattr(settings, "BIO_PUBLISHING_ENABLED", False)
    if state == "deleted_creator":
        db_session.get(User, owner.user_id).deleted_at = utcnow()
    db_session.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    monkeypatch.setattr("app.api.trust.public_limit", lambda _: None)
    with TestClient(app) as client:
        result = client.get("/bio/" + handle)
        assert result.status_code == 404 and result.json() == {
            "detail": "Page not found"
        }
        assert result.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "status", ["deleted", "archived", "expired", "blocked"]
)
def test_lifecycle_hides_links(db_session, owner, status):
    from app.models.url_verdict import URLVerdict

    bio.save_page(db_session, owner, payload())
    row = db_session.scalar(select(URL))
    if status == "blocked":
        db_session.add(
            URLVerdict(
                short_code=row.short_code,
                workspace_id=owner.workspace_id,
                verdict="malicious",
                score=1,
                reasons=[],
                source="heuristic",
            )
        )
    else:
        setattr(
            row,
            {
                "deleted": "deleted_at",
                "archived": "archived_at",
                "expired": "expires_at",
            }[status],
            utcnow() - timedelta(seconds=1),
        )
    db_session.commit()
    assert bio.public_view(db_session, "my-profile")[1]["links"] == []


def test_product_and_denylist_atomic(db_session, owner, monkeypatch):
    from app.models.trust import DeniedDomain

    monkeypatch.setattr(settings, "PRODUCT_HOSTS", ["product.example"])
    db_session.add(DeniedDomain(domain="denied.example"))
    db_session.commit()
    for host in ["product.example", "denied.example"]:
        with pytest.raises(HTTPException):
            bio.save_page(
                db_session,
                owner,
                payload(links=[{"title": "x", "long_url": "https://" + host}]),
            )
        assert db_session.scalar(select(func.count()).select_from(URL)) == 0


def test_api_key_and_unverified_access(db_session, owner):
    from dataclasses import replace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.auth import get_principal
    from app.api.workspaces import router
    from app.db.database import get_db
    from app.services.api_keys import create_key

    key, _ = create_key(
        db_session,
        "bio reader",
        ["read"],
        workspace_id=owner.workspace_id,
        created_by_user_id=owner.user_id,
    )
    principal = replace(
        owner,
        user_id=None,
        api_key_id=key.id,
        auth_method="api_key",
        scopes=frozenset({"read"}),
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: principal
    with TestClient(app) as client:
        path = f"/workspaces/{owner.workspace_id}/bio"
        assert client.get(path).status_code == 200
        assert client.put(path, json=payload().model_dump()).status_code == 403
        principal = replace(owner, email_verified=False)
        assert client.put(path, json=payload().model_dump()).status_code == 403


def test_public_redis_cap_and_failure(db_session, owner, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.routes import router
    from app.db.database import get_db

    bio.save_page(db_session, owner, payload())

    class Counter:
        mode = "limit"

        def pipeline(self, **kw):
            if self.mode == "down":
                raise ConnectionError("private-secret")
            return self

        def incr(self, *a):
            return self

        def expire(self, *a):
            return self

        def execute(self):
            return [121, True]

    redis = Counter()
    monkeypatch.setattr(bio.cache, "redis_client", redis)
    monkeypatch.setattr("app.api.trust.public_limit", lambda _: None)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        assert client.get("/bio/my-profile").status_code == 429
        redis.mode = "down"
        result = client.get("/bio/my-profile")
        assert result.status_code == 200 and "private-secret" not in result.text


def test_probation_and_password_retained(db_session, owner):
    db_session.get(User, owner.user_id).created_at = utcnow()
    db_session.commit()
    bio.save_page(
        db_session,
        owner,
        payload(
            links=[
                {
                    "title": "Test",
                    "long_url": "https://paypal.a.b.c.d.example.zip/login",
                }
            ]
        ),
    )
    from app.models.url_verdict import URLVerdict

    assert db_session.scalar(select(URLVerdict)) is not None
    row = db_session.scalar(select(URL))
    row.password_hash = "not-a-real-hash"
    code = row.short_code
    bio.save_page(
        db_session,
        owner,
        payload(links=[{"title": "Renamed", "short_code": code}]),
    )
    assert db_session.get(URL, row.id).password_hash == "not-a-real-hash"


def test_cli_disable_enable_redacted(db_session, owner, monkeypatch, capsys):
    from contextlib import nullcontext
    import sys

    from app import cli

    bio.save_page(db_session, owner, payload())
    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(db_session))
    for action in ["disable", "enable"]:
        monkeypatch.setattr(
            sys, "argv", ["cli", "bio", action, "--handle", "my-profile"]
        )
        cli.main()
        assert capsys.readouterr().out.strip() == '{"changed": true}'
    assert bio.page_for(db_session, owner.workspace_id).disabled_at is None


def test_response_failure_rolls_back_all_rows(db_session, owner, monkeypatch):
    def fail(*args):
        raise RuntimeError("private sentinel")

    monkeypatch.setattr(bio, "owner_view", fail)
    with pytest.raises(RuntimeError):
        bio.save_page(db_session, owner, payload())
    for model in (URL, BioPage, BioLink, AbuseOutbox, AuditLog, DailyCreation):
        assert db_session.scalar(select(func.count()).select_from(model)) == 0


def test_response_includes_links_without_autoflush(db_session, owner):
    db_session.autoflush = False
    result = bio.save_page(db_session, owner, payload())
    assert len(result["page"]["links"]) == 1


def test_handle_collision_is_generic_and_atomic(db_session, owner):
    from app.models.identity import Workspace

    other = Workspace(id=str(uuid4()), name="Other", slug="bio-other")
    db_session.add(other)
    db_session.flush()
    db_session.add(
        BioPage(
            workspace_id=other.id,
            handle="my-profile",
            display_name="Private owner",
            bio="",
            theme="minimal-slate",
            published=False,
        )
    )
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        bio.save_page(db_session, owner, payload(handle="MY-PROFILE"))
    assert exc.value.status_code == 409
    assert exc.value.detail == "Handle unavailable"
    for model in (URL, BioLink, AbuseOutbox, AuditLog, DailyCreation):
        assert db_session.scalar(select(func.count()).select_from(model)) == 0
    assert db_session.scalar(select(func.count()).select_from(BioPage)) == 1


def test_view_counter_has_only_page_day_and_expiry(monkeypatch):
    class Counter:
        def __init__(self):
            self.calls = []

        def pipeline(self, **kwargs):
            return self

        def incr(self, key):
            self.calls.append(("incr", key))

        def expire(self, key, ttl):
            self.calls.append(("expire", key, ttl))

        def execute(self):
            self.calls.append(("execute",))

    counter = Counter()
    monkeypatch.setattr(bio.cache, "redis_client", counter)
    page_id = uuid4()
    bio.count_view(page_id)
    key = f"bio:views:{page_id}:{utcnow().date().isoformat()}"
    assert counter.calls == [
        ("incr", key),
        ("expire", key, 90 * 86400),
        ("execute",),
    ]
