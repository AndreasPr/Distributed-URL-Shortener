"""Self-reported attribution is not a trust or permission boundary."""

import ast
from pathlib import Path

import pytest
from starlette.datastructures import Headers

from app.api.principal import Principal
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.services.link_attribution import Attribution
from app.services.link_attribution import creation_attribution
from app.services.link_attribution import sanitize_agent_label


def principal(method):
    return Principal(
        workspace_id=DEFAULT_WORKSPACE_ID,
        role="owner",
        scopes=frozenset({"admin"}),
        auth_method=method,
        **(
            {"user_id": "00000000-0000-0000-0000-000000000011"}
            if method == "user"
            else {"api_key_id": 1}
        ),
    )


@pytest.mark.parametrize(
    "method,client,expected",
    [
        ("user", None, "human"),
        ("user", "mcp", "human"),
        ("api_key", None, "api"),
        ("api_key", "mcp", "agent"),
        ("api_key", "MCP", "api"),
        ("api_key", " mcp", "api"),
        ("api_key", "mcp ", "api"),
        ("api_key", "mcp2", "api"),
        ("api_key", "claude", "api"),
    ],
)
def test_attribution_rule(method, client, expected):
    headers = Headers(
        {
            "X-Relaymark-Agent-Label": "Local Agent",
            **({"X-Relaymark-Client": client} if client else {}),
        }
    )
    result = creation_attribution(principal(method), headers)
    assert result == Attribution(
        expected, "Local Agent" if expected == "agent" else None
    )


@pytest.mark.parametrize(
    "value",
    [
        "x\x00",
        "x\n",
        "\tx",
        "x\u202e",
        "x\u200b",
        "x" * 41,
        "x" * 10000,
        "<script>",
        "☃",
        "é",
        "e\u0301",
        "",
        "   ",
        None,
    ],
)
def test_bad_label_is_silently_dropped(value):
    assert sanitize_agent_label(value) is None
    assert creation_attribution(
        principal("api_key"),
        {"x-relaymark-client": "mcp", "x-relaymark-agent-label": value},
    ) == Attribution("agent")


def test_label_trim_and_allowed_alphabet():
    assert sanitize_agent_label(" Agent 1._:/- ") == "Agent 1._:/-"
    assert sanitize_agent_label("a" * 40) == "a" * 40


def test_creation_entry_points_use_single_helper():
    root = Path(__file__).resolve().parents[1]
    callers = set()
    for path in (root / "app").rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "URL"
            ):
                pytest.fail(
                    f"Direct model creation bypasses attribution: {path}"
                )
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "insert"
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "URL"
            ):
                assert (
                    str(path.relative_to(root))
                    == "app/repositories/url_repository.py"
                )
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"create_with_code", "shorten"}
            ):
                callers.add(str(path.relative_to(root)))
                assert "attribution" in {kw.arg for kw in node.keywords}, str(
                    path
                )
    assert callers == {
        "app/api/routes.py",
        "app/services/url_service.py",
        "app/services/bulk_links.py",
        "app/services/bio_pages.py",
    }
    for file in (
        "app/api/routes.py",
        "app/services/bulk_links.py",
        "app/services/bio_pages.py",
    ):
        assert any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "creation_attribution"
            for n in ast.walk(ast.parse((root / file).read_text()))
        )


@pytest.fixture
def client_and_principal(db_session, auth_key, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.auth import get_principal
    from app.api.routes import router
    from app.api.workspaces import router as workspaces
    from app.db.database import get_db
    from app.services import bio_pages

    key = auth_key[0]
    selected = [
        Principal(
            workspace_id=key.workspace_id,
            role="owner",
            scopes=frozenset({"admin"}),
            auth_method="api_key",
            api_key_id=key.id,
        )
    ]
    app = FastAPI()
    app.include_router(router)
    app.include_router(workspaces)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_principal] = lambda: selected[0]
    monkeypatch.setattr(bio_pages, "daily_views", lambda _: [])
    return TestClient(app), selected, key.created_by_user_id


@pytest.mark.parametrize(
    "method,client_header,expected",
    [
        ("user", None, "human"),
        ("user", "mcp", "human"),
        ("api_key", None, "api"),
        ("api_key", "mcp", "agent"),
    ],
)
@pytest.mark.parametrize("path", ["single", "bulk", "bio"])
def test_all_http_creation_paths(
    client_and_principal, db_session, method, client_header, expected, path
):
    from dataclasses import replace

    from app.models.url import URL

    client, selected, owner = client_and_principal
    if method == "user":
        selected[0] = replace(
            selected[0],
            auth_method="user",
            api_key_id=None,
            user_id=owner,
            email_verified=True,
        )
    headers = {
        "X-Relaymark-Agent-Label": "Sentinel agent",
        **({"X-Relaymark-Client": client_header} if client_header else {}),
    }
    body = {"long_url": "https://example.com/"}
    if path == "single":
        response = client.post("/shorten", json=body, headers=headers)
    elif path == "bulk":
        preview = client.post(
            "/urls/bulk/validate", json={"rows": [body]}, headers=headers
        )
        assert preview.status_code == 200
        assert db_session.query(URL).count() == 0
        response = client.post(
            "/urls/bulk", json={"rows": [body]}, headers=headers
        )
    else:
        response = client.put(
            f"/workspaces/{selected[0].workspace_id}/bio",
            json={
                "handle": "origin-page",
                "display_name": "Origin",
                "links": [{"title": "Example", **body}],
            },
            headers=headers,
        )
    assert response.status_code == 200, response.text
    row = db_session.query(URL).one()
    assert row.created_via == expected
    assert row.agent_label == (
        "Sentinel agent" if expected == "agent" else None
    )
    detail = client.get("/urls/" + row.short_code).json()
    assert (
        detail["created_via"] == expected
        and detail["agent_label"] == row.agent_label
    )
    if path == "single":
        assert response.json()["created_via"] == expected
    if path == "bulk":
        assert response.json()["rows"][0]["created_via"] == expected
    assert (
        client.patch(
            "/urls/" + row.short_code, json={"created_via": "agent"}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/urls/" + row.short_code, json={"agent_label": "change"}
        ).status_code
        == 422
    )
    for patch in ({"title": "Edited"}, {"archived": True}, {"archived": False}):
        assert (
            client.patch("/urls/" + row.short_code, json=patch).json()[
                "created_via"
            ]
            == expected
        )


