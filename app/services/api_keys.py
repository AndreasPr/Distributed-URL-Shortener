"""Issue, authenticate and revoke credentials within workspace limits.

The stored digest supports lookup and the prefix identifies a key in
listings. The caller authorizes management actions and handles delivery
of the one-time secret.
"""

from datetime import datetime
from datetime import timezone
import hashlib
import hmac
import secrets

from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.api_key import APIKey
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceMember

SCOPES = {"read", "write", "admin"}
ROLE_SCOPES = {
    "viewer": {"read"},
    "member": {"read", "write"},
    "admin": SCOPES,
    "owner": SCOPES,
}


class KeyScopeError(ValueError):
    """Indicate that membership cannot authorize the requested grants."""

    pass


def utcnow() -> datetime:
    """Return UTC without timezone information for database timestamps."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_key(raw: str) -> str:
    """Return the hexadecimal SHA-256 digest of a UTF-8 credential."""
    return hashlib.sha256(raw.encode()).hexdigest()


def create_key(
    db: Session,
    name: str,
    scopes: list[str],
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
    created_by_user_id: str | None = None,
) -> tuple[APIKey, str]:
    """Issue a distinct key and commit its creation audit entry.

    Lock the workspace before checking membership and capacity. Flush to
    obtain the key ID, then commit before refreshing the row. A retry after
    a failed refresh can issue another key.

    Args:
        db: Session whose pending transaction is committed on issuance.
        name: Nonblank label of at most 100 characters before trimming.
        scopes: Nonempty grants stored once each in sorted order.
        workspace_id: Tenant authorized for key creation.
        created_by_user_id: Member whose role limits grants, or None for
            an operator-issued key without a member owner.

    Returns:
        Refreshed metadata and the only copy of the full credential.

    Raises:
        KeyScopeError: The creator lacks membership or sufficient grants.
        ValueError: Invalid name, scopes, missing or protected workspace.
        HTTPException: The workspace has reached its active key limit.
    """
    if not name.strip() or len(name) > 100:
        raise ValueError("Key name must contain 1–100 characters")
    if not scopes or not set(scopes) <= SCOPES:
        raise ValueError("Choose at least one scope: read, write, admin")
    workspace = db.scalar(
        select(Workspace).where(Workspace.id == workspace_id).with_for_update()
    )
    if workspace is None:
        raise ValueError("Workspace not found")
    if workspace.id == ANONYMOUS_WORKSPACE_ID:
        raise ValueError("This workspace cannot be modified")
    if created_by_user_id is not None:
        # Same workspace lock as member removal: no key can be minted after
        # removal.
        db.scalar(
            select(Workspace)
            .where(Workspace.id == workspace_id)
            .with_for_update()
        )
        member = db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == created_by_user_id,
            )
        )
        if member is None or not set(scopes) <= ROLE_SCOPES[member.role]:
            raise KeyScopeError("Key scopes exceed creator membership")
    from app.services.entitlements import enforce_api_keys

    enforce_api_keys(db, workspace)
    raw = secrets.token_urlsafe(32)
    key = APIKey(
        name=name.strip(),
        workspace_id=workspace_id,
        created_by_user_id=created_by_user_id,
        key_hash=hash_key(raw),
        prefix=raw[:8],
        scopes=sorted(set(scopes)),
    )
    db.add(key)
    db.flush()
    from app.services.trust import audit

    audit(
        db,
        workspace_id,
        "key.created",
        created_by_user_id,
        str(key.id),
        created_by_user_id,
    )
    db.commit()
    db.refresh(key)
    return key, raw


def authenticate(db: Session, raw: str) -> APIKey | None:
    """Check a credential against revocation and current owner permissions.

    For member keys, recheck the account and role before attempting a
    conditional last-use update. Early refusals leave the session alone.
    The update commits even if concurrent revocation wins the race.

    Args:
        db: Session dedicated to the authentication attempt.
        raw: Presented credential to digest for lookup and comparison.

    Returns:
        The accepted key with its workspace and scopes, or None on refusal.
    """
    digest = hash_key(raw)
    key = db.scalar(select(APIKey).where(APIKey.key_hash == digest))
    # Always compare a fixed-length digest, including the unknown-key path.
    valid = hmac.compare_digest(
        digest, key.key_hash if key is not None else "0" * 64
    )
    if not valid or key is None or key.revoked_at is not None:
        return None
    if key.created_by_user_id is not None:
        user = db.get(User, key.created_by_user_id)
        if (
            user is None
            or user.suspended_at is not None
            or user.deleted_at is not None
        ):
            return None
        member = db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == key.workspace_id,
                WorkspaceMember.user_id == key.created_by_user_id,
            )
        )
        if member is None or not set(key.scopes) <= ROLE_SCOPES[member.role]:
            return None
    now = utcnow()
    # Conditional update prevents a concurrent revocation from being
    # overwritten.
    changed = db.execute(
        update(APIKey)
        .where(APIKey.id == key.id, APIKey.revoked_at.is_(None))
        .values(last_used_at=now)
        .returning(APIKey.id)
    ).scalar_one_or_none()
    db.commit()
    return key if changed is not None else None


def list_keys(
    db: Session, *, workspace_id: str = DEFAULT_WORKSPACE_ID
) -> list[dict[str, object]]:
    """Read active and revoked key metadata without revealing digests.

    Args:
        db: Read session left under caller control.
        workspace_id: Tenant whose keys the caller may manage.

    Returns:
        Rows in ID order with prefixes, grants and ISO lifecycle timestamps.
    """
    return [
        {
            "id": key.id,
            "name": key.name,
            "prefix": key.prefix,
            "scopes": key.scopes,
            "created_at": key.created_at.isoformat(),
            "revoked_at": (
                key.revoked_at.isoformat() if key.revoked_at else None
            ),
            "last_used_at": (
                key.last_used_at.isoformat() if key.last_used_at else None
            ),
        }
        for key in db.scalars(
            select(APIKey)
            .where(APIKey.workspace_id == workspace_id)
            .order_by(APIKey.id)
        )
    ]


def revoke_key(
    db: Session,
    key_id: int,
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
    actor_id: str | None = None,
) -> bool:
    """Revoke a workspace key and audit the first observed transition.

    Args:
        db: Session committed only when the loaded key was active.
        key_id: Numeric key identifier.
        workspace_id: Authorized tenant, also used to scope the lookup.
        actor_id: Optional identity to record alongside the key owner.

    Returns:
        True for an existing key, including a previously revoked one.
        A missing or foreign key returns False.
    """
    key = db.scalar(
        select(APIKey).where(
            APIKey.id == key_id, APIKey.workspace_id == workspace_id
        )
    )
    if key is None:
        return False
    if key.revoked_at is None:
        key.revoked_at = utcnow()
        from app.services.trust import audit

        audit(
            db,
            workspace_id,
            "key.revoked",
            actor_id,
            str(key.id),
            key.created_by_user_id,
        )
        db.commit()
    return True
