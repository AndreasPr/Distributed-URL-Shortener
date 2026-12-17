from datetime import datetime
from datetime import timedelta
from datetime import timezone
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy import event

from app.api.auth import get_principal
from app.api.principal import Principal
from app.api.routes import router
from app.db.database import get_db
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.identity import Workspace
from app.models.trust import AuditLog
from app.models.url import LinkTag
from app.models.url import URL
from app.repositories.url_repository import URLRepository
from app.schemas.url_schema import URLPatch

W = DEFAULT_WORKSPACE_ID


@pytest.fixture
def client(db_session):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: Principal(
        W,
        "owner",
        frozenset(),
        "user",
        user_id=str(uuid4()),
        email_verified=True,
    )
    return TestClient(app)


def test_patch_validation():
    assert URLPatch(title="  Name  ", tags=[" A ", "a", "B-2"]).model_dump()[
        "tags"
    ] == ["a", "b-2"]
    assert URLPatch(title="  ").title is None
    for body in [
        {},
        {"title": "x" * 121},
        {"title": "a\nb"},
        {"tags": ["no space"]},
        {"tags": [str(i) for i in range(11)]},
        {"tags": None},
        {"archived": None},
        {"unknown": 1},
        {"long_url": "https://example.com"},
        {"expires_at": "2039-01-01T00:00:00"},
        {"expires_at": "2000-01-01T00:00:00Z"},
    ]:
        with pytest.raises(ValidationError):
            URLPatch(**body)
    assert URLPatch(expires_at=None).expires_at is None


def test_search_escaping_tags_and_stable_pagination(client, db_session):
    now = datetime(2026, 1, 1)
    needles = ["%", "_", "'", "\\", "!", "東京"]
    for i, value in enumerate(needles):
        row = URL(
            short_code=f"code{i}",
            long_url="https://example.com",
            title=f"Title{value}",
            created_at=now,
        )
        db_session.add(row)
        db_session.flush()
        db_session.add(LinkTag(url_id=row.id, workspace_id=W, tag="news"))
    db_session.commit()
    for i, value in enumerate(needles):
        rows = client.get("/urls", params={"q": value}).json()
        assert [r["short_code"] for r in rows] == [f"code{i}"]
    assert len(client.get("/urls", params={"tag": " NEWS "}).json()) == 6
    assert client.get("/urls", params={"tag": "bad tag"}).status_code == 422
    assert client.get("/urls", params={"q": "x" * 100}).status_code == 200
    assert client.get("/urls", params={"q": "x" * 101}).status_code == 422
    assert [
        r["short_code"]
        for r in client.get("/urls", params={"limit": 2, "offset": 2}).json()
    ] == ["code3", "code2"]
    statements = []

    def record(*args):
        statements.append(args[2])

    event.listen(db_session.bind, "before_cursor_execute", record)
    try:
        rows = URLRepository().list_recent(db_session, workspace_id=W)
        assert len(statements) == 2
        assert rows[0]["tags"] == ["news"]
    finally:
        event.remove(db_session.bind, "before_cursor_execute", record)


def test_default_list_additive(client, db_session):
    db_session.add(URL(short_code="old", long_url="https://example.com"))
    db_session.commit()
    row = client.get("/urls").json()[0]
    assert row["short_code"] == "old" and row["click_count"] == 0
    assert (
        row["title"] is None
        and row["tags"] == []
        and row["archived_at"] is None
    )


def test_direct_get_includes_archived_beyond_latest_100(client, db_session):
    for i in range(105):
        db_session.add(
            URL(
                short_code=f"old{i}",
                long_url="https://example.com",
                created_at=datetime(2020, 1, 1),
            )
        )
    archived = URL(
        short_code="paused",
        long_url="https://example.com",
        archived_at=datetime.now(),
    )
    db_session.add(archived)
    db_session.add(
        URL(
            short_code="deleted",
            long_url="https://example.com",
            deleted_at=datetime.now(),
        )
    )
    db_session.commit()
    assert client.get("/urls/old0").json()["long_url"] == "https://example.com"
    assert client.get("/urls/paused").json()["archived_at"]
    assert client.get("/urls/deleted").status_code == 404


@pytest.mark.parametrize(
    "role,method,scope,own,expected",
    [
        ("viewer", "user", "", True, 403),
        ("member", "user", "", True, 200),
        ("member", "user", "", False, 404),
        ("admin", "user", "", False, 200),
        ("owner", "user", "", False, 200),
        ("member", "api_key", "write", True, 200),
        ("member", "api_key", "write", False, 404),
        ("member", "api_key", "read", True, 403),
    ],
)
def test_get_patch_authorization(
    client, db_session, role, method, scope, own, expected
):
    user = str(uuid4())
    principal = Principal(
        W,
        role,
        frozenset([scope]),
        method,
        user_id=user if method == "user" else None,
        api_key_id=7 if method == "api_key" else None,
        email_verified=True,
    )
    client.app.dependency_overrides[get_principal] = lambda: principal
    db_session.add(
        URL(
            short_code="edit",
            long_url="https://example.com",
            created_by_user_id=user if own else str(uuid4()),
            created_by="7" if own else "8",
        )
    )
    db_session.commit()
    assert client.get("/urls/edit").status_code == (
        403 if method == "api_key" and scope == "write" else 200
    )
    assert (
        client.patch("/urls/edit", json={"title": "New title"}).status_code
        == expected
    )


