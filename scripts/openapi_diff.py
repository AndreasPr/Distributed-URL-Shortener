"""Check ordered OpenAPI exports for schema documentation changes only.

Export app.openapi() as JSON in each checkout. Pass the original export
first and the candidate second. Field and array order remain significant.
Use --allow-operation-descriptions for handler documentation. Nested
request and response descriptions still participate in the comparison.
Use --allow-billing-sync for POST /workspaces/{workspace_id}/billing/sync
alone. It reuses BillingSummary and adds no component.
Checkout pause adds only BillingSummary.properties.checkout_paused
(boolean, default false). Review it separately without relaxing this gate.
"""

import argparse
import hashlib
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


# Four routes consume the first four cloud reservations. Pin their complete
# ordered contracts so this opt-in cannot mask additional API changes.
BILLING_PATHS = {
    "/workspaces/{workspace_id}/billing/" + name: method
    for name, method in (
        ("checkout", "post"),
        ("portal", "post"),
        ("summary", "get"),
        ("invoices", "get"),
    )
}
BILLING_MODELS = (
    "BillingSummary",
    "BillingURL",
    "CheckoutRequest",
    "DisplayPrice",
    "Invoice",
    "InvoicePage",
    "PaidPlan",
)


def compare_billing(before: dict, after: dict) -> None:
    """Require exactly the reviewed billing additions and no other drift.

    Args:
        before: Ordered export without billing.
        after: Ordered candidate with all four operations.

    Raises:
        ValueError: Existing contract changed or additions differ from the pin.
    """
    candidate = json.loads(json.dumps(after))
    additions = []
    for path, method in BILLING_PATHS.items():
        item = candidate["paths"].pop(path)
        if list(item) != [method]:
            raise ValueError("Unexpected billing method")
        additions.append(item)
    additions.extend(
        candidate["components"]["schemas"].pop(name) for name in BILLING_MODELS
    )
    if json.dumps(candidate) != json.dumps(before):
        raise ValueError("Existing contract changed")
    digest = hashlib.sha256(json.dumps(additions).encode()).hexdigest()
    if (
        digest
        != "f03c9ce433be558cb62af913215f470fe5ecc3e4cf03a0ca8d21fe3543ecfadd"
    ):
        raise ValueError("Unexpected billing contract")


# The signed receiver consumes a reserved path without adding schemas.
def compare_webhook(before: dict, after: dict) -> None:
    """Accept the pinned Stripe operation alone."""
    current = json.loads(json.dumps(after))
    operation = current["paths"].pop("/webhooks/stripe")
    digest = hashlib.sha256(json.dumps(operation).encode()).hexdigest()
    if digest != (
        "fe1f2664b432546c899ec2673ba242af8eb1a7179733ee1deb9d72efbe7d700b"
    ) or json.dumps(current) != json.dumps(before):
        raise ValueError("Unexpected webhook contract")


def compare_sync(before: dict, after: dict) -> None:
    """Allow only the pinned owner sync operation on the previous contract."""
    current = json.loads(json.dumps(after))
    operation = current["paths"].pop("/workspaces/{workspace_id}/billing/sync")
    digest = hashlib.sha256(json.dumps(operation).encode()).hexdigest()
    if digest != (
        "a1c447f7a37731493f6360c205e9b4fe86f377f7d8644cced6739b003946eb24"
    ) or json.dumps(current) != json.dumps(before):
        raise ValueError("Unexpected sync contract")


def main() -> int:
    """Print the allowed changes or fail without dumping either document."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--allow-operation-descriptions", action="store_true")
    parser.add_argument(
        "--allow-billing-api",
        action="store_true",
        help="Permit only the pinned billing API additions",
    )
    parser.add_argument("--allow-stripe-webhook", action="store_true")
    parser.add_argument("--allow-billing-sync", action="store_true")
    args = parser.parse_args()
    try:
        before = json.loads(args.before.read_bytes())
        after = json.loads(args.after.read_bytes())
        if args.allow_billing_sync:
            compare_sync(before, after)
            print(
                "PASS: POST /workspaces/{workspace_id}/billing/sync only, "
                "no schema changes"
            )
            return 0
        if args.allow_stripe_webhook:
            compare_webhook(before, after)
            print("PASS: POST /webhooks/stripe only, no schema changes")
            return 0
        if args.allow_billing_api:
            compare_billing(before, after)
            print(
                "PASS: four billing operations, seven schemas, no other changes"
            )
            return 0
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
