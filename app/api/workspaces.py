"""Manage workspace access and the current user’s account.

The selected principal scopes resource reads. Membership changes serialize on
the workspace, while account deletion coordinates grants across tenants.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_principal
from app.api.auth import require_permission
from app.api.principal import Principal
from app.api.principal import Role
from app.db.database import get_db
from app.models.api_key import APIKey
from app.models.billing import BillingSubscription
from app.models.identity import User
from app.models.identity import Workspace
from app.models.identity import WorkspaceInvite
from app.models.identity import WorkspaceMember
from app.services.api_keys import utcnow
from app.services.data_rights import disable_user_links
from app.services.entitlements import effective_plan
from app.services.entitlements import workspace_usage
from app.services.entitlements import WorkspaceUsage
from app.services.trust import audit

router = APIRouter()


class WorkspaceCreate(BaseModel):
    """Name a workspace and choose a slug of lowercase letters, digits and
    single separating hyphens.
    """

    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(
        min_length=3, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )

    @field_validator("name")
    @classmethod
    def nonblank(cls, value: str) -> str:
        """Remove surrounding whitespace without accepting an empty name.

        Args:
            value: Length-checked workspace name.

        Returns:
            Display text with interior whitespace preserved.

        Raises:
            ValueError: The name contains only whitespace.
        """
        if not value.strip():
            raise ValueError("Name must not be blank")
        return value.strip()


class InviteCreate(BaseModel):
    """Invite an email address to a workspace. The default role is member."""

    email: str = Field(
        min_length=3, max_length=320, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    role: Role = "member"

    @field_validator("email")
    @classmethod
    def normalized(cls, value: str) -> str:
        """Case-fold the address so pending invitations share a lookup key."""
        return value.casefold()


class MemberPatch(BaseModel):
    """Identify the member and the replacement workspace role."""

    user_id: UUID
    role: Role


class RolePatch(BaseModel):
    """Choose the new role for the member named in the path."""

    role: Role


def workspace_for(
    db: Session, principal: Principal, workspace_id: UUID, *, lock: bool = False
) -> Workspace:
    """Resolve a workspace without revealing a different tenant.

    Args:
        db: Request session that holds any acquired lock.
        principal: Caller already authorized for the operation.
        workspace_id: Requested resource UUID.
        lock: Request an exclusive row lock through transaction end.

    Returns:
        The selected workspace, never a fallback tenant.

    Raises:
        HTTPException: 404 for a scope mismatch or missing row.
    """
    if str(workspace_id) != principal.workspace_id:
        raise HTTPException(404, "Workspace not found")
    stmt = select(Workspace).where(Workspace.id == principal.workspace_id)
    if lock:
        stmt = stmt.with_for_update()
    workspace = db.scalar(stmt)
    if workspace is None:
        raise HTTPException(404, "Workspace not found")
    return workspace


def serialize_workspace(
    db: Session, workspace: Workspace
) -> dict[str, str | datetime]:
    """Present the effective plan alongside workspace metadata.

    Args:
        db: Session for resolving subscription eligibility.
        workspace: Tenant row visible to the caller.

    Returns:
        Identifiers, display name, creation time and resolved plan ID and
        status. The stored plan is left unchanged.
    """
    plan = effective_plan(db, workspace)
    return {
        "id": workspace.id,
        "name": workspace.name,
        "slug": workspace.slug,
        "plan": plan.id,
        "plan_status": plan.status,
        "created_at": workspace.created_at,
    }


@router.get("/me", response_model=None)
def me(
    request: Request, principal: Principal = Depends(get_principal)
) -> dict[str, str | int | bool | list[str] | None]:
    """Show the current identity, workspace and permissions.

    \f

    Args:
        request: Supplies the route and peer for authenticated limiting.
        principal: Caller resolved from the session or key.

    Returns:
        Identifiers, role, sorted scopes and verification and platform flags.

    Raises:
        HTTPException: 429 or 503 if the peer-only principal check denies
            access.
    """
    # Peer-only cannot safely enforce a shared pre-authentication IP bucket.
    # Once authenticated, retain the auth quota separately for each principal.
    from app.core.config import settings
    from app.middleware.rate_limiter import limit_principal

    if settings.CLIENT_IP_MODE == "peer_only":
        limit_principal(
            request,
            principal.rate_identity,
            settings.AUTH_IP_RATE_CAPACITY,
            settings.AUTH_IP_RATE_REFILL,
        )
    return {
        "user_id": principal.user_id,
        "api_key_id": principal.api_key_id,
        "workspace_id": principal.workspace_id,
        "role": principal.role,
        "scopes": sorted(principal.scopes),
        "auth_method": principal.auth_method,
        "email_verified": principal.email_verified,
        "platform_admin": principal.platform_admin,
    }


@router.get("/workspaces", response_model=None)
def workspaces(
    principal: Principal = Depends(require_permission("workspaces:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, str | datetime]]:
    """List accessible workspaces in creation order.

    \f

    Args:
        principal: A user with memberships or a key bound to one workspace.
        db: Read session for the workspace and membership query.

    Returns:
        Workspace summaries ordered by creation time and then ID.
    """
    query = select(Workspace)
    if principal.user_id is not None:
        query = query.join(WorkspaceMember).where(
            WorkspaceMember.user_id == principal.user_id
        )
    else:
        query = query.where(Workspace.id == principal.workspace_id)
    rows = db.scalars(query.order_by(Workspace.created_at, Workspace.id))
    return [serialize_workspace(db, row) for row in rows]


@router.post("/workspaces", status_code=201, response_model=None)
def create_workspace(
    payload: WorkspaceCreate,
    principal: Principal = Depends(require_permission("workspaces:create")),
    db: Session = Depends(get_db),
) -> dict[str, str | datetime]:
    """Create a workspace and join it as its first owner.

    \f

    Args:
        payload: Display name and globally unique slug.
        principal: Human with workspace creation permission.
        db: Commits the workspace and owner membership together.

    Returns:
        Refreshed workspace metadata with the effective plan.

    Raises:
        HTTPException: 403 for machine access, 401 for an unavailable account
            or 409 after an integrity conflict rolls back both inserts.
    """
    if principal.auth_method != "user" or principal.user_id is None:
        raise HTTPException(403, "User authentication required")
    user = db.get(User, principal.user_id)
    if (
        user is None
        or user.suspended_at is not None
        or user.deleted_at is not None
    ):
        raise HTTPException(401, "User unavailable")
    row = Workspace(name=payload.name, slug=payload.slug)
    try:
        db.add(row)
        db.flush()
        db.add(
            WorkspaceMember(
                workspace_id=row.id, user_id=principal.user_id, role="owner"
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Workspace slug already exists") from exc
    db.refresh(row)
    return serialize_workspace(db, row)


@router.get("/workspaces/{workspace_id}/members", response_model=None)
def members(
    workspace_id: UUID,
    principal: Principal = Depends(require_permission("workspaces:read")),
    db: Session = Depends(get_db),
) -> dict[str, list[dict[str, str | datetime | None]]]:
    """List members and pending invitations for a workspace.

    \f

    Args:
        workspace_id: Workspace to inspect.
        principal: Workspace reader. Member names and email addresses require
            key management permission.
        db: Reads memberships, profiles and outstanding invitations.

    Returns:
        Members with nullable profile fields and pending invitations including
        the invited addresses.

    Raises:
        HTTPException: 404 when the selected workspace does not match.
    """
    workspace_for(db, principal, workspace_id)
    rows = db.execute(
        select(WorkspaceMember, User)
        .outerjoin(User, User.id == WorkspaceMember.user_id)
        .where(WorkspaceMember.workspace_id == principal.workspace_id)
    )
    invites = db.scalars(
        select(WorkspaceInvite).where(
            WorkspaceInvite.workspace_id == principal.workspace_id
        )
    )
    return {
        "members": [
            {
                "user_id": row.user_id,
                "role": row.role,
                "created_at": row.created_at,
                "email": (
                    user.email
                    if user and principal.allows("keys:manage")
                    else None
                ),
                "display_name": (
                    user.display_name
                    if user and principal.allows("keys:manage")
                    else None
                ),
            }
            for row, user in rows
        ],
        "pending_invites": [
            {"email": row.email, "role": row.role, "created_at": row.created_at}
            for row in invites
        ],
    }


@router.post(
    "/workspaces/{workspace_id}/members", status_code=201, response_model=None
)
def invite(
    workspace_id: UUID,
    payload: InviteCreate,
    principal: Principal = Depends(require_permission("members:manage")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Record a pending invitation without sending email.

    \f

    Args:
        workspace_id: Workspace receiving the proposed member.
        payload: Normalized email address and proposed role.
        principal: Membership manager recorded as inviter.
        db: Locks the workspace for the capacity check and commits the invite.

    Returns:
        Address, role and pending status. No membership is granted.

    Raises:
        HTTPException: Missing workspace, insufficient allowance or a duplicate
            invitation. Duplicate submissions return 409.
    """
    workspace = workspace_for(db, principal, workspace_id, lock=True)
    from app.services.entitlements import enforce_members

    if (
        db.get(WorkspaceInvite, (principal.workspace_id, payload.email))
        is not None
    ):
        raise HTTPException(409, "Invite already pending")
    enforce_members(db, workspace)
    row = WorkspaceInvite(
        workspace_id=principal.workspace_id,
        email=payload.email,
        role=payload.role,
        created_by_user_id=principal.user_id,
    )
    try:
        db.add(row)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Invite already pending") from exc
    return {"email": row.email, "role": row.role, "status": "pending"}


