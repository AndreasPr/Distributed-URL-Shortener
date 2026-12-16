"""Real PostgreSQL atomic bulk transaction with production\
 repository inserts."""

import pytest

pytestmark = pytest.mark.integration


def test_bulk_atomic_postgres(stack, monkeypatch):
    from app.models.trust import AuditLog
    from app.models.trust import DailyCreation
    from app.models.url import LinkTag
    from app.models.url import URL
    from app.models.url_verdict import AbuseOutbox
    from app.services import bulk_links

    def counts():
        with stack.db() as db:
            return [
                db.query(model).count()
                for model in [
                    URL,
                    LinkTag,
                    AbuseOutbox,
                    DailyCreation,
                    AuditLog,
                ]
            ]

    before = counts()
    body = {
        "rows": [
            {
                "long_url": "https://example.com/",
                "alias": "bulk-one",
                "tags": ["news"],
            },
            {"long_url": "https://example.com/", "alias": "bulk-two"},
        ]
    }
    assert (
        stack.client.post("/urls/bulk/validate", json=body).status_code == 200
    )
    assert counts() == before
    original = bulk_links.enqueue_created

    def fail(db, code, **kwargs):
        original(db, code, **kwargs)
        if code == "bulk-two":
            raise RuntimeError("injected")

    monkeypatch.setattr(bulk_links, "enqueue_created", fail)
    assert stack.client.post("/urls/bulk", json=body).status_code == 503
    assert counts() == before
    monkeypatch.setattr(bulk_links, "enqueue_created", original)
    response = stack.client.post("/urls/bulk", json=body)
    assert response.status_code == 200, response.text
    for code in ["bulk-one", "bulk-two"]:
        assert stack.client.get("/urls/" + code).status_code == 200
