"""Measure Python style debt without importing audited modules.

Developers run this manually against tracked implementation files. The
command replaces the Markdown audit with counts and long functions from the
working tree. It does not enforce a CI threshold or edit sources.
"""

import ast
import collections
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCOPE = ("app", "eval", "mcp-server/mcp_server", "scripts")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
# Class descriptions change generated provider, broker and MCP schemas.
PROVIDER_SCHEMAS = {
    ("app/abuse/schemas.py", "ModelVerdict"),
    ("app/events/models.py", "Event"),
    ("app/events/models.py", "ClickEvent"),
    ("app/events/models.py", "URLCreatedEvent"),
    ("app/events/models.py", "DeadLetter"),
    ("mcp-server/mcp_server/schemas.py", "CodeInput"),
    ("mcp-server/mcp_server/schemas.py", "CreateInput"),
    ("mcp-server/mcp_server/schemas.py", "ListInput"),
    ("mcp-server/mcp_server/schemas.py", "ReviewInput"),
    ("mcp-server/mcp_server/schemas.py", "SignalsInput"),
    ("mcp-server/mcp_server/schemas.py", "SlackInput"),
    ("mcp-server/mcp_server/schemas.py", "EmptyInput"),
}
METRICS = (
    "Provider schema exceptions",
    "Python files",
    "Lines over 80",
    "Public modules missing docstrings",
    "Public classes missing docstrings",
    "Public functions missing docstrings",
    "Functions missing complete annotations",
    "Broad Exception handlers",
    "Bare except handlers",
    "Application asserts",
    "Functions over 40 lines",
    "From imports",
    "Module imports",
    "Mutable defaults",
)


def git(*args: str) -> str:
    """Read repository metadata without consulting wall-clock time."""
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def mutable(value: ast.expr) -> bool:
    """Recognize literal collections and common mutable constructors."""
    if isinstance(value, ast.Tuple):
        return any(map(mutable, value.elts))
    if isinstance(value, ast.Call):
        return isinstance(value.func, ast.Name) and value.func.id in {
            "list",
            "set",
            "dict",
            "bytearray",
        }
    return isinstance(
        value,
        (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp),
    )


def broad(value: ast.expr) -> bool:
    """Include tuples and explicit builtins.Exception handlers."""
    if isinstance(value, ast.Tuple):
        return any(map(broad, value.elts))
    return ast.unparse(value) in ("Exception", "builtins.Exception")


