"""Check ordered OpenAPI exports for schema documentation changes only.

Export app.openapi() as JSON in each checkout. Pass the original export
first and the candidate second. Field and array order remain significant.
"""

import argparse
import json
from pathlib import Path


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
    args = parser.parse_args()
    try:
        changes = compare(
            json.loads(args.before.read_bytes()),
            json.loads(args.after.read_bytes()),
        )
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"FAIL: {exc}")
        return 1
    for change in changes:
        print(change)
    print(f"PASS: {len(changes)} schema descriptions changed, no other changes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
