"""Map identities, tenant boundaries and grants of workspace access.

An identity can belong to several workspaces. Authentication and the
last-owner rule are enforced outside these mappings.
"""

from datetime import datetime
from typing import Literal
from uuid import uuid4

from sqlalchemy import Boolean
from sqlalchemy import CheckConstraint
from sqlalchemy import false
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import String
from sqlalchemy import TIMESTAMP
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base
import app.models.billing  # noqa: F401 - register billing metadata

DEFAULT_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
ANONYMOUS_WORKSPACE_ID = "00000000-0000-0000-0000-000000000002"
ROLES_SQL = "role IN ('owner', 'admin', 'member', 'viewer')"


def new_id() -> str:
    """Generate a random UUID string for a new application record."""
    return str(uuid4())


class User(Base):
    """Represent a provider subject independently of its memberships.

    Attributes:
        id: Provider subject as a UUID string.
        email: Required address, independent of verification status.
        email_verified: Confirmation state, initially false.
        email_verification_checked_at: Last recorded check, if any.
        display_name: Optional profile label.
        avatar_url: Optional profile image address.
        created_at: Time the local identity was provisioned.
        last_login_at: Latest recorded login, if available.
        suspended_at: Set while access is suspended.
        deleted_at: Marks a deletion request pending physical purge.
    """

    __tablename__ = "users"
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    email_verified: Mapped[bool] = mapped_column(
        Boolean, server_default=false()
    )
    email_verification_checked_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP
    )
    email: Mapped[str] = mapped_column(String(320))
    display_name: Mapped[str | None] = mapped_column(String(200))
    avatar_url: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )
    last_login_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)
    suspended_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)
    deleted_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)


class Workspace(Base):
    """Group tenant resources under a single plan.

    Attributes:
        id: Tenant UUID referenced by owned rows.
        name: Required display name, distinct from the slug.
        slug: Globally unique workspace identifier for display or lookup.
        plan: Plan identifier, defaulting to free.
        created_at: Database creation time.
    """

    __tablename__ = "workspaces"
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    plan: Mapped[str] = mapped_column(String(32), server_default="free")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class WorkspaceMember(Base):
    """Grant one role per user and workspace pair.

    Removing either parent deletes this membership.

    Attributes:
        workspace_id: Tenant granting access.
        user_id: Identity receiving access.
        role: Owner, admin, member or viewer within this workspace.
        created_at: Time the grant was recorded.
    """

    __tablename__ = "workspace_members"
    __table_args__ = (
        CheckConstraint(ROLES_SQL, name="ck_workspace_member_role"),
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role: Mapped[Literal["owner", "admin", "member", "viewer"]] = mapped_column(
        String(16)
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class WorkspaceInvite(Base):
    """Reserve one pending role per address in a workspace.

    An invitation grants no membership by itself and disappears with the
    workspace. No expiration timestamp is stored here.

    Attributes:
        workspace_id: Tenant issuing the invitation.
        email: Address forming the other half of the primary key.
        role: Proposed owner, admin, member or viewer grant.
        created_at: Time the invitation was recorded.
        created_by_user_id: Optional reference to the inviter.
    """

    __tablename__ = "workspace_invites"
    __table_args__ = (
        CheckConstraint(ROLES_SQL, name="ck_workspace_invite_role"),
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    email: Mapped[str] = mapped_column(String(320), primary_key=True)
    role: Mapped[Literal["owner", "admin", "member", "viewer"]] = mapped_column(
        String(16)
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id")
    )
