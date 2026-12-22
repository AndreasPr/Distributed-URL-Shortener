"""Preview imported link rows and commit validated batches.

The preview reserves neither aliases nor quota. Creation repeats validation
and charges the verified owner. The route supplies write authorization
and handles request-level rate limits.
"""

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import timezone
from typing import cast

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.abuse.persistence import enqueue_created
from app.api.principal import Principal
from app.core.config import settings
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceMember
from app.models.trust import DailyCreation
from app.models.url import URL
from app.observability.metrics import links_created_total
from app.repositories.url_repository import AliasTakenError
from app.repositories.url_repository import URLRepository
from app.schemas.url_schema import BulkRow
from app.schemas.url_schema import RESERVED_CODES
from app.schemas.url_schema import URLCreate
from app.services.api_keys import utcnow
from app.services.entitlements import effective_plan
from app.services.entitlements import enforce_bulk_enabled
from app.services.entitlements import enforce_bulk_rows
from app.services.trust import audit
from app.services.trust import consume_creations
from app.services.trust import creation_user
from app.services.trust import destination_denied
from app.services.trust import probation
from app.services.url_service import delete_cache
from app.services.url_service import loads

MESSAGES = {
    "invalid_url": (
        "Use a public HTTP(S) URL without credentials, "
        "at most 2048 characters."
    ),
    "destination_denied": "This destination is not allowed.",
    "alias_reserved": "This alias is reserved.",
    "alias_duplicate_in_batch": "An alias is repeated in this batch.",
    "alias_taken": "This alias is already allocated.",
    "invalid_alias": "Use 3–32 letters, digits, hyphens or underscores.",
    "invalid_title": (
        "Use a title up to 120 characters without control " "characters."
    ),
    "invalid_tags": "Use at most 10 valid tags.",
    "invalid_expiry": "Use a future ISO timestamp with timezone.",
    "invalid_row": "Use only the supported row fields.",
}


def failure(row: int, code: str) -> dict[str, object]:
    """Describe a row error without echoing submitted cells.

    Args:
        row: One-based position in the submission.
        code: Identifier from the fixed error catalog.

    Returns:
        Invalid status with the row number and public error details.

    Raises:
        KeyError: The supplied error code has no public message.
    """
    return {
        "row": row,
        "status": "invalid",
        "error": {"code": code, "message": MESSAGES[code]},
    }


def allowance(
    db: Session, user: User, workspace_id: str, *, row_count: int, lock: bool
) -> dict[str, int]:
    """Estimate remaining capacity without reserving slots.

    Args:
        db: Session used to read membership, usage and link inventory.
        user: Verified creator charged across workspaces for the UTC day.
        workspace_id: Tenant whose plan and non-deleted links determine stock.
        row_count: Submitted batch size checked against this same snapshot.
        lock: Serialize billing changes with committed imports.

    Returns:
        Batch size limit and remaining daily and tenant slots, floored at zero.

    Raises:
        HTTPException: Missing workspace or insufficient membership (403).
    """
    workspace = (
        db.get(Workspace, workspace_id, with_for_update=True)
        if lock and settings.BILLING_ENABLED
        else db.get(Workspace, workspace_id)
    )
    member = db.get(WorkspaceMember, (workspace_id, user.id))
    if workspace is None or member is None or member.role == "viewer":
        raise HTTPException(403, "Workspace creation permission required")
    plan = effective_plan(db, workspace)
    if settings.BILLING_ENABLED:
        enforce_bulk_enabled(plan)
        try:
            enforce_bulk_rows(row_count, plan)
        except ValueError:
            raise HTTPException(
                422,
                {
                    "code": "invalid_bulk_request",
                    "message": (
                        "Use a rows array within the configured limit "
                        "and no extra fields."
                    ),
                },
            ) from None
    usage = db.get(DailyCreation, (user.id, utcnow().date()))
    total = (
        db.scalar(
            select(func.count())
            .select_from(URL)
            .where(URL.workspace_id == workspace_id, URL.deleted_at.is_(None))
        )
        or 0
    )
    return {
        "max_rows": plan.bulk_rows,
        "remaining_daily": max(0, plan.daily - (usage.count if usage else 0)),
        "remaining_workspace": max(0, plan.total - total),
    }


