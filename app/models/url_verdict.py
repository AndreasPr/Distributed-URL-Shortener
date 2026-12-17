"""Map the current abuse assessment and pending classification work.

Both records follow a workspace link and disappear on physical deletion.
The worker owns classification and retries.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import TIMESTAMP
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.tenant import TenantRecord
from app.models.url import Base


class URLVerdict(TenantRecord, Base):
    """Keep one classification per code alongside any human decision.

    Attributes:
        short_code: Parent code and primary key.
        verdict: Clean, suspicious or malicious classification.
        score: Required score between zero and one inclusive.
        reasons: JSON list of classification signals.
        source: Heuristic, LLM or combined assessment.
        model: Optional classifier identifier.
        created_at: Time the record was inserted.
        reviewed_by: Optional reviewer identifier.
        reviewed_at: Optional time of human review.
        review_decision: Allow or block when a decision exists.
    """

    __tablename__ = "url_verdicts"
    __table_args__ = (
        CheckConstraint(
            "verdict IN ('clean', 'suspicious', 'malicious')", name="ck_verdict"
        ),
        CheckConstraint("score >= 0 AND score <= 1", name="ck_verdict_score"),
        CheckConstraint(
            "source IN ('heuristic', 'llm', 'combined')",
            name="ck_verdict_source",
        ),
        CheckConstraint(
            "review_decision IS NULL OR review_decision IN ('allow', 'block')",
            name="ck_review_decision",
        ),
    )
    short_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("urls.short_code", ondelete="CASCADE"),
        primary_key=True,
    )
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasons: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    model: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now(), nullable=False
    )
    reviewed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    review_decision: Mapped[str | None] = mapped_column(
        String(8), nullable=True
    )


class AbuseOutbox(TenantRecord, Base):
    """Represent pending abuse work for a single workspace link.

    Attributes:
        short_code: Primary key allowing only one row per parent code.
        event_id: Unique identifier for the work item.
        trace_context: Required propagation headers stored as JSON.
        created_at: Time the work entered the outbox.
    """

    __tablename__ = "abuse_outbox"
    short_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("urls.short_code", ondelete="CASCADE"),
        primary_key=True,
    )
    event_id: Mapped[str] = mapped_column(
        String(36), nullable=False, unique=True
    )
    trace_context: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now(), nullable=False
    )
