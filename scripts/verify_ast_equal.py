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


def response_keywords(old: ast.Module, new: ast.Module) -> list[str]:
    """Strip only added response_model=None from matching router decorators.

    The final comparison still checks the complete remaining AST. Existing
    keywords cannot be removed or replaced under this exception.
    """
    changes = []
    originals = {n.name: n for n in old.body if isinstance(n, FUNCTIONS)}
    for node in new.body:
        if not isinstance(node, FUNCTIONS) or node.name not in originals:
            continue
        previous = originals[node.name]
        for a, b in zip(previous.decorator_list, node.decorator_list):
            if not isinstance(a, ast.Call) or not isinstance(b, ast.Call):
                continue
            if not isinstance(b.func, ast.Attribute):
                continue
            if ast.unparse(b.func.value) not in {"router", "app"}:
                continue
            if b.func.attr not in {"get", "post", "delete", "patch", "put"}:
                continue
            if not b.args or not isinstance(b.args[0], ast.Constant):
                continue
            if not isinstance(b.args[0].value, str):
                continue
            if any(k.arg == "response_model" for k in a.keywords):
                continue
            for k in b.keywords:
                if (
                    k.arg == "response_model"
                    and isinstance(k.value, ast.Constant)
                    and k.value.value is None
                ):
                    b.keywords.remove(k)
                    changes.append(f"{b.func.attr.upper()} {b.args[0].value}")
                    break
    return changes


def cast_type(node: ast.expr) -> bool:
    """Recognize the type grammar used by the reviewed service casts."""
    if isinstance(node, ast.Name):
        return node.id in {"URL", "str", "int", "bool", "float", "object"}
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return cast_type(node.left) and (
            cast_type(node.right)
            or isinstance(node.right, ast.Constant)
            and node.right.value is None
        )
    if not isinstance(node, ast.Subscript) or not isinstance(
        node.value, ast.Name
    ):
        return False
    if node.value.id == "list":
        return cast_type(node.slice)
    if not isinstance(node.slice, ast.Tuple) or len(node.slice.elts) != 2:
        return False
    first, second = node.slice.elts
    if node.value.id == "dict":
        return cast_type(first) and cast_type(second)
    return (
        node.value.id == "Callable"
        and isinstance(first, ast.Constant)
        and first.value is Ellipsis
        and isinstance(second, ast.Name)
        and second.id == "URLCreate"
    )


class CastWrappers(ast.NodeTransformer):
    """Record the type arguments before comparing the enclosed expressions."""

    def __init__(self) -> None:
        self.types: list[ast.expr] = []

    def visit_Call(self, node: ast.Call) -> ast.expr:
        """Only remove direct two-argument calls to the imported cast."""
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "cast"
            and len(node.args) == 2
            and not node.keywords
            and cast_type(node.args[0])
            and not isinstance(node.args[1], ast.Starred)
        ):
            self.types.append(node.args[0])
            return node.args[1]
        self.generic_visit(node)
        return node


def annotation_imports(
    before: bytes, after: bytes, path: str, options: argparse.Namespace
) -> bool:
    """Check added top-level from-imports against function annotations.

    Reject replacements, movement of existing statements, runtime references
    and unused bindings. Only direct, unaliased type names are supported.
    """
    old = ast.parse(before)
    new = ast.parse(after)
    routes = []
    if options.allow_response_model_none:
        routes = response_keywords(old, new)
        for route in routes:
            print(f"{path}: {route} response_model=None")
    additions: list[ast.ImportFrom] = []
    for node in new.body[:]:
        if not isinstance(node, ast.ImportFrom):
            continue
        if any(ast.dump(n) == ast.dump(node) for n in old.body):
            continue
        if len(node.names) != 1 or node.names[0].asname or node.level:
            return False
        additions.append(node)
        new.body.remove(node)
    casts = CastWrappers()
    if getattr(options, "allow_typing_cast", False):
        imports = [
            n
            for n in additions
            if n.module == "typing" and n.names[0].name == "cast"
        ]
        if imports:
            if len(imports) != 1 or any(
                isinstance(n, ast.Name)
                and n.id == "cast"
                or isinstance(n, ast.arg)
                and n.arg == "cast"
                or isinstance(n, (ast.ClassDef, *FUNCTIONS))
                and n.name == "cast"
                or isinstance(n, ast.alias)
                and (n.asname or n.name) == "cast"
                for n in ast.walk(old)
            ):
                return False
            additions.remove(imports[0])
            casts.visit(new)
            if not casts.types:
                return False
            print(f"{path}: from typing import cast")
            for target in casts.types:
                print(f"{path}:{target.lineno}: cast to {ast.unparse(target)}")
    if additions and not options.allow_annotation_imports:
        return False
    if not additions and not routes and not casts.types:
        return False
    annotations = {
        n.id
        for target in casts.types
        for n in ast.walk(target)
        if isinstance(n, ast.Name)
    }
    for item in ast.walk(new):
        value = None
        if isinstance(item, ast.arg):
            value = item.annotation
        elif isinstance(item, FUNCTIONS):
            value = item.returns
        if value is not None:
            annotations.update(
                n.id for n in ast.walk(value) if isinstance(n, ast.Name)
            )
    runtime = copy.deepcopy(new)
    for item in ast.walk(runtime):
        if isinstance(item, ast.arg):
            item.annotation = None
        elif isinstance(item, FUNCTIONS):
            item.returns = None
    used = {n.id for n in ast.walk(runtime) if isinstance(n, ast.Name)}
    seen: set[str] = set()
    for node in additions:
        name = node.names[0].name
        print(f"{path}: {ast.unparse(node)}")
        if name in seen or name in used or name not in annotations:
            return False
        seen.add(name)
    Normalize(options).visit(old)
    Normalize(options).visit(new)
    return ast.dump(old) == ast.dump(new)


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
    parser.add_argument(
        "--allow-annotation-imports",
        action="store_true",
        help="Check direct added imports used only in function annotations",
    )
    parser.add_argument(
        "--allow-response-model-none",
        action="store_true",
        help="Allow only added response_model=None on HTTP route decorators",
    )
    parser.add_argument(
        "--allow-typing-cast",
        action="store_true",
        help="Allow an added typing.cast import and checked wrappers only",
    )
    options = parser.parse_args()
    if options.allow_annotation_imports and (
        not options.ignore_annotations or options.normalize_imports
    ):
        parser.error("use --ignore-annotations without --normalize-imports")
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
                if (
                    options.allow_typing_cast
                    or options.allow_annotation_imports
                    or options.allow_response_model_none
                ) and annotation_imports(
                    git("show", f"{base}:{path}"),
                    current.read_bytes(),
                    path,
                    options,
                ):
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
