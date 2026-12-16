"""Generate public tool metadata without importing settings or\
 executing MCP code."""

import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "frontend/lib/mcp-manifest.json"


def manifest():
    module = ast.parse((ROOT / "mcp-server/mcp_server/app.py").read_text())
    declaration = next(
        n
        for n in module.body
        if isinstance(n, ast.AnnAssign)
        and isinstance(n.target, ast.Name)
        and n.target.id == "TOOLS"
    )
    tools = []
    for key, value in zip(declaration.value.keys, declaration.value.values):
        name = ast.literal_eval(key)
        description, writes, source = [
            ast.literal_eval(n) for n in value.elts[1:]
        ]
        scope = re.search(
            r"Requires (?:API )?(read|write|admin) scope", description
        )
        if source == "api" and scope is None:
            raise ValueError(f"Missing documented required scope for {name}")
        tools.append(
            {
                "name": name,
                "description": description,
                "required_scope": scope.group(1) if scope else "none",
                "writes": writes,
            }
        )
    return tools


if __name__ == "__main__":
    TARGET.write_text(json.dumps(manifest(), indent=2) + "\n")
