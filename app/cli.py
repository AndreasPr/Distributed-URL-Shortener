"""Run trusted operator commands for maintenance and dead-letter recovery.

Database commands use local configuration and explicit resource identifiers.
Replay uses the configured broker and preserves click identifiers. Neither path
authenticates an HTTP request.
"""

import argparse
import base64
import json
import logging
import sys
import time
from uuid import UUID
from uuid import uuid4

_diagnostic = __name__ == "__main__" and sys.argv[1:3] in (
    ["billing", "preflight"],
    ["billing", "health"],
)
if _diagnostic:
    # Import-time engine and SDK diagnostics may contain connection details.
    logging.disable(logging.CRITICAL)

try:
    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.events import create_event_bus
    from app.events.base import EventBus
    from app.events.models import ClickEvent
    from app.events.models import DeadLetter
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.services.api_keys import create_key
    from app.services.api_keys import list_keys
    from app.services.api_keys import revoke_key
except (ValueError, RuntimeError):
    # Settings validate at import, before argparse can redact a failure.
    if _diagnostic:
        from app.services.billing import readiness

        if sys.argv[2] == "preflight":
            readiness.offline()
        print("FAIL startup configuration")
        raise SystemExit(1) from None
    raise


def dead_letters(bus: EventBus, action: str, limit: int) -> int:
    """Inspect failed clicks or republish their original events.

    Inspection prints selected metadata. Replay preserves the event ID so
    downstream inserts can deduplicate retries. Both acknowledge only after the
    requested operation succeeds.

    Args:
        bus: Broker adapter. The caller remains responsible for closing it.
        action: Use list for an isolated inspection group or replay for the
            persistent recovery cursor.
        limit: Maximum envelopes to process before returning.

    Returns:
        Count acknowledged before the limit or five seconds of idle polling.

    Raises:
        ValueError: An envelope or original click fails validation.
        Exception: Broker failures propagate. A successful publish followed by
            a failed acknowledgment can result in redelivery.
    """
    # Listing uses an ephemeral group and never advances the replay
    # group's cursor.
    group = (
        "dlq-inspect-" + uuid4().hex
        if action == "list"
        else settings.EVENT_CONSUMER_GROUP + "-dlq-replay"
    )
    bus.subscribe(settings.EVENT_DLQ_TOPIC, group)
    count = 0
    idle_deadline = time.monotonic() + 5
    while count < limit:
        messages = bus.poll(0.2, 1)
        if not messages:
            if time.monotonic() >= idle_deadline:
                break
            continue
        idle_deadline = time.monotonic() + 5
        for message in messages:
            envelope = DeadLetter.model_validate_json(message.payload)
            if action == "list":
                print(
                    json.dumps(
                        {
                            "event_id": str(envelope.event_id),
                            "error": envelope.error,
                            "attempts": envelope.attempts,
                            "source_topic": envelope.source_topic,
                        }
                    )
                )
            else:
                # Reject malformed/unsupported originals; preserve UUID for
                # dedup.
                event = ClickEvent.from_wire(
                    base64.b64decode(envelope.payload_base64, validate=True)
                )
                bus.publish(settings.EVENT_TOPIC, event)
            bus.ack([message])
            count += 1
    return count


