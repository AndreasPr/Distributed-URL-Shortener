"""Apply creator eligibility, workspace quotas and destination checks.

Callers authorize the operation and own the transaction that persists
the link, quota changes and audit entries. Host checks use configured and
stored names without fetching the destination.
"""

from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.abuse.heuristics import analyze
from app.api.principal import Principal
from app.core.config import settings
from app.models.api_key import APIKey
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceMember
from app.models.trust import AuditLog
from app.models.trust import DailyCreation
from app.models.trust import DeniedDomain
from app.models.url import URL
from app.models.url_verdict import URLVerdict
from app.services.api_keys import utcnow
from app.services.entitlements import effective_plan
from app.services.entitlements import enforce_daily
from app.services.entitlements import enforce_workspace_links


def audit(
    db: Session,
    workspace: str,
    action: str,
    actor: str | None,
    target: str | None = None,
    subject: str | None = None,
) -> None:
    """Stage one workspace audit entry in the current transaction.

    Each call adds another entry. The caller flushes and commits it with
    the operation being recorded.

    Args:
        db: Session tracking the change.
        workspace: Tenant to which the event belongs.
        action: Event category.
        actor: Initiator identifier when available.
        target: Optional reference to the affected resource.
        subject: Optional user associated with the change.
    """
    db.add(
        AuditLog(
            workspace_id=workspace,
            action=action,
            actor_id=actor,
            target=target,
            subject_user_id=subject,
            details={},
        )
    )


def creation_user(
    db: Session, principal: Principal, *, lock: bool = True
) -> User:
    """Resolve the active verified person responsible for a creation.

    For key access, look up the creator within the selected workspace.
    Refresh existing session state before checking eligibility. The caller
    still needs the membership and capacity checks for a write.

    Args:
        db: Session shared with the proposed link insertion.
        principal: Authenticated user or key with creation permission.
        lock: Request a row lock through transaction end unless previewing.

    Returns:
        The account whose daily allowance applies.

    Raises:
        HTTPException: Missing, suspended, deleted or unverified owner (403).
    """
    owner = principal.user_id
    if principal.api_key_id is not None:
        key = db.scalar(
            select(APIKey).where(
                APIKey.id == principal.api_key_id,
                APIKey.workspace_id == principal.workspace_id,
            )
        )
        owner = key.created_by_user_id if key else None
    statement = (
        select(User)
        .where(User.id == owner)
        .execution_options(populate_existing=True)
    )
    if lock:
        statement = statement.with_for_update()
    user = db.scalar(statement) if owner else None
    if user is None or user.suspended_at or user.deleted_at:
        raise HTTPException(
            403,
            detail={
                "code": "verified_owner_required",
                "message": (
                    "Creation requires an active verified user or "
                    "their API key"
                ),
            },
        )
    if not user.email_verified:
        raise HTTPException(
            403,
            detail={
                "code": "email_unverified",
                "message": "Verify your email before creating links",
            },
        )
    return user


def consume_creation(db: Session, user: User, workspace_id: str) -> None:
    """Stage the daily charge for a single workspace insertion.

    Args:
        db: Write session that must commit the charge with the link.
        user: Verified creator whose row the caller locked first.
        workspace_id: Destination workspace for the new link.

    Raises:
        HTTPException: Membership, workspace or capacity check failed.
    """
    consume_creations(db, user, workspace_id, 1)


def consume_creations(
    db: Session, user: User, workspace_id: str, count: int
) -> None:
    """Check a batch under the workspace lock and stage its daily charge.

    The per-person count spans workspaces for the UTC day. Workspace stock
    includes archived and expired links until deletion. Repeated successful
    calls charge again. Roll back with the inserts if creation fails.

    Args:
        db: Session holding the creator lock before taking the workspace lock.
        user: Verified creator or key owner.
        workspace_id: Tenant that must permit the user to create links.
        count: Positive number of proposed additions.

    Raises:
        ValueError: The batch contains fewer than one addition.
        HTTPException: Missing workspace (404), insufficient membership (403),
            daily exhaustion (429) or workspace capacity exceeded (402).
    """
    if count < 1:
        raise ValueError("Creation count must be positive")
    # Caller holds user row lock, then workspace lock. Count and INSERT
    # commit together.
    workspace = db.scalar(
        select(Workspace).where(Workspace.id == workspace_id).with_for_update()
    )
    if workspace is None:
        raise HTTPException(404, "Workspace not found")
    membership = db.get(WorkspaceMember, (workspace_id, user.id))
    if membership is None or membership.role == "viewer":
        raise HTTPException(403, "Workspace creation permission required")
    plan = effective_plan(db, workspace)
    today = utcnow().date()
    usage = db.get(DailyCreation, (user.id, today))
    enforce_daily(plan, usage.count if usage else 0, count, utcnow())
    total = (
        db.scalar(
            select(func.count())
            .select_from(URL)
            .where(URL.workspace_id == workspace_id, URL.deleted_at.is_(None))
        )
        or 0
    )
    enforce_workspace_links(plan, total, count)
    if usage is None:
        db.add(DailyCreation(user_id=user.id, day=today, count=count))
    else:
        usage.count += count


def destination_denied(db: Session, url: str) -> bool:
    """Check a parsed host against the product domains and global denylist.

    Args:
        db: Read session for operator-managed domains.
        url: Destination whose syntax the caller has already validated.

    Returns:
        True for an exact hostname or a subdomain of a restricted entry.

    Raises:
        ValueError: The URL parser rejects a malformed authority.
    """
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    domains = (
        set(settings.PRODUCT_HOSTS)
        | {urlsplit(settings.PUBLIC_WEB_URL).hostname or ""}
        | set(db.scalars(select(DeniedDomain.domain)))
    )
    return any(
        domain and (host == domain or host.endswith("." + domain))
        for domain in domains
    )


def probation(
    db: Session, code: str, url: str, user: User, workspace: str
) -> None:
    """Stage an initial verdict for a recent creator’s higher-risk link.

    The caller commits any verdict with the new link. The heuristic pass
    makes no remote request and does not deduplicate repeated submissions.

    Args:
        db: Creation session tracking the new link.
        code: Newly reserved global code.
        url: Validated destination to analyze.
        user: Creator whose account age determines eligibility.
        workspace: Owning tenant for the potential verdict.
    """
    features = analyze(url)
    if (
        utcnow() - user.created_at < timedelta(hours=24)
        and features.score >= settings.ABUSE_GRAY_LOW
    ):
        db.add(
            URLVerdict(
                short_code=code,
                workspace_id=workspace,
                created_by_user_id=user.id,
                verdict=(
                    "malicious"
                    if features.score >= settings.ABUSE_GRAY_HIGH
                    else "suspicious"
                ),
                score=features.score,
                reasons=features.reasons,
                source="heuristic",
            )
        )
