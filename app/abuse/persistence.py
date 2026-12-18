"""Store link assessments and enforce the latest review decision.

Creation stages work in the caller’s transaction. Workers and moderators
serialize writes on the link row. Public redirects consult the verdict
directly and never wait for inference to finish.
"""

from datetime import datetime
from datetime import timezone

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.abuse.schemas import Assessment
from app.cache.redis_client import invalidate_cache
from app.events.models import URLCreatedEvent
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.url import URL
from app.models.url_verdict import AbuseOutbox
from app.models.url_verdict import URLVerdict
from app.observability.context import inject_context
from app.observability.metrics import abuse_checks_total


class LinkBlockedError(ValueError):
    """Deny release of a destination blocked by moderation policy."""

    pass


def enqueue_created(
    db: Session,
    code: str,
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
    created_by_user_id: str | None = None,
) -> None:
    """Stage a new assessment event alongside its link.

    Each call creates a fresh event identity and captures trace context.
    The caller commits or rolls back both rows. Publication happens later.

    Args:
        db: Session holding the uncommitted link.
        code: Globally reserved code for the worker to resolve.
        workspace_id: Tenant that owns the link.
        created_by_user_id: Human creator when known.
    """
    event = URLCreatedEvent(short_code=code, trace_context=inject_context())
    db.add(
        AbuseOutbox(
            short_code=code,
            workspace_id=workspace_id,
            created_by_user_id=created_by_user_id,
            event_id=str(event.event_id),
            trace_context=event.trace_context,
        )
    )


class LinkWarningError(ValueError):
    """Require acknowledgement of an unresolved suspicious verdict."""

    pass


def enforce(db: Session, code: str, *, acknowledged: bool = False) -> None:
    # Query every redirect, including Redis hits and single-flight waiters.
    # Never authorize a redirect based on a stale cached verdict.
    """Check the current verdict even when the destination was cached.

    A missing assessment permits navigation while work is pending.
    Reviewer decisions take precedence over automatic classifications.
    This check does not commit or grant access through other link controls.

    Args:
        db: Redirect session used to refresh any previously loaded verdict.
        code: Globally unique public link code.
        acknowledged: Whether the caller accepts a warning for this request.

    Raises:
        LinkBlockedError: The link is blocked. Its destination cache entry
            is invalidated before raising.
        LinkWarningError: An outstanding warning requires acknowledgement.
        SQLAlchemyError: The database read failed. No decision is inferred.
    """
    row = (
        db.query(URLVerdict)
        .populate_existing()
        .filter_by(short_code=code)
        .first()
    )
    if row is not None and (
        row.review_decision == "block"
        or (row.review_decision != "allow" and row.verdict == "malicious")
    ):
        invalidate_cache(code)
        raise LinkBlockedError("Link blocked by abuse review")
    if (
        row is not None
        and row.verdict == "suspicious"
        and row.review_decision != "allow"
        and not acknowledged
    ):
        raise LinkWarningError("Review the warning before continuing")


def store(db: Session, code: str, result: Assessment) -> bool:
    # Serialize with admin reviews, deletion and redirect lifecycle locks.
    """Commit the first verdict without replacing an existing review.

    Lock the link and derive ownership from its row. Duplicate deliveries
    can repeat inference but cannot replace the stored verdict. Invalidate
    the cache after committing a live link and count only new verdicts.

    Args:
        db: Worker session committed even for a missing or deleted link.
        code: Public code carried by the creation event.
        result: Validated assessment produced outside the write transaction.

    Returns:
        True only for a successful insertion. A missing, deleted or already
        assessed link returns False.

    Raises:
        SQLAlchemyError: Persistence failed. The worker must handle rollback
            and avoid acknowledging an uncommitted result.
    """
    url = db.query(URL).filter_by(short_code=code).with_for_update().first()
    if url is None or url.deleted_at is not None:
        db.commit()
        return False
    changed = db.execute(
        insert(URLVerdict)
        .values(
            short_code=code,
            workspace_id=url.workspace_id,
            created_by_user_id=url.created_by_user_id,
            **result.model_dump(),
        )
        .on_conflict_do_nothing(index_elements=[URLVerdict.short_code])
        .returning(URLVerdict.short_code)
    ).scalar_one_or_none()
    db.commit()
    # Repeated deliveries never overwrite human review or prior inference.
    invalidate_cache(code)
    if changed is not None:
        abuse_checks_total.labels(result.verdict, result.source).inc()
    return changed is not None


def review(
    db: Session,
    code: str,
    decision: str,
    reviewer: str,
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
) -> bool:
    """Commit a moderator decision and audit entry for one workspace link.

    The caller verifies platform authority and validates the decision.
    Repeated submissions replace reviewer metadata and append new audit
    entries. A successful commit precedes destination cache invalidation.

    Args:
        db: Write session shared by both updates.
        code: Link whose row is locked before checking its verdict.
        decision: Validated allow or block choice.
        reviewer: Identifier of the authorized moderator.
        workspace_id: Tenant required on both the link and verdict.

    Returns:
        False without committing for a missing, deleted or foreign link or
        absent verdict. The caller releases any lock on this path. Otherwise
        True after storing the decision.

    Raises:
        SQLAlchemyError: The read or write failed. The caller owns rollback.
    """
    url = (
        db.query(URL)
        .filter_by(short_code=code, workspace_id=workspace_id)
        .with_for_update()
        .first()
    )
    if url is None or url.deleted_at is not None:
        return False
    row = (
        db.query(URLVerdict)
        .populate_existing()
        .filter_by(short_code=code, workspace_id=workspace_id)
        .first()
    )
    if row is None:
        return False
    row.reviewed_by = reviewer
    row.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    row.review_decision = decision
    from app.services.trust import audit

    audit(
        db,
        workspace_id,
        "link.disabled" if decision == "block" else "link.allowed",
        reviewer,
        code,
        url.created_by_user_id,
    )
    db.commit()
    invalidate_cache(code)
    return True


def flagged(
    db: Session,
    limit: int,
    offset: int,
    *,
    workspace_id: str | None = DEFAULT_WORKSPACE_ID,
) -> list[dict[str, object]]:
    """Read outstanding suspicious and malicious cases in stable queue order.

    Args:
        db: Read session supplied after moderator authorization.
        limit: Maximum rows to return.
        offset: Number of matching rows to skip.
        workspace_id: Tenant filter, or None for platform-wide moderation.

    Returns:
        Oldest unreviewed cases first, breaking ties by code. Deleted links
        are omitted. Only anonymous rows carry a creation origin.

    Raises:
        SQLAlchemyError: The queue query failed.
    """
    query = (
        db.query(URLVerdict, URL.long_url, URL.created_via)
        .join(URL, URL.short_code == URLVerdict.short_code)
        .filter(
            URL.deleted_at.is_(None),
            URL.workspace_id == URLVerdict.workspace_id,
            URLVerdict.verdict.in_(["suspicious", "malicious"]),
            URLVerdict.review_decision.is_(None),
        )
    )
    if workspace_id is not None:
        query = query.filter(
            URL.workspace_id == workspace_id,
            URLVerdict.workspace_id == workspace_id,
        )
    rows = (
        query.order_by(URLVerdict.created_at, URLVerdict.short_code)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "short_code": row.short_code,
            "long_url": long_url,
            **({"created_via": "anonymous"} if origin == "anonymous" else {}),
            "verdict": row.verdict,
            "score": row.score,
            "reasons": row.reasons,
            "source": row.source,
            "model": row.model,
            "created_at": row.created_at,
        }
        for row, long_url, origin in rows
    ]
