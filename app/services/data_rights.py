"""Export account records and retire data across workspace boundaries.

These operations require authorization by the caller. They affect local
records and caches without administering the external identity provider.
"""

from datetime import timedelta
import hashlib

from sqlalchemy import delete
from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.cache.redis_client import invalidate_cache
from app.models.analytics import Analytics
from app.models.api_key import APIKey
from app.models.billing import StripeEvent
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceInvite
from app.models.identity import WorkspaceMember
from app.models.trust import AbuseReport
from app.models.trust import AuditLog
from app.models.trust import BioLink
from app.models.trust import BioPage
from app.models.trust import DailyCreation
from app.models.trust import DeletedIdentity
from app.models.trust import FeatureFlagEvent
from app.models.url import URL
from app.models.url_verdict import AbuseOutbox
from app.models.url_verdict import URLVerdict
from app.services.api_keys import utcnow


def subject_hash(subject: str) -> str:
    """Derive the stable digest used to recognize a purged subject."""
    return hashlib.sha256(subject.encode()).hexdigest()


def export_user(db: Session, user_id: str) -> dict[str, object]:
    """Collect account data across the workspaces of one authorized user.

    Args:
        db: Caller-managed session used for separate reads without a commit.
        user_id: Subject entitled to receive the export.

    Returns:
        Profile, memberships, creator-owned links and pages, key metadata
        and click times for the selected codes. Missing profile fields are
        null when the account row is absent.
    """
    user = db.get(User, user_id)
    urls = list(
        db.scalars(select(URL).where(URL.created_by_user_id == user_id))
    )
    return {
        "user": {
            "id": user_id,
            "email": user.email if user else None,
            "display_name": user.display_name if user else None,
            "created_at": user.created_at if user else None,
            "avatar_url": user.avatar_url if user else None,
            "email_verified": user.email_verified if user else None,
            "last_login_at": user.last_login_at if user else None,
        },
        "bio_pages": [
            {
                "handle": page.handle,
                "display_name": page.display_name,
                "bio": page.bio,
                "theme": page.theme,
                "published": page.published,
                "created_at": page.created_at,
                "links": [
                    {"title": link.title, "position": link.position}
                    for link in db.scalars(
                        select(BioLink)
                        .where(BioLink.page_id == page.id)
                        .order_by(BioLink.position)
                    )
                ],
            }
            for page in db.scalars(
                select(BioPage).where(BioPage.created_by_user_id == user_id)
            )
        ],
        "links": [
            {
                "short_code": row.short_code,
                "long_url": row.long_url,
                "created_via": row.created_via,
                "agent_label": row.agent_label,
                "created_at": row.created_at,
                "deleted_at": row.deleted_at,
                "expires_at": row.expires_at,
                "workspace_id": row.workspace_id,
            }
            for row in urls
        ],
        "keys": [
            {
                "id": row.id,
                "name": row.name,
                "prefix": row.prefix,
                "scopes": row.scopes,
                "revoked_at": row.revoked_at,
            }
            for row in db.scalars(
                select(APIKey).where(APIKey.created_by_user_id == user_id)
            )
        ],
        "memberships": [
            {"workspace_id": row.workspace_id, "role": row.role}
            for row in db.scalars(
                select(WorkspaceMember).where(
                    WorkspaceMember.user_id == user_id
                )
            )
        ],
        "analytics": [
            {"short_code": row.short_code, "clicked_at": row.clicked_at}
            for row in db.scalars(
                select(Analytics).where(
                    Analytics.short_code.in_([row.short_code for row in urls])
                )
            )
        ],
    }


def disable_user_links(
    db: Session, user_id: str, actor_id: str | None = None
) -> None:
    """Stage account-wide link removal and credential revocation.

    Invalidate cached codes before commit. Each call timestamps every link
    and key again. Link audits repeat, while key audits cover only keys
    that were still active at lookup.

    Args:
        db: Session the caller must commit or roll back with the account
            change. A rollback cannot restore evicted cache entries.
        user_id: Creator whose resources are disabled across tenants.
        actor_id: Optional initiator recorded in the audit trail.
    """
    from app.services.trust import audit

    for row in db.scalars(select(URL).where(URL.created_by_user_id == user_id)):
        row.deleted_at = utcnow()
        audit(
            db,
            row.workspace_id,
            "link.disabled",
            actor_id,
            row.short_code,
            user_id,
        )
        if row.short_code:
            invalidate_cache(row.short_code)
    for key in db.scalars(
        select(APIKey).where(
            APIKey.created_by_user_id == user_id, APIKey.revoked_at.is_(None)
        )
    ):
        audit(
            db, key.workspace_id, "key.revoked", actor_id, str(key.id), user_id
        )
    db.execute(
        update(APIKey)
        .where(APIKey.created_by_user_id == user_id)
        .values(revoked_at=utcnow())
    )


