"""Protect response serialization while documenting public endpoints."""

import argparse
import copy
import hashlib
import json

from fastapi.routing import APIRoute
import pytest

from app.main import app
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
    data = json.dumps(response_contract(), sort_keys=True).encode()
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
