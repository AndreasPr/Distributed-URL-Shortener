import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.link_attribution import Attribution
from app.services.url_service import URLService
import app.services.url_service as url_service_module


@pytest.fixture(autouse=True)
def fake_cache_eviction(monkeypatch):
    monkeypatch.setattr(url_service_module, "delete_cache", MagicMock())


def test_shorten_creates_code_and_commits(monkeypatch):
    service = URLService()
    fake_repo = MagicMock()
    fake_repo.get_public_lifecycle.return_value = (None, None, None, False)
    fake_repo.create_with_code.return_value = "cb"
    service.repo = fake_repo
    db = MagicMock()

    code = service.shorten(db, "https://example.com")

    assert code == "cb"
    fake_repo.create_with_code.assert_called_once_with(
        db,
        "https://example.com",
        None,
        None,
        created_by=None,
        workspace_id="00000000-0000-0000-0000-000000000001",
        created_by_user_id=None,
        attribution=Attribution(),
    )
    db.commit.assert_called_once()


def test_resolve_returns_cached_value_and_records_click(monkeypatch):
    service = URLService()
    fake_repo = MagicMock()
    fake_repo.get_public_lifecycle.return_value = (None, None, None, False)
    service.repo = fake_repo
    fake_repo.get_public_by_code.return_value = SimpleNamespace(
        deleted_at=None,
        expires_at=None,
        archived_at=None,
        long_url="https://cached.example.com",
    )
    publish_mock = MagicMock()
    monkeypatch.setattr(url_service_module, "publish_click_event", publish_mock)
    monkeypatch.setattr(
        url_service_module,
        "get_cache",
        lambda code: "https://cached.example.com",
    )
    db = MagicMock()

    result = service.resolve(db, "abc")

    assert result == "https://cached.example.com"
    fake_repo.get_public_by_code.assert_called_once_with(db, "abc")
    publish_mock.assert_called_once_with("abc")
    db.commit.assert_not_called()


def test_resolve_caches_database_value_on_miss(monkeypatch):
    service = URLService()
    fake_repo = MagicMock()
    fake_repo.get_public_lifecycle.return_value = (None, None, None, False)
    fake_repo.get_public_by_code.return_value = SimpleNamespace(
        deleted_at=None,
        expires_at=None,
        archived_at=None,
        long_url="https://example.com",
    )
    service.repo = fake_repo
    publish_mock = MagicMock()
    monkeypatch.setattr(url_service_module, "publish_click_event", publish_mock)
    set_cache_mock = MagicMock()
    monkeypatch.setattr(url_service_module, "get_cache", lambda code: None)
    monkeypatch.setattr(url_service_module, "set_cache", set_cache_mock)
    db = MagicMock()

    result = service.resolve(db, "abc")

    assert result == "https://example.com"
    set_cache_mock.assert_called_once()
    assert (
        json.loads(set_cache_mock.call_args.args[1])["url"]
        == "https://example.com"
    )
    assert set_cache_mock.call_args.kwargs["ttl"] == service.CACHE_TTL
    assert set_cache_mock.call_args.kwargs["lock_token"]
    publish_mock.assert_called_once_with("abc")
    db.commit.assert_not_called()


def test_resolve_returns_none_when_code_missing(monkeypatch):
    service = URLService()
    fake_repo = MagicMock()
    fake_repo.get_public_lifecycle.return_value = (None, None, None, False)
    fake_repo.get_public_by_code.return_value = None
    service.repo = fake_repo
    publish_mock = MagicMock()
    monkeypatch.setattr(url_service_module, "publish_click_event", publish_mock)
    set_cache_mock = MagicMock()
    monkeypatch.setattr(url_service_module, "get_cache", lambda code: None)
    monkeypatch.setattr(url_service_module, "set_cache", set_cache_mock)
    db = MagicMock()

    result = service.resolve(db, "missing")

    assert result is None
    assert json.loads(set_cache_mock.call_args.args[1])["kind"] == "missing"
    assert set_cache_mock.call_args.kwargs["ttl"] == 30
    publish_mock.assert_not_called()
    db.commit.assert_not_called()


def test_password_insert_missing_row_stops_before_publish(monkeypatch):
    service = URLService()
    service.repo = MagicMock()
    service.repo.get_for_edit.return_value = None
    db = MagicMock()
    enqueue = MagicMock()
    monkeypatch.setattr(url_service_module, "enqueue_created", enqueue)
    monkeypatch.setattr(
        "app.services.link_passwords.require_enabled", lambda: None
    )
    monkeypatch.setattr(
        "app.services.link_passwords.hash_password", lambda _: b"x"
    )
    with pytest.raises(RuntimeError, match="link missing after insertion"):
        service.shorten(db, "https://example.test", password="example")
    service.repo.create_with_code.assert_called_once()
    db.commit.assert_not_called()
    enqueue.assert_not_called()