def change_member(
    db: Session,
    principal: Principal,
    workspace_id: UUID,
    user_id: UUID,
    role: Role | None,
) -> None:
    """Serialize role changes and removals against the last-owner check.

    Removal records a separate audit entry for each revoked key. A role change
    alone does not revoke keys.

    Args:
        db: Commits the membership change and its audit entries together.
        principal: Authorized membership manager acting in the tenant.
        workspace_id: Workspace locked before counting owners.
        user_id: Subject of the membership change.
        role: Replacement grant or None to remove the membership and revoke its
            creator’s active keys in this workspace.

    Raises:
        HTTPException: 404 for a missing workspace or membership, or 409 if the
            change would remove the final owner.
    """
    # Lock the WORKSPACE first, serializing changes to different owner rows too.
    # PostgreSQL READ COMMITTED sees the preceding writer's committed
    # owner count.
    workspace_for(db, principal, workspace_id, lock=True)
    row = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == principal.workspace_id,
            WorkspaceMember.user_id == str(user_id),
        )
    )
    if row is None:
        raise HTTPException(404, "Member not found")
    if row.role == "owner" and role != "owner":
        owners = db.scalar(
            select(func.count())
            .select_from(WorkspaceMember)
            .where(
                WorkspaceMember.workspace_id == principal.workspace_id,
                WorkspaceMember.role == "owner",
            )
        )
        if owners == 1:
            raise HTTPException(409, "Cannot remove or demote the last owner")
    if role is None:
        for key in db.scalars(
            select(APIKey).where(
                APIKey.workspace_id == principal.workspace_id,
                APIKey.created_by_user_id == str(user_id),
                APIKey.revoked_at.is_(None),
            )
        ):
            audit(
                db,
                principal.workspace_id,
                "key.revoked",
                principal.user_id,
                str(key.id),
                str(user_id),
            )
        db.execute(
            update(APIKey)
            .where(
                APIKey.workspace_id == principal.workspace_id,
                APIKey.created_by_user_id == str(user_id),
                APIKey.revoked_at.is_(None),
            )
            .values(revoked_at=utcnow())
        )
        db.delete(row)
    else:
        row.role = role
    audit(
        db,
        principal.workspace_id,
        "member.removed" if role is None else "member.role_changed",
        principal.user_id,
        str(user_id),
        str(user_id),
    )
    db.commit()


