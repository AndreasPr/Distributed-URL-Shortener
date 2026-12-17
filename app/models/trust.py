"""Persist moderation, accountability and public profile records.

Domain blocks and feature switches apply across workspaces. Reports and
audit entries belong to a workspace. Services decide when to enforce them.
"""

from datetime import date
from datetime import datetime

from sqlalchemy import Boolean
from sqlalchemy import Date
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import TIMESTAMP
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base
from app.models.identity import new_id
from app.models.tenant import TenantRecord


class DailyCreation(Base):
    """Track a user’s creation allowance across workspace boundaries.

    Attributes:
        user_id: Account whose removal also clears the counter.
        day: Calendar date completing the counter key.
        count: Required number charged to that day.
    """

    __tablename__ = "daily_creations"
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False)


class DeniedDomain(Base):
    """Block a destination by domain across all tenants.

    Attributes:
        domain: Host string used as the unique key.
        created_at: Time the block was recorded.
    """

    __tablename__ = "denied_domains"
    domain: Mapped[str] = mapped_column(String(253), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class AbuseReport(TenantRecord, Base):
    """Associate a category with a link in its owning workspace.

    Reports have no reporter IP or free-text field. Deleting the parent
    URL physically removes its reports.

    Attributes:
        id: Separate UUID for each submission.
        short_code: Required reference to the reported link.
        category: Classification supplied by the report flow.
        created_at: Database receipt time.
    """

    __tablename__ = "abuse_reports"
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    short_code: Mapped[str] = mapped_column(
        String(32), ForeignKey("urls.short_code", ondelete="CASCADE")
    )
    category: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class AuditLog(Base):
    """Record a workspace action even when no human actor is known.

    Attributes:
        id: Event UUID.
        workspace_id: Tenant whose removal cascades to this history.
        actor_id: Optional identifier of the initiating principal.
        subject_user_id: Optional affected account, independent of the actor.
        action: Operation recorded by the caller.
        target: Optional resource identifier.
        details: JSON context, empty by default.
        created_at: Time the action was recorded.
    """

    __tablename__ = "audit_log"
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    actor_id: Mapped[str | None] = mapped_column(String(64))
    subject_user_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class DeletedIdentity(Base):
    """Retain a global deletion marker without a live user reference.

    Attributes:
        subject_hash: Digest identifying the erased provider subject.
    """

    __tablename__ = "deleted_identities"
    subject_hash: Mapped[str] = mapped_column(String(64), primary_key=True)


class FeatureFlag(Base):
    """Store the latest global override independently of its history.

    Attributes:
        name: Unique switch name.
        enabled: Stored choice before applying environment restrictions.
        updated_at: Recorded update time, defaulting to insertion time.
        updated_by: Optional actor UUID without a user foreign key.
    """

    __tablename__ = "feature_flags"
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )
    updated_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False))


class FeatureFlagEvent(Base):
    """Record a global switch transition independently of actor lifetime.

    Attributes:
        id: Integer used to order changes within a flag.
        flag: Switch name preserved with the event.
        old_value: State before the change.
        new_value: State requested by the operator.
        reason: Required explanation of up to 200 characters.
        actor_user_id: Required UUID retained after account erasure.
        created_at: Timestamp used for retention.
    """

    __tablename__ = "feature_flag_events"
    __table_args__ = (Index("ix_feature_flag_events_flag_id", "flag", "id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flag: Mapped[str] = mapped_column(String(40), nullable=False)
    old_value: Mapped[bool] = mapped_column(Boolean, nullable=False)
    new_value: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    # Deliberately no FK: account erasure cannot mutate the audit history.
    actor_user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class BioPage(Base):
    """Hold one profile per workspace without copying link destinations.

    A shared page can outlive its creator. Publication alone does not
    establish public visibility.

    Attributes:
        id: UUID used to attach ordered links.
        workspace_id: Unique owner of this profile.
        created_by_user_id: Nullable creator UUID without a foreign key.
        handle: Globally unique public name of up to 30 characters.
        display_name: Required heading of up to 60 characters.
        bio: Profile text, empty by default and limited to 280 characters.
        theme: Required presentation choice.
        published: Requested visibility, initially false.
        disabled_at: Optional suspension time independent of publication.
        created_at: Time the page was first saved.
    """

    __tablename__ = "bio_pages"
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id"),
        unique=True,
        nullable=False,
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), nullable=True
    )
    handle: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(60), nullable=False)
    bio: Mapped[str] = mapped_column(String(280), nullable=False, default="")
    theme: Mapped[str] = mapped_column(String(30), nullable=False)
    published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    disabled_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now()
    )


class BioLink(Base):
    """Place a link once on a profile in the parent workspace.

    Deleting either parent cascades to the placement. The writer must
    check that both parents belong to the same workspace.

    Attributes:
        page_id: Profile half of the primary key.
        url_id: Destination row completing the key.
        title: Required button text, up to 60 characters.
        position: Display order within the page.
        active: Whether the placement remains enabled, initially true.
    """

    __tablename__ = "bio_links"
    page_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("bio_pages.id", ondelete="CASCADE"),
        primary_key=True,
    )
    url_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("urls.id", ondelete="CASCADE"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(60), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
