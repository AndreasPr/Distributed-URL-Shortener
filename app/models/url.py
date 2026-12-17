"""Map short-code reservations and searchable labels.

The database reserves codes globally. A timestamp changes link state
without releasing a reservation or authorizing a redirect.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import TIMESTAMP
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base
from app.models.tenant import TenantRecord


class URL(TenantRecord, Base):
    """Bind a workspace destination to its redirect and management state.

    A missing creator is allowed. Archival, expiry and soft deletion are
    independent, and none removes the underlying row.

    Attributes:
        id: Internal identifier used by tags and profile placements.
        short_code: Nullable, globally unique when set.
        long_url: Required destination.
        created_at: Nullable timestamp defaulting to database time.
        created_via: Human, API, agent or anonymous origin when known.
        agent_label: Optional self-reported client label.
        title: Optional dashboard label of up to 120 characters.
        password_hash: Null for an unprotected link.
        password_set_at: Optional time of the password change.
        archived_at: Set when the link is paused.
        expires_at: Optional deadline for redirects.
        deleted_at: Soft deletion time, null on undeleted links.
        created_by: Optional creator string used for key ownership checks.
    """

    __tablename__ = "urls"
    __table_args__ = (
        Index("ix_urls_workspace_deleted", "workspace_id", "deleted_at"),
        CheckConstraint(
            "created_via IN ('human', 'api', 'agent', 'anonymous')",
            name="ck_urls_created_via",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    short_code: Mapped[str | None] = mapped_column(
        String(32), unique=True, nullable=True
    )
    long_url: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, server_default=func.now(), nullable=True
    )

    created_via: Mapped[str | None] = mapped_column(String(16), nullable=True)
    agent_label: Mapped[str | None] = mapped_column(String(40), nullable=True)

    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    password_set_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    archived_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(String, nullable=True)


class LinkTag(Base):
    """Index one normalized tag per link for workspace filtering.

    Attributes:
        url_id: Parent link whose physical removal deletes the tag.
        workspace_id: Required tenant supplied by the writer.
        tag: Label of up to 32 characters, unique within the link.
    """

    __tablename__ = "link_tags"
    __table_args__ = (
        Index("ix_link_tags_workspace_tag", "workspace_id", "tag"),
    )

    url_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("urls.id", ondelete="CASCADE"), primary_key=True
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("workspaces.id"), nullable=False
    )
    tag: Mapped[str] = mapped_column(String(32), primary_key=True)
