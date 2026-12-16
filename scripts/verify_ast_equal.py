"""Compare Python files against a Git revision without executing them."""

import argparse
import ast
import copy
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMPORTS = (ast.Import, ast.ImportFrom)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def git(*args: str) -> bytes:
    """Use NUL-delimited paths for every file listing."""
    return subprocess.check_output(["git", *args], cwd=ROOT)


def normalize_block(body: list[ast.stmt]) -> list[ast.stmt]:
    """Sort only adjacent imports, retaining multiplicity, aliases and scope."""
    result: list[ast.stmt] = []
    pending = []
    for statement in body:
        if isinstance(statement, IMPORTS):
            for name in statement.names:
                item = copy.copy(statement)
                item.names = [name]
                pending.append(item)
        else:
            result.extend(sorted(pending, key=ast.dump))
            pending.clear()
            result.append(statement)
    return result + sorted(pending, key=ast.dump)


class Normalize(ast.NodeTransformer):
    """Apply only the requested comparison conventions."""

    def __init__(self, options: argparse.Namespace) -> None:
        self.options = options

    def visit(self, node: ast.AST) -> ast.AST | None:
        """Apply comparison options while traversing each node."""
        if isinstance(node, (ast.Module, ast.ClassDef, *FUNCTIONS)):
            doc = ast.get_docstring(node, clean=False)
            if doc is not None:
                if self.options.ignore_docstrings:
                    node.body.pop(0)
                else:
                    node.body[0] = ast.Expr(ast.Constant(" ".join(doc.split())))
        if self.options.ignore_annotations:
            if isinstance(node, ast.arg):
                node.annotation = None
            if isinstance(node, FUNCTIONS):
                node.returns = None
            if isinstance(node, ast.AnnAssign):
                if node.value is None:
                    return None
                node = ast.Assign(targets=[node.target], value=node.value)
        super().generic_visit(node)
        if self.options.normalize_imports:
            for name, value in ast.iter_fields(node):
                if isinstance(value, list) and any(
                    isinstance(v, IMPORTS) for v in value
                ):
                    setattr(node, name, normalize_block(value))
        return node


def tree(source: bytes, options: argparse.Namespace) -> str:
    """Exclude locations, retaining all literal values except doc whitespace."""
    module = ast.parse(source)
    Normalize(options).visit(module)
    return ast.dump(module, indent=2)


def main() -> int:
    """Check tracked changes, deletions and nonignored new Python files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("--ignore-docstrings", action="store_true")
    parser.add_argument("--ignore-annotations", action="store_true")
    parser.add_argument(
        "--normalize-imports",
        action="store_true",
        help="Compare adjacent import groups without order or grouping",
    )
    options = parser.parse_args()
    base = (
        git(
            "rev-parse",
            "--verify",
            "--end-of-options",
            options.base + "^{commit}",
        )
        .decode()
        .strip()
    )
    files = git("diff", "--no-renames", "--name-only", "-z", base, "--", "*.py")
    files += git(
        "ls-files", "--others", "--exclude-standard", "-z", "--", "*.py"
    )
    paths = sorted(set(files.decode().split("\0")) - {""})
    existing = set(
        git("ls-tree", "-rz", "--name-only", base).decode().split("\0")
    )
    differences = 0
    for path in paths:
        current = ROOT / path
        if path not in existing:
            reason = "added"
        elif not current.is_file():
            reason = "deleted"
        else:
            try:
                left = tree(git("show", f"{base}:{path}"), options)
                right = tree(current.read_bytes(), options)
            except (SyntaxError, ValueError) as error:
                reason = type(error).__name__
            else:
                if left == right:
                    continue
                reason = "AST changed"
        print(f"{path}: {reason}")
        differences += 1
    print(
        f"{base[:12]}: {len(paths)} Python files checked, "
        f"{differences} differences"
    )
    return int(bool(differences))


if __name__ == "__main__":
    raise SystemExit(main())