@router.patch("/workspaces/{workspace_id}/members/{user_id}", status_code=204)
def patch_member(
    workspace_id: UUID,
    user_id: UUID,
    payload: RolePatch,
    principal: Principal = Depends(require_permission("members:manage")),
    db: Session = Depends(get_db),
) -> Response:
    """Change the role of the member identified in the URL.

    \f

    Args:
        workspace_id: Tenant containing the grant.
        user_id: Member selected by the path.
        payload: Replacement role.
        principal: Caller allowed to manage membership.
        db: Session for the locked change and audit commit.

    Returns:
        An empty 204 response after the role is saved.

    Raises:
        HTTPException: 404 for a missing grant or workspace, or 409 for a
            last-owner demotion.
    """
    change_member(db, principal, workspace_id, user_id, payload.role)
    return Response(status_code=204)


@router.patch("/workspaces/{workspace_id}/members", status_code=204)
def patch_member_body(
    workspace_id: UUID,
    payload: MemberPatch,
    principal: Principal = Depends(require_permission("members:manage")),
    db: Session = Depends(get_db),
) -> Response:
    """Update a membership using the user ID in the request body.

    \f

    Args:
        workspace_id: Workspace whose ownership must be preserved.
        payload: Target account and desired role.
        principal: Membership manager for the selected workspace.
        db: Commits the role and corresponding audit event.

    Returns:
        No content after the change.

    Raises:
        HTTPException: 404 if the workspace or member is unavailable, or 409
            when another owner is needed.
    """
    change_member(db, principal, workspace_id, payload.user_id, payload.role)
    return Response(status_code=204)


