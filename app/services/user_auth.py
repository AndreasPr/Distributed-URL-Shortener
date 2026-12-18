"""Provision local accounts and resolve workspace authority after login.

The caller verifies the signed identity. Stored memberships determine
roles and the trusted email state controls platform access. External
identity administration remains with the provider.
"""

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any
from uuid import NAMESPACE_URL
from uuid import uuid5

from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.api.principal import Principal
from app.core.config import settings
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceMember
from app.observability.metrics import signups_total
from app.services.email_verification import confirmed_email
from app.services.jwt_auth import InvalidToken

DEMO_USERS = {
    "owner": "00000000-0000-0000-0000-000000000010",
    "viewer": "00000000-0000-0000-0000-000000000011",
}


def insert_once(
    db: Session, model: type[User | Workspace], values: dict[str, str | bool]
) -> bool:
    """Attempt an identity or workspace insert without replacing a conflict.

    Args:
        db: PostgreSQL or SQLite session whose caller owns the transaction.
        model: Account or workspace table with a returning identifier.
        values: Initial column values for the proposed row.

    Returns:
        True if the statement returned a new ID. A uniqueness conflict
        returns False without updating the existing row.
    """
    insert = (
        pg_insert
        if db.get_bind().dialect.name == "postgresql"
        else sqlite_insert
    )
    return (
        db.execute(
            insert(model)
            .values(**values)
            .on_conflict_do_nothing()
            .returning(model.id)
        ).scalar_one_or_none()
        is not None
    )


def user_principal(
    db: Session,
    # Verified provider claims retain arbitrary nested extension fields.
    claims: dict[str, Any],
    workspace: str | None = None,
    *,
    token: str | None = None,
) -> Principal:
    """Resolve a verified subject to a stored workspace membership.

    First login stages a personal workspace and owner membership with the
    account. Commit login state and any email check reservation before the
    network call. Increment the signup counter only for a new committed
    account. A trusted reply is committed separately. A failed membership
    selection cannot undo provisioning or reset the hourly check interval.

    Args:
        db: Request session used for provisioning and membership selection.
        claims: Verified claims containing a canonical subject. Role hints
            do not grant workspace authority.
        workspace: Requested membership, otherwise prefer the personal
            workspace and break ties by workspace identifier.
        token: Optional bearer credential for hosted email confirmation.

    Returns:
        Human principal with the stored role and verified email state.
        Platform access also requires an address on the configured list.

    Raises:
        InvalidToken: Anonymous session, disabled or purged identity, or
            missing membership for the requested workspace.
        HTTPException: Provisioning a new account is paused (503).
        SQLAlchemyError: A database operation failed. The caller handles
            cleanup of any transaction still open.
    """
    if claims.get("is_anonymous") is True:
        raise InvalidToken("anonymous_session")
    subject = claims["sub"]
    from app.models.trust import DeletedIdentity
    from app.services.data_rights import subject_hash

    if db.get(DeletedIdentity, subject_hash(subject)) is not None:
        raise InvalidToken("disabled_user")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if db.get(User, subject) is None:
        from app.services.reliability import require_signup_enabled

        require_signup_enabled()
    created = insert_once(
        db,
        User,
        {
            "id": subject,
            "email": str(claims.get("email", ""))[:320],
            # Email verification is not inferred from mutable user_metadata.
            "email_verified": False,
        },
    )
    user = db.scalar(select(User).where(User.id == subject).with_for_update())
    if (
        user is None
        or user.suspended_at is not None
        or user.deleted_at is not None
    ):
        db.rollback()
        raise InvalidToken("disabled_user")
    personal_id = str(uuid5(NAMESPACE_URL, "relaymark:personal:" + subject))
    if created:
        db.add(
            Workspace(
                id=personal_id,
                name="Personal workspace",
                slug="personal-" + subject,
            )
        )
        db.flush()
        db.add(
            WorkspaceMember(
                workspace_id=personal_id, user_id=subject, role="owner"
            )
        )
        db.flush()
    user.last_login_at = now
    refresh_email = (
        settings.AUTH_MODE == "supabase"
        and token is not None
        and (
            user.email_verification_checked_at is None
            or now - user.email_verification_checked_at >= timedelta(hours=1)
        )
    )
    if refresh_email:
        # Persist the attempt before network I/O, across replicas and failures.
        # The user/workspace provisioning above remains one atomic transaction.
        user.email_verification_checked_at = now
    db.commit()
    if created:
        signups_total.inc()
    if refresh_email:
        result = confirmed_email(subject, str(token))
        if result is not None:
            user.email, user.email_verified = result
            db.commit()
    db.refresh(user)
    if user.suspended_at is not None or user.deleted_at is not None:
        raise InvalidToken("disabled_user")
    query = select(WorkspaceMember).where(WorkspaceMember.user_id == subject)
    if workspace:
        query = query.where(WorkspaceMember.workspace_id == workspace)
    else:
        # Prefer the personal workspace; deterministic fallback for
        # demo/shared users.
        query = query.order_by(
            (WorkspaceMember.workspace_id == personal_id).desc(),
            WorkspaceMember.workspace_id,
        )
    membership = db.scalar(query.limit(1))
    if membership is None:
        db.rollback()
        raise InvalidToken("workspace_membership")
    principal = Principal(
        user_id=subject,
        workspace_id=membership.workspace_id,
        role=membership.role,
        scopes=frozenset(),
        auth_method="user",
        email_verified=user.email_verified,
        platform_admin=user.email_verified
        and user.email.lower() in settings.PLATFORM_ADMIN_EMAILS,
    )
    db.commit()
    return principal


def seed_demo_users(db: Session) -> None:
    # The demo's seeded links and API keys already belong to this workspace.
    """Ensure local owner and viewer accounts exist in the legacy workspace.

    Only newly inserted users receive membership rows. Reruns mark the
    accounts verified without repairing or changing existing memberships.

    Args:
        db: Local setup session committed once after processing both users.
    """
    insert_once(
        db,
        Workspace,
        {
            "id": DEFAULT_WORKSPACE_ID,
            "name": "Legacy workspace",
            "slug": "legacy",
        },
    )
    for role, subject in DEMO_USERS.items():
        if insert_once(
            db,
            User,
            {
                "id": subject,
                "email": f"{role}@example.test",
                "email_verified": True,
            },
        ):
            db.add(
                WorkspaceMember(
                    workspace_id=DEFAULT_WORKSPACE_ID,
                    user_id=subject,
                    role=role,
                )
            )
        db.execute(
            update(User).where(User.id == subject).values(email_verified=True)
        )
    db.commit()
