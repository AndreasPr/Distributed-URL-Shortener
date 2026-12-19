import json
from pathlib import Path

import pytest

from scripts.generate_mcp_manifest import manifest
from scripts.generate_mcp_manifest import TARGET


def test_checked_in_manifest_matches_tools():
    assert (
        json.loads(TARGET.read_text()) == manifest()
    ), "Run .venv/bin/python scripts/generate_mcp_manifest.py"


@pytest.mark.parametrize(
    "value, message",
    [
        ("", "dictionary literal"),
        (" = dict()", "dictionary literal"),
        (" = {**more}", "explicit keys"),
        (' = {"tool": None}', "tuple entries"),
    ],
)
def test_manifest_requires_literal_registry(monkeypatch, value, message):
    monkeypatch.setattr(Path, "read_text", lambda self: "TOOLS: dict" + value)
    with pytest.raises(ValueError, match=message):
        manifest()
