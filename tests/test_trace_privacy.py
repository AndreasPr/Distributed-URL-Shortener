from types import SimpleNamespace
from unittest.mock import Mock

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
import pytest

import app.services.url_service as module


@pytest.mark.parametrize("cached", [False, True])
def test_url_spans_only_include_origin(monkeypatch, cached):
    monkeypatch.setattr(
        "app.services.trust.destination_denied", lambda *args: False
    )
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(module, "tracer", provider.get_tracer("privacy-test"))
    destination = (
        "https://user:password@example.com/private/path?token=secret#fragment"
    )
    monkeypatch.setattr(
        module, "get_cache", lambda _: destination if cached else None
    )
    monkeypatch.setattr(module, "set_cache", Mock())
    monkeypatch.setattr(module, "publish_click_event", Mock())
    service = module.URLService()
    service.repo = Mock()
    service.repo.get_public_lifecycle.return_value = (None, None, None, False)
    service.repo.create_with_code.return_value = "abc"
    service.repo.get_public_by_code.return_value = SimpleNamespace(
        deleted_at=None, expires_at=None, archived_at=None, long_url=destination
    )
    try:
        assert service.shorten(Mock(), destination) == "abc"
        assert service.resolve(Mock(), "abc") == destination
        spans = exporter.get_finished_spans()
        for span in spans:
            for value in (span.attributes or {}).values():
                assert not any(
                    secret in str(value)
                    for secret in [
                        "password",
                        "private",
                        "token",
                        "secret",
                        "fragment",
                        "user:",
                    ]
                )
        for name in ("url.shorten", "url.resolve"):
            attrs = next(s.attributes for s in spans if s.name == name)
            assert {k: v for k, v in attrs.items() if k.startswith("url.")} == {
                "url.scheme": "https",
                "url.host": "example.com",
            }
    finally:
        provider.shutdown()


def test_auto_instrumented_redis_does_not_export_cached_url(monkeypatch):
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    import redis

    from app.observability.tracing import _redact_redis_arguments

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(redis.Redis, "execute_command", lambda *a, **kw: True)
    instrumentor = RedisInstrumentor()
    instrumentor.instrument(
        tracer_provider=provider, request_hook=_redact_redis_arguments
    )
    try:
        redis.Redis().set("abc", "https://example.com/private?token=secret")
        spans = exporter.get_finished_spans()
        assert len(spans) == 1
        assert spans[0].attributes["db.statement"] == "[arguments redacted]"
        assert "private" not in str(spans[0].attributes)
        assert "secret" not in str(spans[0].attributes)
    finally:
        instrumentor.uninstrument()
        provider.shutdown()


def test_auto_instrumented_http_does_not_export_path_or_query(monkeypatch):
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    import requests

    from app.observability.tracing import _redact_http_url

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    response = requests.Response()
    response.status_code = 200
    monkeypatch.setattr(requests.Session, "send", lambda *a, **kw: response)
    instrumentor = RequestsInstrumentor()
    instrumentor.instrument(
        tracer_provider=provider, request_hook=_redact_http_url
    )
    try:
        requests.get("https://user:password@example.com/private?token=secret")
        spans = exporter.get_finished_spans()
        assert len(spans) == 1
        attrs = spans[0].attributes
        assert attrs["http.url"] == "[redacted]"
        assert attrs["url.scheme"] == "https"
        assert attrs["url.host"] == "example.com"
        assert not any(
            s in str(attrs) for s in ["password", "private", "token", "secret"]
        )
    finally:
        instrumentor.uninstrument()
        provider.shutdown()


