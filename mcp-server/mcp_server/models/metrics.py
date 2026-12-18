"""Describe internal click, rejection and cache snapshots.

These structures accept observations from callers. They do not query the
database, compute rates or establish source availability.
"""

from pydantic import BaseModel


class ClickStats(BaseModel):
    """Group activity for one link and measurement interval.

    Attributes:
        short_code: Observed identifier.
        click_count: Clicks in the sample.
        click_velocity: Rate supplied by the source.
        timestamps: Event times as strings.
        analysis_window_minutes: Interval length in minutes.
        rolling_average_velocity: Optional baseline rate.
        long_url: Optional destination.
    """

    short_code: str
    click_count: int
    click_velocity: float
    timestamps: list[str]
    analysis_window_minutes: int
    rolling_average_velocity: float | None = None
    long_url: str | None = None


class RateLimitSignals(BaseModel):
    """Collect a caller’s interpretation of recent rate limiting.

    Attributes:
        short_code: Observed link.
        trigger_count: Reported trigger count.
        suspicious_pattern: Caller-provided suspicion indicator.
        window_minutes: Observation duration in minutes.
        recent_triggers: Recent trigger strings supplied by the caller.
    """

    short_code: str
    trigger_count: int
    suspicious_pattern: bool
    window_minutes: int
    recent_triggers: list[str]


class CacheStats(BaseModel):
    """Describe Redis availability independently of key count.

    Attributes:
        redis_available: Whether the source reports availability.
        dbsize: Optional database key count.
        short_code: Link context when the snapshot concerns one code.
    """

    redis_available: bool
    dbsize: int | None = None
    short_code: str | None = None
