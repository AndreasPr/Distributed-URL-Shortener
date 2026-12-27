"""Protect response serialization while documenting public endpoints."""

import argparse
import copy
import hashlib
import json

from fastapi.routing import APIRoute
import pytest

from app.main import app
from scripts import openapi_diff
from scripts.openapi_diff import compare
from scripts.openapi_diff import compare_operations
from scripts.verify_ast_equal import annotation_imports


def response_contract():
    spec = app.openapi()
    result = {}
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        cls = getattr(route.response_class, "value", route.response_class)
        for method in route.methods:
            operation = spec["paths"].get(route.path, {}).get(method.lower())
            result[f"{method} {route.path}"] = {
                "model": repr(route.response_model),
                "field": repr(route.response_field),
                "class": repr(cls),
                "status": route.status_code,
                "settings": {
                    k: v
                    for k, v in vars(route).items()
                    if k.startswith("response_model_")
                },
                "responses": operation["responses"] if operation else None,
            }
    return result


def test_response_contract():
    # Baseline from master 4b71939. Review field-level changes before updating.
    # Preserve the original pin and review billing responses independently.
    contract = response_contract()
    summary = app.openapi()["components"]["schemas"]["BillingSummary"]
    assert summary["properties"]["checkout_paused"] == {
        "type": "boolean",
        "title": "Checkout Paused",
        "default": False,
    }
    assert "checkout_paused" not in summary["required"]
    # Owner sync consumes slot six without changing earlier contracts.
    sync = contract.pop("POST /workspaces/{workspace_id}/billing/sync")
    assert hashlib.sha256(
        json.dumps(sync, sort_keys=True).encode()
    ).hexdigest() == (
        "4b33fb9748349c061cde74e679911ac2d971f6a4a232a34153993a68d99e386c"
    )
    # Pin the fifth billing route separately to preserve both prior hashes.
    delivery = contract.pop("POST /webhooks/stripe")
    digest = hashlib.sha256(json.dumps(delivery, sort_keys=True).encode())
    assert digest.hexdigest() == (
        "977dc055b270c5da31242c3e9386c7143511bcb59e68a7777cde54bf32b94f47"
    )
    added = {
        m.upper() + " " + path: contract.pop(m.upper() + " " + path)
        for path, m in openapi_diff.BILLING_PATHS.items()
    }
    payload = json.dumps(added, sort_keys=True).encode()
    assert hashlib.sha256(payload).hexdigest() == (
        "e4d75f50e6e7380cc3dc104180eb71603327120f215328eb0affb6e52a489a21"
    )
    data = json.dumps(contract, sort_keys=True).encode()
    assert hashlib.sha256(data).hexdigest() == (
        "f1111068e7d58926dff5b9e7d44d6b94d8b5dda8c8d48ca03f4de6831f59facd"
    )


@pytest.fixture
def document():
    return {
        "paths": {
            "/x": {
                "get": {
                    "summary": "Read",
                    "operationId": "read",
                    "parameters": [],
                    "requestBody": {},
                    "responses": {"200": {"description": "OK"}},
                }
            }
        },
        "components": {
            "schemas": {"X": {"properties": {"id": {"type": "string"}}}}
        },
    }


@pytest.mark.parametrize("original", [None, "Previous"])
def test_opt_in(document, original):
    if original:
        document["paths"]["/x"]["get"]["description"] = original
    after = copy.deepcopy(document)
    after["paths"]["/x"]["get"]["description"] = "New"
    with pytest.raises(ValueError):
        compare(document, after)
    assert compare_operations(document, after) == ([], ["GET /x"])
    with pytest.raises(ValueError):
        compare_operations(after, {**document, "paths": {"/x": {"get": {}}}})


@pytest.mark.parametrize(
    "field",
    [
        "summary",
        "operationId",
        "responses",
        "parameters",
        "requestBody",
        "security",
        "deprecated",
        "tags",
        "servers",
        "response text",
        "property",
        "add path",
        "remove path",
        "add method",
        "remove method",
        "add schema",
        "remove schema",
        "field order",
        "remove description",
    ],
)
def test_reject_contract_drift(document, field):
    document["paths"]["/x"]["get"]["description"] = "Original"
    after = copy.deepcopy(document)
    item = after["paths"]["/x"]
    op = item["get"]
    op["description"] = "New"
    schemas = after["components"]["schemas"]
    if field == "response text":
        op["responses"]["200"]["description"] = "Changed"
    elif field == "property":
        schemas["X"]["properties"]["id"]["type"] = "integer"
    elif field == "add path":
        after["paths"]["/y"] = {}
    elif field == "remove path":
        del after["paths"]["/x"]
    elif field == "add method":
        item["post"] = {}
    elif field == "remove method":
        del item["get"]
    elif field == "add schema":
        schemas["Y"] = {}
    elif field == "remove schema":
        del schemas["X"]
    elif field == "field order":
        op["summary"] = op.pop("summary")
    elif field == "remove description":
        del op["description"]
    else:
        op[field] = "changed"
    with pytest.raises(ValueError):
        compare_operations(document, after)


@pytest.mark.parametrize(
    "decorator,keyword,allowed",
    [
        ("router.get", "response_model=None", True),
        ("router.post", "response_model=str", False),
        ("router.patch", "response_model=None, status_code=202", False),
        ("other.get", "response_model=None", False),
        ("router.delete", "response_model_exclude_none=True", False),
    ],
)
def test_decorator_exception(decorator, keyword, allowed):
    options = argparse.Namespace(
        allow_response_model_none=True,
        ignore_annotations=True,
        ignore_docstrings=True,
        allow_annotation_imports=False,
        normalize_imports=False,
    )
    source = f"@{decorator}('/x')\ndef read(): pass".encode()
    after = source.replace(b"'/x'", f"'/x', {keyword}".encode())
    assert annotation_imports(source, after, "example", options) is allowed


def test_billing_only_additions():
    after = copy.deepcopy(app.openapi())
    before = copy.deepcopy(after)
    for path in openapi_diff.BILLING_PATHS:
        del before["paths"][path]
    for name in openapi_diff.BILLING_MODELS:
        del before["components"]["schemas"][name]
    openapi_diff.compare_billing(before, after)
    for change in ("extra", "schema", "existing"):
        altered = copy.deepcopy(after)
        if change == "extra":
            altered["paths"]["/extra"] = {}
        elif change == "schema":
            altered["components"]["schemas"]["Invoice"] = {}
        else:
            altered["info"]["title"] = "changed"
        with pytest.raises(ValueError):
            openapi_diff.compare_billing(before, altered)


def test_webhook_contract():
    before = copy.deepcopy(app.openapi())
    del before["paths"]["/webhooks/stripe"]
    after = copy.deepcopy(app.openapi())
    openapi_diff.compare_webhook(before, after)
    after["paths"]["/webhooks/stripe"]["post"]["security"] = []
    with pytest.raises(ValueError):
        openapi_diff.compare_webhook(before, after)


def test_sync_contract():
    before = copy.deepcopy(app.openapi())
    path = "/workspaces/{workspace_id}/billing/sync"
    del before["paths"][path]
    after = copy.deepcopy(app.openapi())
    openapi_diff.compare_sync(before, after)
    op = after["paths"][path]["post"]
    assert "requestBody" not in op
    assert (
        op["responses"]
        == after["paths"][path.removesuffix("sync") + "summary"]["get"][
            "responses"
        ]
    )
    op["security"] = []
    with pytest.raises(ValueError):
        openapi_diff.compare_sync(before, after)
