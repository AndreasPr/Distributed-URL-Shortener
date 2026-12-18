"""Describe internal anomaly summaries and their evidence.

These records can hold destinations. The on-demand tool returns a separate
dictionary and does not publish these schemas.
"""

from pydantic import BaseModel


class AnomalyMetrics(BaseModel):
    """Collect measurements explaining an activity comparison.

    Attributes:
        short_code: Link under review.
        long_url: Optional destination for internal context.
        click_count: Observed clicks.
        click_velocity: Observed activity rate.
        rolling_average_velocity: Historical comparison when supplied.
        velocity_threshold: Boundary supplied by the caller.
        rate_limit_triggers: Count of observed triggers.
        suspected_bot_pattern: Caller assessment of automated traffic.
    """

    short_code: str
    long_url: str | None = None
    click_count: int
    click_velocity: float
    rolling_average_velocity: float | None = None
    velocity_threshold: float
    rate_limit_triggers: int
    suspected_bot_pattern: bool


class AnomalyResult(BaseModel):
    """Attach an internal decision to the evidence behind it.

    Attributes:
        short_code: Evaluated link.
        long_url: Optional destination.
        flagged: Whether the caller marked the link for review.
        reason: Explanation of the decision.
        metrics: Supporting observations.
    """

    short_code: str
    long_url: str | None = None
    flagged: bool
    reason: str
    metrics: AnomalyMetrics
