"""Assemble internal activity and review report records.

The notification adapter accepts a separate restricted input. Constructing
these richer models never sends a notification.
"""

from typing import Any

from mcp_server.models.anomaly import AnomalyResult
from mcp_server.models.commit import CommitSummary
from mcp_server.models.metrics import CacheStats
from pydantic import BaseModel


class SlackFlagReport(BaseModel):
    """Combine an anomaly with optional operational context for review.

    Attributes:
        short_code: Link identifier.
        long_url: Optional internal destination.
        reason: Review rationale.
        anomaly_metrics: Decision with supporting measurements.
        related_commit: Possible temporal association.
        cache_stats: Optional cache snapshot.
    """

    short_code: str
    long_url: str | None = None
    reason: str
    anomaly_metrics: AnomalyResult
    related_commit: CommitSummary | None = None
    cache_stats: CacheStats | None = None


class AbuseFlaggingResult(BaseModel):
    """Group internal findings separately from delivery metadata.

    Attributes:
        flagged_urls: Decisions selected for review.
        why: Explanation supplied by the reporting caller.
        related_commits: Associated revisions when available.
        slack_status: Optional notification metadata.
    """

    flagged_urls: list[AnomalyResult]
    why: str
    related_commits: list[CommitSummary] = []
    # Optional delivery metadata has no shared response schema.
    slack_status: dict[str, Any] | None = None
