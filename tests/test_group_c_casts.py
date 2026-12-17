"""Exercise the opt-in cast exception independently of Git state."""

import argparse

import pytest

from scripts.verify_ast_equal import annotation_imports
from scripts.verify_ast_equal import tree

BASE = b"def read(value):\n    return value\n"


def matches(source: str, enabled: bool = True) -> bool:
    options = argparse.Namespace(
        allow_typing_cast=enabled,
        allow_annotation_imports=False,
        allow_response_model_none=False,
        ignore_annotations=False,
        ignore_docstrings=False,
        normalize_imports=False,
    )
    after = source.encode()
    assert tree(BASE, options) != tree(after, options)
    return annotation_imports(BASE, after, "example.py", options)


def test_cast_requires_opt_in():
    source = "from typing import cast\ndef read(value): return cast(int, value)"
    assert matches(source)
    assert not matches(source, False)


@pytest.mark.parametrize(
    "expression",
    [
        "cast(int, other)",
        "cast(int, value + 1)",
        "cast(value, value)",
        "cast(factory(), value)",
        "cast(1, value)",
        "cast(list[factory()], value)",
        "cast(int, value, value)",
        "cast(int, value) + 1",
        "cast(int, value)\nother = True",
        "value",
    ],
)
def test_reject_other_changes(expression):
    assert not matches(
        f"from typing import cast\ndef read(value): return {expression}"
    )


def test_requires_typing_import():
    assert not matches("def read(value): return cast(int, value)")
    assert not matches(
        "from other import cast\ndef read(value): return cast(int, value)"
    )
