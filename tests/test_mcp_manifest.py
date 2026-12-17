import json

from scripts.generate_mcp_manifest import manifest
from scripts.generate_mcp_manifest import TARGET


def test_checked_in_manifest_matches_tools():
    assert (
        json.loads(TARGET.read_text()) == manifest()
    ), "Run .venv/bin/python scripts/generate_mcp_manifest.py"