@router.delete("/workspaces/{workspace_id}/members/{user_id}", status_code=204)
@router.delete("/workspaces/{workspace_id}/members", status_code=204)
def remove_member(
    workspace_id: UUID,
    user_id: UUID,
    principal: Principal = Depends(require_permission("members:manage")),
    db: Session = Depends(get_db),
) -> Response:
    """Remove a member and revoke their active keys in this workspace.

    \f

    Args:
        workspace_id: Tenant from which to remove access.
        user_id: Member UUID from the path or query parameter.
        principal: Manager authorizing removal.
        db: Handles the locked membership and key updates in one commit.

    Returns:
        An empty 204 response. A repeat finds no membership.

    Raises:
        HTTPException: 404 for a missing member or workspace, or 409 for the
            last owner.
    """
    change_member(db, principal, workspace_id, user_id, None)
    return Response(status_code=204)


class AccountDeletion(BaseModel):
    """Confirm account deletion by entering DELETE exactly."""

    confirmation: Literal["DELETE"]


@router.delete("/me", status_code=204)
def delete_account(
    payload: AccountDeletion,
    principal: Principal = Depends(require_permission("workspaces:read")),
    db: Session = Depends(get_db),
) -> Response:
    """Request account deletion and revoke access across workspaces. Transfer
    ownership of shared workspaces first.

    \f

    Args:
        payload: Validated confirmation of deletion.
        principal: Human requesting deletion of their own account.
        db: Locks the user and workspaces, then commits link disabling, key
            revocation, audit and membership removal.

    Returns:
        No content after marking the account for later purge.

    Raises:
        HTTPException: 403 for key access, 401 if already deleted or unknown,
            or 409 for stranded members or a chargeable subscription.
    """
    if principal.user_id is None:
        raise HTTPException(403, "User authentication required")
    # Creation and suspension also lock user before workspace: avoid lock
    # inversion.
    db.scalar(
        select(User)
        .where(User.id == principal.user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    memberships = list(
        db.scalars(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == principal.user_id
            )
        )
    )
    # Same workspace lock as member removal, deterministic order across
    # workspaces.
    for membership in sorted(memberships, key=lambda row: row.workspace_id):
        db.scalar(
            select(Workspace)
            .where(Workspace.id == membership.workspace_id)
            .with_for_update()
        )
        db.refresh(membership)
        if membership.role == "owner":
            owners = db.scalar(
                select(func.count())
                .select_from(WorkspaceMember)
                .where(
                    WorkspaceMember.workspace_id == membership.workspace_id,
                    WorkspaceMember.role == "owner",
                )
            )
            member_count = db.scalar(
                select(func.count())
                .select_from(WorkspaceMember)
                .where(WorkspaceMember.workspace_id == membership.workspace_id)
            )
            if owners == 1 and member_count != 1:
                db.rollback()
                raise HTTPException(
                    409,
                    "Transfer workspace ownership before deleting your account",
                )
            # Rollback disables local entitlements, not Stripe collections.
            if owners == 1 and db.scalar(
                select(BillingSubscription.workspace_id).where(
                    BillingSubscription.workspace_id == membership.workspace_id,
                    BillingSubscription.cancel_at_period_end.is_(False),
                    BillingSubscription.status.in_(
                        (
                            "active",
                            "trialing",
                            "past_due",
                            "unpaid",
                            "incomplete",
                        )
                    ),
                )
            ):
                db.rollback()
                raise HTTPException(
                    409,
                    {
                        "code": "billing_subscription_active",
                        "message": (
                            "Cancel the subscription under Billing and "
                            "Invoices, then delete your account."
                        ),
                    },
                )
    user = db.get(User, principal.user_id)
    if user is None or user.deleted_at is not None:
        raise HTTPException(401, "Invalid credentials")
    user.deleted_at = utcnow()
    disable_user_links(db, user.id, user.id)
    audit(
        db, principal.workspace_id, "account.deleted", user.id, user.id, user.id
    )
    db.execute(
        update(APIKey)
        .where(APIKey.created_by_user_id == principal.user_id)
        .values(revoked_at=utcnow())
    )
    for membership in memberships:
        db.delete(membership)
    db.commit()
    return Response(status_code=204)


@router.get("/workspaces/{workspace_id}/usage", response_model=WorkspaceUsage)
def usage(
    workspace_id: UUID,
    response: Response,
    principal: Principal = Depends(require_permission("workspaces:read")),
    db: Session = Depends(get_db),
) -> WorkspaceUsage:
    """Check workspace plan limits and current usage.

    \f

    Args:
        workspace_id: Workspace for the usage calculation.
        response: Disables caching of the returned measurements.
        principal: Reader supplying the account context for personal limits.
        db: Session for plan resolution and resource counts.

    Returns:
        Usage meters and plan declarations for the selected tenant.

    Raises:
        HTTPException: 404 if the workspace is missing or outside the current
            scope.
    """
    workspace = workspace_for(db, principal, workspace_id)
    response.headers["Cache-Control"] = "no-store"
    return workspace_usage(db, principal, workspace)


@router.get("/workspaces/{workspace_id}/bio", response_model=None)
def get_bio(
    workspace_id: UUID,
    response: Response,
    principal: Principal = Depends(require_permission("workspaces:read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Load the workspace profile for editing, including unpublished content.

    \f

    Args:
        workspace_id: Profile owner to look up.
        response: Marks the editor view as non-cacheable.
        principal: Workspace reader, independent of public visibility.
        db: Reads profile metadata and linked rows.

    Returns:
        Owner view with a null page when none has been created.

    Raises:
        HTTPException: 404 for an inaccessible workspace or 503 after a
            database failure.
    """
    from sqlalchemy.exc import SQLAlchemyError

    from app.services.bio_pages import owner_view

    response.headers["Cache-Control"] = "no-store"
    try:
        workspace_for(db, principal, workspace_id)
        return owner_view(db, principal.workspace_id)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            503, "Bio unavailable", headers={"Cache-Control": "no-store"}
        ) from None


@router.put("/workspaces/{workspace_id}/bio", response_model=None)
async def put_bio(
    workspace_id: UUID,
    request: Request,
    response: Response,
    principal: Principal = Depends(require_permission("links:manage")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Save the workspace profile and its ordered links.

    \f

    Args:
        workspace_id: Workspace whose profile will be replaced.
        request: Supplies raw profile input and attribution headers.
        response: Prevents caching the saved view.
        principal: Link manager responsible for this edit.
        db: Session passed to the profile save transaction.

    Returns:
        Saved editor view, including the resulting link placements.

    Raises:
        HTTPException: 422 for invalid input, a workspace or policy refusal, or
            503 after rolling back unexpected lookup or save failures.
    """
    from pydantic import ValidationError

    from app.services.bio_pages import BioInput
    from app.services.bio_pages import save_page

    response.headers["Cache-Control"] = "no-store"
    try:
        workspace_for(db, principal, workspace_id)
    except HTTPException:
        raise
    except Exception:
        # Hide workspace lookup failures behind the bio 503.
        db.rollback()
        raise HTTPException(
            503, "Bio unavailable", headers={"Cache-Control": "no-store"}
        ) from None
    try:
        payload = BioInput.model_validate(await request.json())
    except (ValidationError, ValueError, TypeError):
        # Never echo Pydantic input, locations or submitted presentation text.
        raise HTTPException(
            422, "Invalid bio input", headers={"Cache-Control": "no-store"}
        ) from None
    try:
        return save_page(db, principal, payload, headers=request.headers)
    except HTTPException:
        raise
    except Exception:
        # Preserve generic write failures and discard partial changes.
        db.rollback()
        raise HTTPException(
            503, "Bio unavailable", headers={"Cache-Control": "no-store"}
        ) from None
