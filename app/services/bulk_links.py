"""Advisory preview and atomic creation. Never expose submitted cells\
 in errors."""

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import timezone

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.abuse.persistence import enqueue_created
from app.api.principal import Principal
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
from app.services.entitlements import enforce_bulk_enabled
from app.services.entitlements import enforce_bulk_rows
from app.services.entitlements import resolve_plan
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


def failure(row, code):
    return {
        "row": row,
        "status": "invalid",
        "error": {"code": code, "message": MESSAGES[code]},
    }


def allowance(db, user, workspace_id):
    workspace = db.get(Workspace, workspace_id)
    member = db.get(WorkspaceMember, (workspace_id, user.id))
    if workspace is None or member is None or member.role == "viewer":
        raise HTTPException(403, "Workspace creation permission required")
    plan = resolve_plan(workspace.plan)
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


def validate_rows(db, rows):
    results = []
    clean: list[BulkRow | None] = []
    seen: set[str] = set()
    code: str | None
    for number, raw in enumerate(rows, 1):
        alias = raw.get("alias")
        try:
            destination = URLCreate(
                long_url=raw.get("long_url"), expires_at=raw.get("expires_at")
            )
            code = None
            if destination_denied(db, str(destination.long_url)):
                code = "destination_denied"
            else:
                URLCreate(long_url=destination.long_url, custom_alias=alias)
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


def run_bulk(db, principal, rows, *, commit=False, headers=None):
    from app.services.link_attribution import creation_attribution

    attribution = creation_attribution(principal, headers)
    enforce_bulk_enabled()
    enforce_bulk_rows(len(rows))
    user = creation_user(db, principal, lock=commit)
    limits = allowance(db, user, principal.workspace_id)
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
            assert item is not None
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
            row = db.scalar(
                select(URL).where(
                    URL.short_code == code,
                    URL.workspace_id == principal.workspace_id,
                )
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