class Inventory(ast.NodeVisitor):
    """Collect counts without importing any audited code."""

    def __init__(self) -> None:
        """Initialize per-run counts and traversal state without scanning
        files.
        """
        self.counts = collections.Counter({key: 0 for key in METRICS})
        self.long: list[tuple[int, str, str]] = []
        self.parents: list[ast.AST] = []
        self.path = ""

    def scan(self, path: str) -> None:
        """Inspect a tracked module, including private implementation code."""
        self.path = path
        text = (ROOT / path).read_text(encoding="utf-8")
        self.counts["Python files"] += 1
        self.counts["Lines over 80"] += sum(
            len(line) > 80 for line in text.splitlines()
        )
        self.visit(ast.parse(text, filename=path))

    def generic_visit(self, node: ast.AST) -> None:
        """Count one syntax node and traverse its children in lexical context.

        Args:
            node: Parsed construct whose enclosing definitions determine
                visibility. Registered wire schemas count separately from
                undocumented public classes.
        """
        public = all(
            not part.startswith("_") or part == "__init__"
            for part in pathlib.Path(self.path).with_suffix("").parts
        )
        definitions = [
            n for n in self.parents if isinstance(n, (*FUNCTIONS, ast.ClassDef))
        ]
        public = public and all(
            isinstance(n, ast.ClassDef) and not n.name.startswith("_")
            for n in definitions
        )
        if isinstance(node, (ast.Module, ast.ClassDef, *FUNCTIONS)):
            kind = (
                "modules"
                if isinstance(node, ast.Module)
                else (
                    "classes" if isinstance(node, ast.ClassDef) else "functions"
                )
            )
            if (
                public
                and not getattr(node, "name", "").startswith("_")
                and not ast.get_docstring(node)
            ):
                if (
                    isinstance(node, ast.ClassDef)
                    and not definitions
                    and (self.path, node.name) in PROVIDER_SCHEMAS
                ):
                    self.counts["Provider schema exceptions"] += 1
                else:
                    self.counts[f"Public {kind} missing docstrings"] += 1
        if isinstance(node, FUNCTIONS):
            self.function(
                node,
                bool(definitions and isinstance(definitions[-1], ast.ClassDef)),
            )
        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                self.counts["Bare except handlers"] += 1
            elif broad(node.type):
                self.counts["Broad Exception handlers"] += 1
        elif isinstance(node, ast.Assert) and self.path.startswith(
            ("app/", "mcp-server/mcp_server/")
        ):
            self.counts["Application asserts"] += 1
        elif isinstance(node, ast.ImportFrom):
            self.counts["From imports"] += len(node.names)
        elif isinstance(node, ast.Import):
            self.counts["Module imports"] += len(node.names)
        self.parents.append(node)
        super().generic_visit(node)
        self.parents.pop()

    def function(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef, method: bool
    ) -> None:
        """Check all parameters, including positional-only and variadic ones."""
        args = node.args
        positional = args.posonlyargs + args.args
        if (
            method
            and positional
            and positional[0].arg in ("self", "cls")
            and not any(
                ast.unparse(d) == "staticmethod" for d in node.decorator_list
            )
        ):
            positional = positional[1:]
        params = (
            positional
            + args.kwonlyargs
            + [a for a in (args.vararg, args.kwarg) if a]
        )
        if node.returns is None or any(a.annotation is None for a in params):
            self.counts["Functions missing complete annotations"] += 1
        self.counts["Mutable defaults"] += sum(
            mutable(d)
            for d in args.defaults + args.kw_defaults
            if d is not None
        )
        length = (node.end_lineno or node.lineno) - node.lineno + 1
        if length > 40:
            self.counts["Functions over 40 lines"] += 1
            self.long.append((length, self.path, node.name))

    def report(self) -> str:
        """Render stable Markdown with deterministic tie breaking."""
        revision = git("rev-parse", "HEAD")
        date = git("show", "-s", "--format=%cs", "HEAD")
        lines = [
            "# Python style audit",
            "",
            f"Source commit `{revision}` ({date}).",
            "",
            "Tracked Python in app, eval, mcp-server/mcp_server and",
            "scripts, recursively. Counts use working files and the HEAD",
            "commit date. Run on a clean tree. Public excludes private",
            "paths (except package initializers), private names and local",
            "definitions. Annotations include returns and omit method",
            "receivers. Asserts cover app and MCP. Imports count names.",
            "Mutable defaults include collection literals, comprehensions,",
            "nested tuples and direct calls to list, dict, set or",
            "bytearray. Exception counts use syntax without alias",
            "resolution.",
            "",
            "| Measure | Count |",
            "| --- | ---: |",
            *(f"| {key} | {value} |" for key, value in self.counts.items()),
            "",
            "## Longest functions",
            "",
            "Lines from def to the final statement, including nested bodies.",
            "",
            "| File | Function | Lines |",
            "| --- | --- | ---: |",
            *(
                f"| `{path}` | `{name}` | {size} |"
                for size, path, name in sorted(
                    self.long, key=lambda r: (-r[0], r[1], r[2])
                )[:15]
            ),
        ]
        return "\n".join(lines) + "\n"


def main() -> None:
    """Write the inventory, outside the CI gate."""
    inventory = Inventory()
    for path in sorted(git("ls-files", "-z", "--", *SCOPE).split("\0")):
        if path.endswith(".py"):
            inventory.scan(path)
    (ROOT / "docs/python-style-audit.md").write_text(
        inventory.report(), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
