from datetime import timedelta
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from app.api.auth import get_principal
from app.api.principal import Principal
from app.api.routes import router
from app.core.config import settings
from app.db.database import get_db
from app.middleware.hardening import BodyLimitMiddleware
from app.middleware.hardening import install_error_handlers
from app.models.identity import DEFAULT_WORKSPACE_ID as W
from app.models.identity import User
from app.models.identity import WorkspaceMember
from app.models.trust import AuditLog
from app.models.trust import DailyCreation
from app.models.trust import DeniedDomain
from app.models.url import LinkTag
from app.models.url import URL
from app.models.url_verdict import AbuseOutbox
from app.services.api_keys import utcnow
from app.services.reliability import ReliabilityControls


@pytest.fixture
def bulk_client(db_session, monkeypatch):
    user = User(
        id=str(uuid4()),
        email="fixture@example.test",
        email_verified=True,
        created_at=utcnow() - timedelta(days=2),
    )
    db_session.add(user)
    db_session.add(
        WorkspaceMember(workspace_id=W, user_id=user.id, role="owner")
    )
    db_session.commit()
    principal = Principal(
        W, "owner", frozenset(), "user", user_id=user.id, email_verified=True
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: principal
    app.add_middleware(BodyLimitMiddleware, limit=16384)
    app.add_middleware(ReliabilityControls)
    install_error_handlers(app)
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    monkeypatch.setattr("app.services.bulk_links.delete_cache", lambda *a: None)
    monkeypatch.setattr(
        "app.services.url_service.delete_cache", lambda *a: None
    )
    return TestClient(app), user, principal


def rows(n=2):
    return [
        {
            "long_url": "https://example.com/path?token=private",
            "alias": f"alias{i}",
            "title": "Private title",
            "tags": [" News ", "news"],
        }
        for i in range(n)
    ]


def counts(db):
    return [
        db.query(model).count()
        for model in [URL, LinkTag, AbuseOutbox, DailyCreation, AuditLog]
    ]


def test_preview_and_commit(bulk_client, db_session):
    client, user, _ = bulk_client
    before = counts(db_session)
    result = client.post("/urls/bulk/validate", json={"rows": rows()})
    assert result.status_code == 200, result.text
    assert result.json()["remaining_daily"] == 20
    assert counts(db_session) == before
    result = client.post("/urls/bulk", json={"rows": rows()})
    assert result.status_code == 200, result.text
    assert counts(db_session) == [2, 2, 2, 1, 1]
    assert db_session.scalar(select(DailyCreation)).count == 2
    assert db_session.scalar(select(AuditLog)).target == "2 links"
    for secret in ["example.com", "private", "Private title", "alias0"]:
        assert (
            secret
            not in client.post(
                "/urls/bulk/validate", json={"rows": rows()}
            ).text
        )
    assert all(
        r["workspace_id"] == W
        for r in [
            dict(workspace_id=u.workspace_id) for u in db_session.query(URL)
        ]
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "http://127.0.0.1",
        "http://10.1.2.3",
        "http://[::1]",
        "http://169.254.169.254",
        "http://[::ffff:127.0.0.1]",
        "javascript:alert(1)",
        "data:text/plain,a",
        "file:///etc/passwd",
        "ftp://example.com",
        "https://a:b@example.com",
        "https://example.com/a b",
        "https://example.com/\\x",
        "https://example.com/" + "a" * 2048,
    ],
)
def test_invalid_rows_private_and_atomic(bulk_client, db_session, url):
    client, _, _ = bulk_client
    body = {"rows": [rows(1)[0], {"long_url": url}]}
    preview = client.post("/urls/bulk/validate", json=body)
    assert preview.status_code == 200
    assert preview.json()["rows"][1]["error"]["code"] == "invalid_url"
    assert client.post("/urls/bulk", json=body).status_code == 422
    assert counts(db_session) == [0] * 5


@pytest.mark.parametrize(
    "daily,total,n,status",
    [(2, 200, 2, 200), (1, 200, 2, 429), (20, 2, 2, 200), (20, 1, 2, 402)],
)
def test_quota_boundaries(
    bulk_client, db_session, monkeypatch, daily, total, n, status
):
    client, _, _ = bulk_client
    monkeypatch.setattr(settings, "FREE_DAILY_LINKS", daily)
    monkeypatch.setattr(settings, "FREE_WORKSPACE_LINKS", total)
    response = client.post("/urls/bulk", json={"rows": rows(n)})
    assert response.status_code == status, response.text
    if status != 200:
        assert counts(db_session) == [0] * 5
    if status == 429:
        assert int(response.headers["Retry-After"]) > 0