def test_privacy_hooks_redact_instrumentation_attributes():
    from requests import Request

    from app.observability.tracing import _redact_http_url
    from app.observability.tracing import _redact_redis_arguments

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("hooks")
    destination = "https://user:password@example.com/private?token=secret"
    try:
        with tracer.start_as_current_span("redis") as span:
            span.set_attribute("db.statement", "SET abc " + destination)
            _redact_redis_arguments(span, None, ("SET", "abc", destination), {})
        with tracer.start_as_current_span("http") as span:
            span.set_attribute("http.url", destination)
            _redact_http_url(span, Request("GET", destination).prepare())
        spans = exporter.get_finished_spans()
        assert spans[0].attributes["db.statement"] == "[arguments redacted]"
        assert dict(spans[1].attributes) == {
            "http.url": "[redacted]",
            "url.scheme": "https",
            "url.host": "example.com",
        }
    finally:
        provider.shutdown()


@pytest.mark.parametrize("commit", [False, True])
def test_bulk_does_not_export_cells(db_session, caplog, monkeypatch, commit):
    from datetime import timedelta
    from uuid import uuid4

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.routes import router
    from app.db.database import get_db
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.models.identity import User
    from app.models.identity import WorkspaceMember
    from app.models.trust import AuditLog
    from app.observability.privacy import PrivacySpanProcessor
    from app.services.api_keys import utcnow

    user = User(
        id=str(uuid4()),
        email="fixture@example.test",
        email_verified=True,
        created_at=utcnow() - timedelta(days=2),
    )
    db_session.add(user)
    db_session.add(
        WorkspaceMember(
            user_id=user.id, workspace_id=DEFAULT_WORKSPACE_ID, role="owner"
        )
    )
    db_session.commit()
    monkeypatch.setattr("app.services.bulk_links.delete_cache", lambda *a: None)
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    principal = Principal(
        DEFAULT_WORKSPACE_ID,
        "owner",
        frozenset(),
        "user",
        user_id=user.id,
        email_verified=True,
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: principal
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    try:
        response = TestClient(app).post(
            "/urls/bulk" + ("" if commit else "/validate"),
            json={
                "rows": [
                    {
                        "long_url": "https://example.com/private?token=secret",
                        "alias": "private-alias",
                        "title": "private-title",
                    }
                ]
            },
        )
        assert response.status_code == 200
        assert exporter.get_finished_spans()
        output = (
            str([dict(s.attributes) for s in exporter.get_finished_spans()])
            + caplog.text
        )
        output += str(
            [
                (a.action, a.target, a.details)
                for a in db_session.query(AuditLog)
            ]
        )
        for secret in [
            "private-alias",
            "private-title",
            "token=secret",
            "/private",
        ]:
            assert secret not in output
    finally:
        provider.shutdown()


# Keep the directive on the import line for Flake8 after Black and isort.
# Reuse the real route fixture; counters are isolated and no live Redis is used.
from test_link_passwords import counters as counters  # noqa: F401,E402
from test_link_passwords import protected_client as protected_client  # noqa: F401,E402,E501  # fmt: skip


def test_password_routes_never_export_secret(
    protected_client, db_session, monkeypatch, caplog  # noqa: F811 - fixture
):
    from prometheus_client import generate_latest
    from test_link_passwords import PASSWORD

    from app.models.url import URL
    from app.observability.privacy import PrivacySpanProcessor
    from app.services import link_passwords as passwords

    client, user, identity, click = protected_client
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    monkeypatch.setattr(module, "tracer", provider.get_tracer("password-test"))
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    FastAPIInstrumentor.instrument_app(client.app, tracer_provider=provider)
    try:
        result = client.post(
            "/shorten",
            json={"long_url": "https://example.com/", "password": PASSWORD},
        )
        assert result.status_code == 200
        code = result.json()["short_code"]
        encoded = (
            db_session.query(URL).filter_by(short_code=code).one().password_hash
        )
        response = client.post("/unlock/" + code, json={"password": PASSWORD})
        assert response.status_code == 200
        spans = exporter.get_finished_spans()
        assert spans
        assert any(
            (span.attributes or {}).get("http.route") == "/unlock/{code}"
            for span in spans
        )
        outputs = (
            str([(s.name, dict(s.attributes or {}), s.events) for s in spans])
            + caplog.text
            + generate_latest().decode()
            + response.text
        )
        for secret in [PASSWORD, encoded]:
            assert secret not in outputs
        labels = {
            sample.labels["result"]
            for metric in passwords.unlock_attempts.collect()
            for sample in metric.samples
        }
        assert labels <= {
            "success",
            "wrong",
            "missing",
            "expired",
            "blocked",
            "limited",
            "unavailable",
        }
    finally:
        provider.shutdown()


def test_flag_routes_never_export_reason_or_actor(
    db_session, monkeypatch, caplog
):
    from uuid import uuid4

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.routes import router
    from app.db.database import get_db
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.observability.privacy import PrivacySpanProcessor
    from app.services import feature_flags as flags

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    app = FastAPI()
    app.include_router(router)
    actor, reason = (
        str(uuid4()),
        "Sensitive incident narrative actor@example.test",
    )
    principal = Principal(
        DEFAULT_WORKSPACE_ID,
        "owner",
        frozenset(),
        "user",
        user_id=actor,
        email_verified=True,
        platform_admin=True,
    )
    app.dependency_overrides[get_principal] = lambda: principal
    app.dependency_overrides[get_db] = lambda: db_session
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    monkeypatch.setattr(flags, "snapshot", flags.Snapshot(lambda: {}))
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    instrumentor = SQLAlchemyInstrumentor()
    instrumentor.instrument(
        engine=db_session.get_bind(), tracer_provider=provider
    )
    try:
        with TestClient(app) as client:
            assert (
                client.patch(
                    "/admin/flags/llm",
                    json={"enabled": False, "reason": reason},
                ).status_code
                == 200
            )
            assert client.get("/admin/flags").status_code == 200
            assert reason not in client.get("/status").text
        spans = exporter.get_finished_spans()
        assert any(
            s.attributes.get("http.route") == "/admin/flags/{name}"
            for s in spans
        )
        assert any(
            s.attributes.get("http.route") == "/admin/flags" for s in spans
        )
        exported = (
            str([(s.attributes, s.events, s.status.description) for s in spans])
            + caplog.text
        )
        assert (
            reason not in exported
            and actor not in exported
            and "actor@example.test" not in exported
        )
        from prometheus_client import generate_latest

        metrics = generate_latest().decode()
        assert reason not in metrics and actor not in metrics
    finally:
        FastAPIInstrumentor.uninstrument_app(app)
        instrumentor.uninstrument()
        provider.shutdown()


def test_bio_routes_redact_presentation_and_destinations(
    db_session, monkeypatch, caplog
):
    from uuid import uuid4

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from sqlalchemy import select

    from app.api.auth import get_principal
    from app.api.principal import Principal
    from app.api.routes import router as public
    from app.api.workspaces import router as private
    from app.db.database import get_db
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.models.identity import User
    from app.models.identity import WorkspaceMember
    from app.models.trust import AuditLog
    from app.observability.privacy import PrivacySpanProcessor
    from app.services import bio_pages

    actor = str(uuid4())
    db_session.add(
        User(id=actor, email="bio-trace@example.test", email_verified=True)
    )
    db_session.add(
        WorkspaceMember(
            workspace_id=DEFAULT_WORKSPACE_ID, user_id=actor, role="owner"
        )
    )
    db_session.commit()
    principal = Principal(
        DEFAULT_WORKSPACE_ID,
        "owner",
        frozenset(),
        "user",
        user_id=actor,
        email_verified=True,
    )
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    app = FastAPI()
    app.include_router(private)
    app.include_router(public)
    app.dependency_overrides[get_principal] = lambda: principal
    app.dependency_overrides[get_db] = lambda: db_session
    monkeypatch.setattr("app.api.auth.limit_write", lambda *a: None)
    monkeypatch.setattr(bio_pages, "daily_views", lambda _: [])
    monkeypatch.setattr(bio_pages, "count_view", lambda _: None)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    instrumentor = SQLAlchemyInstrumentor()
    instrumentor.instrument(
        engine=db_session.get_bind(), tracer_provider=provider
    )
    try:
        with TestClient(app) as client:
            url = f"/workspaces/{DEFAULT_WORKSPACE_ID}/bio"
            data = {
                "handle": "trace-profile",
                "display_name": "SentinelName",
                "bio": "SentinelBiography",
                "published": True,
                "links": [
                    {
                        "title": "SentinelTitle",
                        "long_url": "https://example.com/SentinelDestination",
                    }
                ],
            }
            assert client.put(url, json=data).status_code == 200
            assert client.get("/bio/trace-profile").status_code == 200
            bad = client.put(
                url,
                json={
                    **data,
                    "display_name": "https://example.com/SentinelRejected",
                },
            )
            assert bad.status_code == 422 and "SentinelRejected" not in bad.text
        spans = exporter.get_finished_spans()
        assert {"/workspaces/{workspace_id}/bio", "/bio/{handle}"} <= {
            s.attributes.get("http.route") for s in spans
        }
        from prometheus_client import generate_latest

        evidence = (
            str(
                [
                    (s.name, s.attributes, s.events, s.status.description)
                    for s in spans
                ]
            )
            + caplog.text
            + generate_latest().decode()
            + str([a.details for a in db_session.scalars(select(AuditLog))])
        )
        for text in [
            "SentinelName",
            "SentinelBiography",
            "SentinelTitle",
            "SentinelDestination",
            "SentinelRejected",
        ]:
            assert text not in evidence
    finally:
        FastAPIInstrumentor.uninstrument_app(app)
        instrumentor.uninstrument()
        provider.shutdown()


def test_agent_label_never_exported_in_spans(monkeypatch):
    from app.observability.privacy import PrivacySpanProcessor
    from app.services.link_attribution import Attribution

    sentinel = "PRIVATE-SENTINEL-AGENT"
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    monkeypatch.setattr(
        module, "tracer", provider.get_tracer("attribution-test")
    )
    service = module.URLService()
    service.repo = Mock()
    service.repo.create_with_code.return_value = "fixture"
    monkeypatch.setattr(module, "enqueue_created", Mock())
    monkeypatch.setattr(module, "delete_cache", Mock())
    try:
        service.shorten(
            Mock(),
            "https://example.com",
            attribution=Attribution("agent", sentinel),
        )
        with provider.get_tracer("headers").start_as_current_span(
            "request"
        ) as span:
            span.set_attribute(
                "http.request.header.x_relaymark_agent_label", sentinel
            )
            span.set_attribute("db.statement", sentinel)
        spans = exporter.get_finished_spans()
        assert spans
        assert all(sentinel not in s.to_json() for s in spans)
    finally:
        provider.shutdown()


def test_anonymous_span_no_destination_or_token(
    monkeypatch, caplog, db_session
):
    from prometheus_client import generate_latest

    from app.api import routes
    from app.observability.privacy import PrivacySpanProcessor
    from app.services import anonymous

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        PrivacySpanProcessor(SimpleSpanProcessor(exporter))
    )
    monkeypatch.setattr(module, "tracer", provider.get_tracer("anonymous"))
    monkeypatch.setattr(anonymous, "reserve", Mock())
    monkeypatch.setattr(anonymous, "verify_captcha", Mock())
    try:
        payload = anonymous.Input(
            long_url="https://sentinel-host.example.org/sentinel-path",
            turnstile_token="sentinel-token",
        )
        result = routes.anonymous_create(payload, db_session)
        spans = exporter.get_finished_spans()
        assert spans
        evidence = (
            str(result)
            + caplog.text
            + generate_latest().decode()
            + str([s.to_json() for s in spans])
        )
        for key in ("sentinel-host", "sentinel-path", "sentinel-token"):
            assert key not in evidence
    finally:
        provider.shutdown()
