from unittest.mock import MagicMock

from fastapi import HTTPException
from fastapi import Request
from fastapi.responses import RedirectResponse

from app.api.principal import Principal
import app.api.routes as routes
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.schemas.url_schema import URLCreate
from app.services.link_attribution import Attribution

KEY = Principal(
    api_key_id=123,
    workspace_id=DEFAULT_WORKSPACE_ID,
    role="admin",
    scopes=frozenset({"admin"}),
    auth_method="api_key",
)


def test_create_short_url_returns_service_code(
    monkeypatch, db_session, auth_key
):
    monkeypatch.setattr(
        routes.service, "shorten", MagicMock(return_value="abc")
    )
    db = db_session
    key = Principal(
        api_key_id=auth_key[0].id,
        workspace_id=DEFAULT_WORKSPACE_ID,
        role="admin",
        scopes=frozenset({"admin"}),
        auth_method="api_key",
    )
    req = URLCreate(long_url="https://example.com")

    result = routes.create_short_url(
        req, Request({"type": "http", "headers": []}), key=key, db=db
    )

    assert result == {
        "short_code": "abc",
        "created_via": "api",
        "agent_label": None,
    }
    routes.service.shorten.assert_called_once_with(
        db,
        str(req.long_url),
        None,
        None,
        created_by=str(auth_key[0].id),
        workspace_id=DEFAULT_WORKSPACE_ID,
        created_by_user_id=auth_key[0].created_by_user_id,
        attribution=Attribution("api"),
    )


def test_redirect_returns_redirect_response(monkeypatch):
    monkeypatch.setattr(
        routes.service, "resolve", MagicMock(return_value="https://example.com")
    )
    db = MagicMock()

    response = routes.redirect("abc", db)

    assert isinstance(response, RedirectResponse)
    assert response.headers["location"] == "https://example.com"


def test_redirect_raises_404_for_missing_code(monkeypatch):
    monkeypatch.setattr(routes.service, "resolve", MagicMock(return_value=None))
    db = MagicMock()

    try:
        routes.redirect("missing", db)
        assert False, "Expected HTTPException"
    except HTTPException as exc:
        assert exc.status_code == 404
        assert exc.detail == "Not found"


def test_analytics_route_uses_service(monkeypatch):
    payload = {
        "short_code": "abc",
        "total_clicks": 2,
        "timestamps": ["2026-05-11T12:00:00"],
    }
    monkeypatch.setattr(
        routes.analytics_service,
        "get_analytics",
        MagicMock(return_value=payload),
    )
    db = MagicMock()

    result = routes.analytics("abc", key=KEY, db=db)

    assert result == payload
    routes.analytics_service.get_analytics.assert_called_once_with(
        db, "abc", workspace_id=DEFAULT_WORKSPACE_ID
    )


def test_redis_health_success(monkeypatch):
    monkeypatch.setattr(
        routes.redis_client, "ping", MagicMock(return_value=True)
    )
    monkeypatch.setattr(
        routes.redis_client, "dbsize", MagicMock(return_value=4)
    )

    result = routes.redis_health()

    assert result == {"status": "ok", "redis": "reachable", "dbsize": 4}


def test_redis_health_failure(monkeypatch):
    monkeypatch.setattr(
        routes.redis_client, "ping", MagicMock(side_effect=RuntimeError("boom"))
    )

    try:
        routes.redis_health()
        assert False, "Expected HTTPException"
    except HTTPException as exc:
        assert exc.status_code == 503
        assert "Redis unavailable" in exc.detail


def test_public_health_never_queries_global_counts(monkeypatch):
    from fastapi import FastAPI
    from fastapi import Request

    db = MagicMock()
    monkeypatch.setattr(routes.redis_client, "ping", lambda: True)
    result = routes.health(Request({"type": "http", "app": FastAPI()}), db)
    assert set(result) == {"status", "db", "redis"}
    db.query.assert_not_called()
