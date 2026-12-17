"""Check ordered OpenAPI exports for schema documentation changes only.

Export app.openapi() as JSON in each checkout. Pass the original export
first and the candidate second. Field and array order remain significant.
Use --allow-operation-descriptions for handler documentation. Nested
request and response descriptions still participate in the comparison.
"""

import argparse
import json
from pathlib import Path

METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def operations(document: dict) -> dict[tuple[str, str], dict]:
    """Index only HTTP operations, leaving path-level metadata untouched."""
    return {
        (path, method): operation
        for path, item in document["paths"].items()
        for method, operation in item.items()
        if method in METHODS
    }


def compare_operations(
    before: dict, after: dict
) -> tuple[list[str], list[str]]:
    """Compare ordered documents while allowing operation prose to evolve.

    Args:
        before: Original export.
        after: Candidate export.

    Returns:
        Schema changes and method/path pairs with new description text.

    Raises:
        ValueError: An operation disappeared, lost its description or
            changed outside the two permitted documentation fields.
    """
    left, right = json.loads(json.dumps([before, after]))
    changes = []
    candidate = operations(right)
    for key, operation in operations(left).items():
        path, method = key
        label = f"{method.upper()} {path}"
        if key not in candidate:
            raise ValueError(f"Removed operation: {label}")
        new = candidate[key]
        if "description" not in new:
            if "description" in operation:
                raise ValueError(f"Removed description: {label}")
            continue
        text = new.pop("description")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Invalid description: {label}")
        if operation.pop("description", None) != text:
            changes.append(label)
    return compare(left, right), changes


def compare(before: dict, after: dict) -> list[str]:
    """Allow only new or edited text directly on existing schema components.

    Args:
        before: Original OpenAPI document.
        after: Candidate document.

    Returns:
        Descriptions changed in component order.

    Raises:
        ValueError: An unrelated change or a removed description was found.
    """
    changes = []
    original = before["components"]["schemas"]
    candidate = after["components"]["schemas"]
    for name, schema in original.items():
        if name not in candidate:
            raise ValueError(f"Missing component: {name}")
        current = candidate[name]
        if "description" in schema and "description" not in current:
            raise ValueError(f"Removed description: {name}")
        if "description" in current:
            text = current["description"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Invalid description: {name}")
            if schema.get("description") != text:
                changes.append(f"{name}: {text}")

    # Compare ordered JSON, including bool vs int and nested descriptions.
    def without_descriptions(document: dict) -> str:
        copy = json.loads(json.dumps(document))
        for item in copy["components"]["schemas"].values():
            item.pop("description", None)
        return json.dumps(copy)

    if without_descriptions(before) != without_descriptions(after):
        raise ValueError("OpenAPI differs outside schema descriptions")
    return changes


def main() -> int:
    """Print the allowed changes or fail without dumping either document."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--allow-operation-descriptions", action="store_true")
    args = parser.parse_args()
    try:
        before = json.loads(args.before.read_bytes())
        after = json.loads(args.after.read_bytes())
        if args.allow_operation_descriptions:
            changes, routes = compare_operations(before, after)
        else:
            changes = compare(before, after)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"FAIL: {exc}")
        return 1
    for change in changes:
        print(change)
    if args.allow_operation_descriptions:
        for label in routes:
            print(label)
        print(
            f"PASS: {len(changes)} schema descriptions changed, "
            f"{len(routes)} operation descriptions changed, no other changes"
        )
        return 0
    print(f"PASS: {len(changes)} schema descriptions changed, no other changes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
