"""Map click history for per-link counts and time series.

The unique event index handles redelivery. It cannot identify duplicate
clicks that arrive without an event ID.
"""

from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import text
from sqlalchemy import TIMESTAMP
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.tenant import TenantRecord
from app.models.url import Base


class Analytics(TenantRecord, Base):
    """Record one click in the workspace of the linked URL.

    Physical URL deletion cascades to clicks. Soft deletion leaves them in
    place. Creator attribution is optional.

    Attributes:
        id: Local row number, independent of the event ID.
        short_code: Required reference to the global link code.
        clicked_at: Nullable timestamp with a database clock default.
        event_id: Globally unique when present, absent on direct inserts.
    """

    __tablename__ = "analytics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    short_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey(
            "urls.short_code",
            name="fk_analytics_short_code",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    clicked_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, server_default=func.now(), nullable=True
    )

    event_id: Mapped[str | None] = mapped_column(String, nullable=True)

    __table_args__ = (
        Index(
            "idx_analytics_short_code_clicked_at", short_code, clicked_at.desc()
        ),
        Index(
            "uq_analytics_event_id",
            event_id,
            unique=True,
            postgresql_where=text("event_id IS NOT NULL"),
            sqlite_where=text("event_id IS NOT NULL"),
        ),
    )
