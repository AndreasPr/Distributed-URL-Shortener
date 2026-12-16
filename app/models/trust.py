"""Trust-control records. Reports intentionally contain no free text or IPs."""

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
    __tablename__ = "daily_creations"
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False)


class DeniedDomain(Base):
    __tablename__ = "denied_domains"
    domain: Mapped[str] = mapped_column(String(253), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )


class AbuseReport(TenantRecord, Base):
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
    __tablename__ = "deleted_identities"
    subject_hash: Mapped[str] = mapped_column(String(64), primary_key=True)


class FeatureFlag(Base):
    __tablename__ = "feature_flags"
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now()
    )
    updated_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False))


class FeatureFlagEvent(Base):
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
    """Presentation only; destination URLs remain exclusively in urls."""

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
