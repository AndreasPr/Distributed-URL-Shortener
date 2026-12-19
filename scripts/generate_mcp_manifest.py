"""Extract public MCP metadata without executing the server.

Developers regenerate the frontend manifest from the literal tool registry.
This script overwrites the tracked JSON when run directly. It does not load
private settings or invoke tools.
"""

import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "frontend/lib/mcp-manifest.json"


def manifest() -> list[dict[str, str | bool]]:
    """Read tool descriptions, write flags and documented scope requirements.

    Returns:
        Manifest rows in declaration order without argument schemas.

    Raises:
        ValueError: A literal is invalid or an API tool lacks scope text.
        StopIteration: No annotated tool registry was found.
        SyntaxError: The server source cannot be parsed.
        OSError: The source file could not be read.
    """
    module = ast.parse((ROOT / "mcp-server/mcp_server/app.py").read_text())
    declaration = next(
        n
        for n in module.body
        if isinstance(n, ast.AnnAssign)
        and isinstance(n.target, ast.Name)
        and n.target.id == "TOOLS"
    )
    if not isinstance(declaration.value, ast.Dict):
        raise ValueError("TOOLS must be a dictionary literal")
    tools = []
    for key, value in zip(declaration.value.keys, declaration.value.values):
        if key is None or not isinstance(value, ast.Tuple):
            raise ValueError("TOOLS requires explicit keys and tuple entries")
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