def main() -> None:
    """Dispatch the operator command selected by process arguments.

    Key creation prints the issued secret once. Plan changes and profile
    controls update stored state. Purge invokes retention cleanup. Dead-letter
    operations close their bus even when replay fails.

    Raises:
        SystemExit: Argument parsing fails or an operation reports a command
            error.
        RuntimeError: Purge or key management has no session factory.
    """
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    dlq = sub.add_parser("dlq")
    dlq.add_argument("action", choices=["list", "replay"])
    dlq.add_argument("--limit", type=int, default=100)
    sub.add_parser("purge", help="Purge accounts deleted at least 30 days ago")
    keys = sub.add_parser("keys", help="Local operator key management")
    actions = keys.add_subparsers(dest="action", required=True)
    create = actions.add_parser("create")
    create.add_argument("--name", required=True)
    create.add_argument(
        "--scopes",
        nargs="+",
        choices=["read", "write", "admin"],
        default=["read", "write"],
    )
    create.add_argument("--user", type=UUID, help="Verified human owner UUID")
    listing = actions.add_parser("list")
    revoke = actions.add_parser("revoke")
    revoke.add_argument("id", type=int)
    for key_command in (create, listing, revoke):
        key_command.add_argument(
            "--workspace", type=UUID, default=UUID(DEFAULT_WORKSPACE_ID)
        )
    plan = sub.add_parser(
        "plan",
        help="Assign Pro or Team only as an operator comp",
        description="Operator comps only. No subscription history allowed.",
    )
    plan.add_argument("action", choices=["set"])
    plan.add_argument("--workspace", required=True, type=UUID)
    plan.add_argument("--plan", required=True)
    bio = sub.add_parser("bio")
    bio.add_argument("action", choices=["disable", "enable"])
    bio.add_argument("--handle", required=True)
    billing = sub.add_parser("billing")
    actions = billing.add_subparsers(dest="action", required=True)
    actions.add_parser("preflight").add_argument(
        "--online", action="store_true"
    )
    actions.add_parser("health").add_argument("--hours", type=int, default=24)
    actions.add_parser("verify").add_argument("--dry-run", action="store_true")
    billing = actions.add_parser("reconcile")
    billing.add_argument("--workspace", type=UUID)
    billing.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.command == "billing":
        from sqlalchemy.exc import SQLAlchemyError

        from app.services.billing import readiness
        from app.services.billing.stripe_client import BillingError
        from app.services.billing.stripe_client import verify
        from app.services.billing.webhook import reconcile

        if args.action == "preflight":
            if not readiness.preflight(args.online):
                raise SystemExit(1)
            return
        if args.action == "health":
            if args.hours <= 0:
                parser.error("Hours must be positive")
            if SessionLocal is None:
                parser.error("Database not configured")
            try:
                with SessionLocal() as db:
                    if not readiness.health(db, args.hours):
                        raise SystemExit(1)
            except (SQLAlchemyError, OverflowError, ValueError):
                print("FAIL billing health unavailable")
                raise SystemExit(1) from None
            return
        if args.action == "reconcile":
            if SessionLocal is None:
                parser.error("Database not configured")
            try:
                with SessionLocal() as db:
                    reconcile(
                        db,
                        str(args.workspace) if args.workspace else None,
                        dry_run=args.dry_run,
                    )
            except (
                BillingError,
                SQLAlchemyError,
                ValueError,
                ConnectionError,
                TimeoutError,
            ):
                parser.error("Billing reconciliation failed")
            return
        try:
            if not verify(dry_run=args.dry_run):
                parser.error("Price verification failed")
        except BillingError:
            parser.error(
                "Check billing configuration and provider availability"
            )
        return
    if args.command == "bio":
        from app.services.bio_pages import set_disabled

        if SessionLocal is None:
            parser.error("Database not configured")
        try:
            with SessionLocal() as db:
                set_disabled(db, args.handle, args.action == "disable")
        except Exception:
            # Keep database details out of operator bio errors.
            parser.error(
                "Bio operation failed; verify handle and database availability"
            )
        print(json.dumps({"changed": True}))
        return
    if args.command == "plan":
        from app.services.entitlements import set_workspace_plan

        if SessionLocal is None:
            parser.error("Database not configured")
        try:
            with SessionLocal() as db:
                set_workspace_plan(db, str(args.workspace), args.plan)
        except ValueError as exc:
            parser.error(str(exc))
        except Exception:
            # Keep database details out of plan command errors.
            parser.error("Plan change failed; check database availability")
        print(json.dumps({"plan": args.plan, "changed": True}))
        return
    if args.command == "purge":
        from app.services.data_rights import purge_due

        if SessionLocal is None:
            raise RuntimeError("Database not configured")
        with SessionLocal() as db:
            print(json.dumps({"purged": purge_due(db)}))
        return
    if args.command == "keys":
        if SessionLocal is None:
            raise RuntimeError("Database not configured")
        with SessionLocal() as db:
            if args.action == "create":
                key, raw = create_key(
                    db,
                    args.name,
                    args.scopes,
                    workspace_id=str(args.workspace),
                    created_by_user_id=str(args.user) if args.user else None,
                )
                print(
                    json.dumps(
                        {
                            "id": key.id,
                            "name": key.name,
                            "prefix": key.prefix,
                            "scopes": key.scopes,
                            "key": raw,
                        }
                    )
                )
            elif args.action == "list":
                print(
                    json.dumps(list_keys(db, workspace_id=str(args.workspace)))
                )
            elif not revoke_key(db, args.id, workspace_id=str(args.workspace)):
                parser.error("Key not found")
            else:
                print(json.dumps({"id": args.id, "revoked": True}))
        return
    bus = create_event_bus()
    try:
        dead_letters(bus, args.action, args.limit)
    finally:
        bus.close()


if __name__ == "__main__":
    main()