def test_late_failure_rolls_back_everything(
    bulk_client, db_session, monkeypatch
):
    client, _, _ = bulk_client
    from app.services import bulk_links

    original = bulk_links.enqueue_created
    calls = []

    def enqueue(*args, **kwargs):
        calls.append(args[1])
        original(*args, **kwargs)
        if len(calls) == 2:
            raise RuntimeError("private URL contents")

    monkeypatch.setattr(bulk_links, "enqueue_created", enqueue)
    response = client.post("/urls/bulk", json={"rows": rows()})
    assert response.status_code == 503
    assert "private URL" not in response.text
    assert counts(db_session) == [0] * 5


def test_aliases_metadata_denied_and_cap(bulk_client, db_session, monkeypatch):
    client, _, _ = bulk_client
    db_session.add(DeniedDomain(domain="denied.example"))
    db_session.commit()
    body = {
        "rows": [
            {"long_url": "https://example.com", "alias": "HeAlTh"},
            *rows(1),
            *rows(1),
            {"long_url": "https://denied.example"},
            {"long_url": "https://example.com", "title": "x" * 121},
            {"long_url": "https://example.com", "tags": ["bad tag"]},
            {
                "long_url": "https://example.com",
                "expires_at": "2000-01-01T00:00:00Z",
            },
        ]
    }
    result = client.post("/urls/bulk/validate", json=body).json()["rows"]
    assert [r.get("error", {}).get("code") for r in result] == [
        "alias_reserved",
        None,
        "alias_duplicate_in_batch",
        "destination_denied",
        "invalid_title",
        "invalid_tags",
        "invalid_expiry",
    ]
    assert (
        client.post("/urls/bulk", json={"rows": rows(101)}).status_code == 422
    )
    assert (
        client.post(
            "/urls/bulk", json={"workspace_id": str(uuid4()), "rows": rows()}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/urls/bulk", content=b"x" * (settings.BULK_BODY_BYTES + 1)
        ).status_code
        == 413
    )
    monkeypatch.setattr(settings, "BULK_IMPORT_ENABLED", False)
    assert (
        client.post("/urls/bulk/validate", json={"rows": rows()}).status_code
        == 503
    )


@pytest.mark.parametrize(
    "state", ["unverified", "suspended", "deleted", "viewer"]
)
def test_owner_state(bulk_client, db_session, state):
    client, user, principal = bulk_client
    if state == "unverified":
        user.email_verified = False
    elif state == "viewer":
        db_session.get(WorkspaceMember, (W, user.id)).role = "viewer"
    else:
        setattr(user, state + "_at", utcnow())
    db_session.commit()
    assert client.post("/urls/bulk", json={"rows": rows()}).status_code == 403
    assert counts(db_session) == [0] * 5


def test_creation_switch_routes(bulk_client, db_session, monkeypatch):
    client, _, _ = bulk_client
    monkeypatch.setattr(settings, "LINK_CREATION_ENABLED", False)
    responses = [
        client.post(path, json={"rows": rows()})
        for path in [
            "/shorten",
            "/urls/bulk",
            "/urls/bulk/validate",
            "/urls/bulk/",
        ]
    ]
    assert all(
        r.status_code == 503 and r.json() == responses[0].json()
        for r in responses
    )
    assert counts(db_session) == [0] * 5
    assert client.get("/urls").status_code == 200
    assert (
        client.patch("/urls/missing", json={"title": "Test"}).status_code == 404
    )
    assert client.post("/urls/bulk/other", json={}).status_code != 503
    monkeypatch.setattr(settings, "LINK_CREATION_ENABLED", True)
    assert (
        client.post(
            "/shorten", json={"long_url": "https://example.com/"}
        ).status_code
        == 200
    )
    assert (
        client.post("/urls/bulk/validate", json={"rows": rows()}).status_code
        == 200
    )
    assert client.post("/urls/bulk", json={"rows": rows()}).status_code == 200


def test_bulk_bucket_is_separate(isolated_cache, monkeypatch):
    from types import SimpleNamespace

    from fastapi import HTTPException
    from starlette.requests import Request

    from app.middleware.rate_limiter import limit_write

    monkeypatch.setattr(settings, "CLIENT_IP_MODE", "peer_only")
    isolated_cache.clock = lambda: 100.0
    for path in ["/urls/bulk", "/urls/bulk/validate"]:
        request = Request(
            {
                "type": "http",
                "route": SimpleNamespace(path=path),
                "client": ("127.0.0.1", 1),
                "headers": [],
            }
        )
        for _ in range(3):
            limit_write(request, "user:test")
        with pytest.raises(HTTPException) as exc:
            limit_write(request, "user:test")
        assert (
            exc.value.status_code == 429
            and int(exc.value.headers["Retry-After"]) > 0
        )
    request = Request(
        {
            "type": "http",
            "route": SimpleNamespace(path="/shorten"),
            "client": ("127.0.0.1", 1),
            "headers": [],
        }
    )
    limit_write(request, "user:test")