def test_patch_lifecycle_expiry_audit_and_tenant(
    client, db_session, monkeypatch
):
    from unittest.mock import Mock

    from app.models.url_verdict import URLVerdict
    from app.services.url_service import URLService
    import app.services.url_service as module

    row = URL(
        short_code="edit",
        long_url="https://example.com",
        expires_at=datetime(2000, 1, 1),
    )
    db_session.add(row)
    db_session.add(
        URLVerdict(
            short_code="edit",
            verdict="malicious",
            score=1,
            source="heuristic",
            reasons=[],
        )
    )
    db_session.commit()
    invalidate = Mock()
    monkeypatch.setattr(module.loads, "invalidate", invalidate)
    evict = Mock()
    monkeypatch.setattr(module, "delete_cache", evict)
    assert (
        client.patch(
            "/urls/edit",
            json={
                "title": "Private title",
                "tags": [" A ", "a"],
                "archived": True,
            },
        ).status_code
        == 200
    )
    assert client.get("/urls/edit/status").json()["status"] == "archived"
    assert client.get("/urls").json() == []
    assert client.get("/urls", params={"status": "archived"}).json()[0][
        "tags"
    ] == ["a"]
    # A stale positive entry (e.g. another replica) must still respect
    # paused state.
    monkeypatch.setattr(
        module,
        "get_cache",
        lambda code: '{"version":1,"kind":"url","url":"https://example.com"}',
    )
    assert URLService().resolve(db_session, "edit") is None
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert (
        client.patch(
            "/urls/edit", json={"archived": False, "expires_at": future}
        ).status_code
        == 200
    )
    assert client.get("/urls/edit/status").json()["status"] == "blocked"
    assert (
        client.patch(
            "/urls/edit", json={"expires_at": None, "tags": []}
        ).json()["expires_at"]
        is None
    )
    assert invalidate.call_count == 3 and evict.call_count >= 3
    audits = db_session.query(AuditLog).all()
    assert {r.action for r in audits} == {
        "link.updated",
        "link.archived",
        "link.restored",
    }
    assert all(r.target == "edit" and r.details == {} for r in audits)
    row.deleted_at = datetime.now()
    db_session.commit()
    assert client.get("/urls/edit/status").json()["status"] == "deleted"
    other = str(uuid4())
    db_session.add(Workspace(id=other, name="Other", slug="other"))
    db_session.flush()
    db_session.add(
        URL(
            short_code="other",
            long_url="https://example.com",
            workspace_id=other,
        )
    )
    db_session.commit()
    assert client.get("/urls/other").status_code == 404
    assert client.patch("/urls/other", json={"title": "No"}).status_code == 404


def test_archive_restore_warm_cache_redirect(client, db_session):
    db_session.add(URL(short_code="warm", long_url="https://example.com"))
    db_session.commit()
    assert client.get("/warm", follow_redirects=False).status_code == 307
    assert (
        client.patch("/urls/warm", json={"archived": True}).status_code == 200
    )
    assert client.get("/warm", follow_redirects=False).status_code == 404
    assert (
        client.patch("/urls/warm", json={"archived": False}).status_code == 200
    )
    assert client.get("/warm", follow_redirects=False).status_code == 307


def test_patch_commits_once_and_rejects_destination_without_changes(
    client, db_session, monkeypatch
):
    from unittest.mock import Mock

    from app.models.url_verdict import URLVerdict

    db_session.add(URL(short_code="locked", long_url="https://example.com"))
    db_session.add(
        URLVerdict(
            short_code="locked",
            verdict="clean",
            score=0,
            source="heuristic",
            reasons=[],
            review_decision="allow",
        )
    )
    db_session.commit()
    commit = Mock(wraps=db_session.commit)
    monkeypatch.setattr(db_session, "commit", commit)
    assert (
        client.patch(
            "/urls/locked", json={"title": "Metadata", "tags": ["tag"]}
        ).status_code
        == 200
    )
    assert commit.call_count == 1
    for destination in [
        "https://example.org",
        "http://localhost",
        "javascript:alert(1)",
    ]:
        response = client.patch(
            "/urls/locked",
            json={"long_url": destination, "title": "Must not change"},
        )
        assert response.status_code == 422
    assert client.get("/urls/locked").json()["title"] == "Metadata"
    assert (
        client.get("/urls/locked").json()["long_url"] == "https://example.com"
    )
    assert db_session.get(URLVerdict, "locked").review_decision == "allow"


def test_archived_rows_still_consume_capacity(
    client, db_session, owned_key, monkeypatch
):
    from app.core.config import settings

    _, raw = owned_key(db_session, "owner", ["admin"])
    client.app.dependency_overrides.pop(get_principal)
    client.headers["X-API-Key"] = raw
    monkeypatch.setattr(settings, "FREE_WORKSPACE_LINKS", 1)
    code = client.post(
        "/shorten", json={"long_url": "https://example.com"}
    ).json()["short_code"]
    assert (
        client.patch("/urls/" + code, json={"archived": True}).status_code
        == 200
    )
    assert (
        client.post(
            "/shorten", json={"long_url": "https://example.org"}
        ).status_code
        == 402
    )
