"""Check that each best-effort failure has a bounded, private signal."""

from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY
import pytest
from starlette.responses import RedirectResponse

from app.middleware import rate_limiter
from app.observability import metrics
from app.services import activity_signals
from app.services import bio_pages
from app.services import usage


def counters():
    return {
        (s.name, tuple(sorted(s.labels.items()))): s.value
        for metric in REGISTRY.collect()
        if metric.type == "counter"
        for s in metric.samples
        if s.name.endswith("_total") and not s.name.startswith("python_gc_")
    }


def test_suppression_contract():
    family = next(
        m for m in REGISTRY.collect() if m.name == "suppressed_errors"
    )
    assert family.type == "counter"
    assert family.documentation == (
        "Best-effort operations that failed without interrupting a request"
    )
    assert family.samples
    assert sorted(
        s.labels["site"]
        for s in family.samples
        if s.name == "suppressed_errors_total"
    ) == ["activity_signals", "bio_views", "redirect_limits", "redis_usage"]
    assert all(set(s.labels) == {"site"} for s in family.samples)


@pytest.mark.parametrize(
    "site", ["activity_signals", "bio_views", "redirect_limits", "redis_usage"]
)
def test_best_effort_failure(site, monkeypatch, db_session, caplog):
    failure = Mock(side_effect=RuntimeError("private-sentinel"))
    child = getattr(metrics, site + "_errors")
    before = child._value.get()
    if site == "redirect_limits":
        monkeypatch.setattr(rate_limiter.settings, "APP_ROLE", "api")
        monkeypatch.setattr(
            rate_limiter.settings, "CLIENT_IP_MODE", "trusted_proxies"
        )
        monkeypatch.setattr(rate_limiter, "check_bucket", failure)
        app = FastAPI()
        app.middleware("http")(rate_limiter.rate_limit_middleware)

        @app.get("/{code}")
        def redirect(code: str):
            return RedirectResponse("/destination")

        response = TestClient(app).get("/abc", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/destination"
        assert response.content == b""
    elif site == "activity_signals":
        monkeypatch.setattr(activity_signals.cache, "read_cache", failure)
        assert activity_signals.record_rejection("abc") is None
    elif site == "bio_views":
        monkeypatch.setattr(
            bio_pages.cache.redis_client, "pipeline", failure, raising=False
        )
        assert bio_pages.count_view("sample") is None
    else:
        monkeypatch.setattr(usage, "read_cache", failure)
        result = usage.usage_snapshot(db_session)
        assert result["redis_commands_per_second_estimate"] is None
        assert "private-sentinel" not in str(result)
    failure.assert_called_once()
    assert child._value.get() == before + 1
    assert "private-sentinel" not in caplog.text


def test_rejection_signal_only_changes_its_own_counter(monkeypatch, caplog):
    monkeypatch.setattr(
        activity_signals.cache,
        "read_cache",
        Mock(side_effect=RuntimeError("private-sentinel")),
    )
    before = counters()
    caplog.clear()
    caplog.set_level("DEBUG")
    activity_signals.record_rejection("abc")
    before[("suppressed_errors_total", (("site", "activity_signals"),))] += 1
    assert counters() == before
    assert not caplog.records