@pytest.mark.parametrize("scope,status", [("read", 403), ("write", 200)])
def test_key_scope_and_tenant(bulk_client, db_session, scope, status):
    from app.models.api_key import APIKey

    client, user, _ = bulk_client
    key = APIKey(
        name="fixture",
        key_hash="a" * 64,
        prefix="fixture",
        scopes=[scope],
        workspace_id=W,
        created_by_user_id=user.id,
    )
    db_session.add(key)
    db_session.commit()
    client.app.dependency_overrides[get_principal] = lambda: Principal(
        W, "member", frozenset({scope}), "api_key", api_key_id=key.id
    )
    response = client.post("/urls/bulk", json={"rows": rows(1)})
    assert response.status_code == status, response.text
    if status == 200:
        row = db_session.scalar(select(URL))
        assert row.workspace_id == W and row.created_by_user_id == user.id


def test_archived_counts_and_preview_no_locks(
    bulk_client, db_session, monkeypatch
):
    from sqlalchemy import event

    client, _, _ = bulk_client
    db_session.add(
        URL(
            short_code="archived",
            long_url="https://example.com",
            workspace_id=W,
            archived_at=utcnow(),
        )
    )
    db_session.commit()
    monkeypatch.setattr(settings, "FREE_WORKSPACE_LINKS", 2)
    statements = []

    def capture(state):
        statements.append(str(state.statement))

    event.listen(db_session, "do_orm_execute", capture)
    try:
        result = client.post("/urls/bulk/validate", json={"rows": rows()})
        assert result.json()["remaining_workspace"] == 1
        assert not any("FOR UPDATE" in sql for sql in statements)
    finally:
        event.remove(db_session, "do_orm_execute", capture)
    assert client.post("/urls/bulk", json={"rows": rows()}).status_code == 402
    assert (
        db_session.query(URL).count() == 1
        and db_session.query(DailyCreation).count() == 0
    )


def test_row_errors_do_not_echo_cells_or_unknown_fields(bulk_client):
    client, _, _ = bulk_client
    for endpoint in ["/urls/bulk", "/urls/bulk/validate"]:
        response = client.post(
            endpoint,
            json={
                "rows": [
                    {
                        "long_url": "https://example.com",
                        "secret-cell": "private-destination",
                    }
                ]
            },
        )
        assert (
            "secret-cell" not in response.text
            and "private-destination" not in response.text
        )
        response = client.post(
            endpoint,
            json={"rows": rows(1), "private-destination": "secret-cell"},
        )
        assert response.status_code == 422
        assert (
            "secret-cell" not in response.text
            and "private-destination" not in response.text
        )


def test_alias_race_rolls_back(bulk_client, db_session, monkeypatch):
    from app.repositories.url_repository import AliasTakenError
    from app.repositories.url_repository import URLRepository

    client, _, _ = bulk_client
    original = URLRepository.create_with_code

    def create(self, *args, **kwargs):
        if args[2] == "alias1":
            raise AliasTakenError("secret-cell")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(URLRepository, "create_with_code", create)
    response = client.post("/urls/bulk", json={"rows": rows()})
    assert response.status_code == 409 and "secret-cell" not in response.text
    assert counts(db_session) == [0] * 5


def test_disabled_creation_does_not_change_reads_or_edit(
    bulk_client, db_session, monkeypatch
):
    client, user, _ = bulk_client
    db_session.add(
        URL(
            short_code="existing",
            long_url="https://example.com",
            workspace_id=W,
            created_by_user_id=user.id,
        )
    )
    db_session.commit()
    for enabled in [False, True]:
        monkeypatch.setattr(settings, "LINK_CREATION_ENABLED", enabled)
        for path in [
            "/urls",
            "/urls/existing",
            "/urls/existing/status",
            "/analytics/existing",
        ]:
            assert client.get(path).status_code == 200
        assert (
            client.patch(
                "/urls/existing", json={"title": "Updated"}
            ).status_code
            == 200
        )
        assert client.post("/URLS/BULK", json={}).status_code != 200


def test_missing_validated_data_rolls_back(
    bulk_client, db_session, monkeypatch
):
    from fastapi import HTTPException

    from app.services import bulk_links

    _, _, principal = bulk_client
    before = counts(db_session)
    monkeypatch.setattr(
        bulk_links,
        "validate_rows",
        lambda *_: ([{"status": "valid"}], [None]),
    )
    with pytest.raises(HTTPException) as caught:
        bulk_links.run_bulk(db_session, principal, rows(1), commit=True)
    assert caught.value.status_code == 503
    assert caught.value.detail["code"] == "bulk_failed"
    cause = caught.value.__context__
    assert isinstance(cause, RuntimeError)
    assert str(cause) == "Validated bulk row has no link data"
    assert counts(db_session) == before