def test_filtered_counts_tenancy_and_export(client_and_principal, db_session):
    from dataclasses import replace
    from uuid import uuid4

    from sqlalchemy import event

    from app.models.identity import Workspace
    from app.models.url import LinkTag
    from app.models.url import URL
    from app.services.data_rights import export_user

    client, selected, owner = client_and_principal
    workspace = selected[0].workspace_id
    other = str(uuid4())
    db_session.add(Workspace(id=other, name="Other", slug="other-origin"))
    db_session.flush()
    for space in (workspace, other):
        for via in ("human", "api", "agent", None):
            for i in range(2):
                row = URL(
                    short_code=f"{space[:4]}-{via}-{i}",
                    long_url="https://example.com",
                    title="Needle",
                    workspace_id=space,
                    created_via=via,
                    agent_label="Private agent" if via == "agent" else None,
                    created_by_user_id=owner if space == workspace else None,
                )
                db_session.add(row)
                db_session.flush()
                db_session.add(
                    LinkTag(url_id=row.id, workspace_id=space, tag="news")
                )
    from datetime import datetime

    db_session.add(
        URL(
            short_code="deleted-origin",
            long_url="https://example.com",
            workspace_id=workspace,
            created_via="api",
            deleted_at=datetime(2026, 1, 1),
        )
    )
    db_session.commit()
    for via in ("human", "api", "agent", "unknown"):
        rows = client.get(
            "/urls",
            params={
                "created_via": via,
                "status": "all",
                "q": "Needle",
                "tag": "news",
                "limit": 1,
                "offset": 1,
            },
        ).json()
        assert len(rows) == 1 and rows[0]["created_via"] == (
            None if via == "unknown" else via
        )
        assert rows[0]["short_code"].startswith(workspace[:4])
    assert client.get("/urls?created_via=robot").status_code == 422
    assert client.get(f"/workspaces/{other}/usage").status_code == 404
    statements = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_session.bind, "before_cursor_execute", record)
    try:
        counts = client.get(f"/workspaces/{workspace}/usage").json()[
            "attribution"
        ]
    finally:
        event.remove(db_session.bind, "before_cursor_execute", record)
    assert counts == {"human": 2, "api": 2, "agent": 2, "unknown": 2}
    assert len([s for s in statements if "GROUP BY urls.created_via" in s]) == 1
    exported = export_user(db_session, owner)["links"]
    assert len(exported) == 8 and all(
        row["workspace_id"] == workspace for row in exported
    )
    assert all(
        "created_via" in row and "agent_label" in row for row in exported
    )
    for auth_method in ("api_key", "user"):
        selected[0] = replace(
            selected[0],
            role="viewer",
            scopes=frozenset({"read"}),
            auth_method=auth_method,
            api_key_id=1 if auth_method == "api_key" else None,
            user_id=owner if auth_method == "user" else None,
        )
        assert client.get("/urls?created_via=agent").status_code == 200
        assert (
            client.get(f"/workspaces/{workspace}/usage").json()["attribution"]
            == counts
        )


def test_label_not_in_audit_errors_or_public_bio(
    client_and_principal, db_session, caplog
):
    from app.models.trust import AuditLog
    from app.services.bio_pages import public_view

    client, selected, _ = client_and_principal
    sentinel = "PRIVATE-SENTINEL-AGENT"
    response = client.put(
        f"/workspaces/{selected[0].workspace_id}/bio",
        headers={
            "X-Relaymark-Client": "mcp",
            "X-Relaymark-Agent-Label": sentinel,
        },
        json={
            "handle": "safe-origin",
            "display_name": "Origin",
            "published": True,
            "links": [{"title": "Example", "long_url": "https://example.com"}],
        },
    )
    assert response.status_code == 200
    assert sentinel not in str(public_view(db_session, "safe-origin"))
    assert sentinel not in str(
        [vars(row) for row in db_session.query(AuditLog)]
    )
    invalid = client.post(
        "/shorten",
        headers={
            "X-Relaymark-Client": "mcp",
            "X-Relaymark-Agent-Label": sentinel,
        },
        json={"long_url": "bad"},
    )
    assert invalid.status_code == 422 and sentinel not in invalid.text
    from prometheus_client import generate_latest

    assert sentinel not in generate_latest().decode()
    assert sentinel not in caplog.text


@pytest.mark.parametrize(
    "label", ["<script>", "x" * 10000, "bad\tlabel", " " * 5]
)
def test_bad_label_does_not_fail_http_creation(client_and_principal, label):
    client, _, _ = client_and_principal
    response = client.post(
        "/shorten",
        json={"long_url": "https://example.com"},
        headers={"X-Relaymark-Client": "mcp", "X-Relaymark-Agent-Label": label},
    )
    assert response.status_code == 200
    assert response.json()["created_via"] == "agent"
    assert response.json()["agent_label"] is None