def purge_due(db: Session) -> int:
    """Commit one retention pass and retire eligible local accounts.

    Remove up to 500 expired anonymous links and lock up to 100 accounts
    deleted at least 30 days ago, skipping locked rows. Unpublish and detach
    pages with another active administrator or owner. Remove other pages,
    purge creator data, clear audit identifiers and retain subject digests.

    Daily usage ages out after 31 days. Reports and audit records use a
    90-day cutoff. At most 100 eligible flag events are removed per pass,
    preserving the highest event ID per flag. Reruns can drain more batches.

    Args:
        db: Operator session committed once after all cleanup. The caller
            handles rollback on failure. Cache invalidations cannot roll back.

    Returns:
        Number of accounts selected for removal, excluding other cleanup.
    """
    expired = (
        select(URL.id)
        .where(
            URL.workspace_id == ANONYMOUS_WORKSPACE_ID,
            URL.expires_at <= utcnow(),
        )
        .order_by(URL.expires_at)
        .limit(500)
    )
    db.execute(delete(URL).where(URL.id.in_(expired)))
    users = list(
        db.scalars(
            select(User)
            .where(User.deleted_at <= utcnow() - timedelta(days=30))
            .with_for_update(skip_locked=True)
            .limit(100)
        )
    )
    for user in users:
        for page in db.scalars(
            select(BioPage).where(BioPage.created_by_user_id == user.id)
        ):
            other_admin = db.scalar(
                select(WorkspaceMember.user_id)
                .join(User, User.id == WorkspaceMember.user_id)
                .where(
                    WorkspaceMember.workspace_id == page.workspace_id,
                    WorkspaceMember.user_id != user.id,
                    WorkspaceMember.role.in_(["admin", "owner"]),
                    User.deleted_at.is_(None),
                    User.suspended_at.is_(None),
                )
                .limit(1)
            )
            if other_admin:
                page.created_by_user_id = None
                page.published = False
            else:
                db.execute(delete(BioLink).where(BioLink.page_id == page.id))
                db.delete(page)
        db.flush()
        codes = list(
            db.scalars(
                select(URL.short_code).where(URL.created_by_user_id == user.id)
            )
        )
        for code in codes:
            if code:
                invalidate_cache(code)
        for model in (Analytics, AbuseOutbox, URLVerdict, AbuseReport):
            db.execute(delete(model).where(model.short_code.in_(codes)))
        db.execute(delete(URL).where(URL.created_by_user_id == user.id))
        db.execute(delete(APIKey).where(APIKey.created_by_user_id == user.id))
        db.execute(
            delete(DailyCreation).where(DailyCreation.user_id == user.id)
        )
        db.execute(
            delete(WorkspaceMember).where(WorkspaceMember.user_id == user.id)
        )
        db.execute(
            delete(WorkspaceInvite).where(
                or_(
                    WorkspaceInvite.created_by_user_id == user.id,
                    WorkspaceInvite.email == user.email,
                )
            )
        )
        db.execute(
            update(AuditLog)
            .where(
                or_(
                    AuditLog.actor_id == user.id,
                    AuditLog.subject_user_id == user.id,
                )
            )
            .values(actor_id=None, subject_user_id=None, target=None)
        )
        for workspace in db.scalars(
            select(Workspace).where(Workspace.slug == "personal-" + user.id)
        ):
            workspace.name = "Deleted workspace"
            workspace.slug = "deleted-" + workspace.id
        if db.get(DeletedIdentity, subject_hash(user.id)) is None:
            db.add(DeletedIdentity(subject_hash=subject_hash(user.id)))
        db.delete(user)
    db.execute(
        delete(DailyCreation).where(
            DailyCreation.day < (utcnow() - timedelta(days=31)).date()
        )
    )
    db.execute(
        delete(AbuseReport).where(
            AbuseReport.created_at < utcnow() - timedelta(days=90)
        )
    )
    db.execute(
        delete(AuditLog).where(
            AuditLog.created_at < utcnow() - timedelta(days=90)
        )
    )
    # Keep pending receipts recoverable regardless of their age.
    receipts = (
        select(StripeEvent.event_id)
        .where(
            StripeEvent.received_at < utcnow() - timedelta(days=90),
            StripeEvent.processed_at.is_not(None),
        )
        .order_by(StripeEvent.received_at, StripeEvent.event_id)
        .limit(100)
    )
    db.execute(delete(StripeEvent).where(StripeEvent.event_id.in_(receipts)))
    # Same existing 90-day audit cutoff, above the immutable 30-day DB floor.
    # A bounded batch excludes every flag's latest event, including old ones.
    latest = select(func.max(FeatureFlagEvent.id)).group_by(
        FeatureFlagEvent.flag
    )
    eligible = (
        select(FeatureFlagEvent.id)
        .where(
            FeatureFlagEvent.created_at < utcnow() - timedelta(days=90),
            FeatureFlagEvent.id.not_in(latest),
        )
        .order_by(FeatureFlagEvent.id)
        .limit(100)
    )
    db.execute(
        delete(FeatureFlagEvent).where(FeatureFlagEvent.id.in_(eligible))
    )
    db.commit()
    return len(users)