def validate_rows(
    db: Session, rows: Sequence[Mapping[str, object]]
) -> tuple[list[dict[str, object]], list[BulkRow | None]]:
    """Check every destination and alias before any link is allocated.

    Args:
        db: Session for denylist and global alias checks without a commit.
        rows: Untrusted cell mappings in submission order.

    Returns:
        Parallel lists of one-based row results and parsed records. Invalid
        positions retain a None placeholder. Existing aliases remain reserved
        even when their links belong to other workspaces or were deleted.
    """
    results = []
    clean: list[BulkRow | None] = []
    seen: set[str] = set()
    code: str | None
    for number, raw in enumerate(rows, 1):
        alias = raw.get("alias")
        try:
            # Pydantic parses raw URL and expiry cells here.
            destination = cast(Callable[..., URLCreate], URLCreate)(
                long_url=raw.get("long_url"), expires_at=raw.get("expires_at")
            )
            code = None
            if destination_denied(db, str(destination.long_url)):
                code = "destination_denied"
            else:
                # URLCreate validates the untyped alias cell here.
                cast(Callable[..., URLCreate], URLCreate)(
                    long_url=destination.long_url, custom_alias=alias
                )
                if alias and alias in seen:
                    code = "alias_duplicate_in_batch"
                elif (
                    alias
                    and db.scalar(select(URL.id).where(URL.short_code == alias))
                    is not None
                ):
                    code = "alias_taken"
            if isinstance(alias, str):
                seen.add(alias)
            if code:
                results.append(failure(number, code))
                clean.append(None)
                continue
            item = BulkRow.model_validate(raw)
        except ValidationError as exc:
            field = exc.errors()[0]["loc"][0]
            code = {
                "long_url": "invalid_url",
                "alias": "invalid_alias",
                "custom_alias": "invalid_alias",
                "title": "invalid_title",
                "tags": "invalid_tags",
                "expires_at": "invalid_expiry",
            }.get(str(field), "invalid_row")
            if (
                str(field) in {"alias", "custom_alias"}
                and isinstance(alias, str)
                and alias.lower() in RESERVED_CODES
            ):
                code = "alias_reserved"
            results.append(failure(number, code))
            clean.append(None)
            continue
        results.append({"row": number, "status": "valid"})
        clean.append(item)
    return results, clean


def run_bulk(
    db: Session,
    principal: Principal,
    rows: Sequence[Mapping[str, object]],
    *,
    commit: bool = False,
    headers: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Preview a submission or charge and create its links in one transaction.

    Preview reports capacity without locking the owner. Creation locks the
    owner and rechecks capacity under the workspace lock. Tags, outbox work,
    probation and a batch audit commit together. Counters and cache eviction
    follow commit. Resubmitting generated aliases can create more links.

    Args:
        db: Session rolled back for invalid creation rows or write failures.
            The caller handles cleanup after preview or early policy failure.
        principal: Authorized writer whose user or key owner must be eligible.
        rows: Ordered raw records, subject to the per-request size limit.
        commit: Return a preview when false and persist valid batches when true.
        headers: Optional hints for assigning the same origin to each link.

    Returns:
        Preview limits and row results, or just numbered created codes with
        attribution after a successful commit.

    Raises:
        ValueError: The batch size is outside the supported range.
        HTTPException: Disabled import, refused access or quota, invalid rows
            (422), alias collision during insertion (409) or unexpected write
            failure (503).
    """
    from app.services.link_attribution import creation_attribution

    attribution = creation_attribution(principal, headers)
    if not settings.BILLING_ENABLED:
        enforce_bulk_enabled()
        enforce_bulk_rows(len(rows))
    user = creation_user(db, principal, lock=commit)
    limits = allowance(
        db, user, principal.workspace_id, row_count=len(rows), lock=commit
    )
    results, clean = validate_rows(db, rows)
    response = {**limits, "rows": results}
    if not commit:
        return response
    if any(row["status"] != "valid" for row in results):
        db.rollback()
        raise HTTPException(422, response)
    created = []
    number = 0
    try:
        consume_creations(db, user, principal.workspace_id, len(rows))
        repo = URLRepository()
        for number, item in enumerate(clean, 1):
            if item is None:
                raise RuntimeError("Validated bulk row has no link data")
            code = repo.create_with_code(
                db,
                str(item.long_url),
                item.custom_alias,
                (
                    item.expires_at.astimezone(timezone.utc).replace(
                        tzinfo=None
                    )
                    if item.expires_at
                    else None
                ),
                created_by=str(principal.id),
                workspace_id=principal.workspace_id,
                created_by_user_id=user.id,
                attribution=attribution,
            )
            # INSERT RETURNING just reserved this code in this transaction.
            row = cast(
                URL,
                db.scalar(
                    select(URL).where(
                        URL.short_code == code,
                        URL.workspace_id == principal.workspace_id,
                    )
                ),
            )
            row.title = item.title
            repo.replace_tags(
                db, row.id, item.tags, workspace_id=principal.workspace_id
            )
            enqueue_created(
                db,
                code,
                workspace_id=principal.workspace_id,
                created_by_user_id=user.id,
            )
            probation(
                db, code, str(item.long_url), user, principal.workspace_id
            )
            created.append(code)
        audit(
            db,
            principal.workspace_id,
            "link.bulk_created",
            str(principal.id),
            f"{len(created)} links",
        )
        db.commit()
    except AliasTakenError:
        db.rollback()
        raise HTTPException(
            409, {"rows": [failure(number, "alias_taken")]}
        ) from None
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        # Roll back the whole import and hide failed row contents.
        db.rollback()
        raise HTTPException(
            503,
            {
                "code": "bulk_failed",
                "message": (
                    "Bulk creation unavailable. Check results before "
                    "retrying."
                ),
            },
        ) from None
    links_created_total.inc(len(created))
    for code in created:
        loads.invalidate(code)
        delete_cache(code)
    return {
        "rows": [
            {
                "row": i,
                "status": "created",
                "short_code": code,
                **attribution.fields(),
            }
            for i, code in enumerate(created, 1)
        ]
    }
