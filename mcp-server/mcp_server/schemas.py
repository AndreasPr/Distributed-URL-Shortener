"""Separate strict client input from projected project responses.

Only concrete input schemas are advertised during discovery. Keep their
documentation in comments to preserve the generated client contract. Output
projections ignore extra upstream fields.
"""

from datetime import datetime
from datetime import timezone
from typing import Annotated
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator
from pydantic import HttpUrl

Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,32}$", max_length=32)]


class Input(BaseModel):
    """Reject unexpected arguments and implicit coercion in tool inputs."""

    model_config = ConfigDict(extra="forbid", strict=True)


# Address a link by its bounded code without accepting a URL path.
class CodeInput(Input):
    short_code: Code


# Accept a destination with an optional alias and future expiry.
class CreateInput(Input):
    long_url: HttpUrl = Field(max_length=2048)
    custom_alias: (
        Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{3,32}$")] | None
    ) = None
    expires_at: datetime | None = None

    @field_validator("long_url")
    @classmethod
    def no_credentials(cls, value: HttpUrl) -> HttpUrl:
        """Reject embedded credentials before sending a destination to the API.

        Args:
            value: Parsed HTTP or HTTPS destination.

        Returns:
            The original validated destination.

        Raises:
            ValueError: The authority includes a username or password.
        """
        if value.username is not None or value.password is not None:
            raise ValueError("URL credentials forbidden")
        return value

    @field_validator("expires_at")
    @classmethod
    def future(cls, value: datetime | None) -> datetime | None:
        """Require a future expiry with a time zone when supplied.

        Args:
            value: Parsed expiration instant or an omitted expiry.

        Returns:
            The supplied instant unchanged, including None.

        Raises:
            ValueError: The instant lacks a time zone or is no longer future.
        """
        if value and (
            value.tzinfo is None or value <= datetime.now(timezone.utc)
        ):
            raise ValueError("Expiry must be a future timezone-aware timestamp")
        return value


# Bound moderation pagination before requesting any records.
class ListInput(Input):
    limit: int = Field(20, ge=1, le=50)
    offset: int = Field(0, ge=0, le=10000)


# Pair one validated code with an explicit moderation decision.
class ReviewInput(CodeInput):
    decision: Literal["allow", "block"]


# Limit activity requests to a bounded window of completed minutes.
class SignalsInput(CodeInput):
    window_minutes: int = Field(60, ge=1, le=60)


# Restrict outbound reports to a code and an allowed decision.
class SlackInput(CodeInput):
    # Do not accept arbitrary reports, Slack markup or URL text from tools.
    decision: Literal["allow", "block"]


# Commit lookup takes its repository from configuration alone.
class EmptyInput(Input):
    pass


class Output(BaseModel):
    # Upstream fields outside the contract are discarded, never forwarded.
    """Discard undeclared upstream fields when projecting tool responses."""
    model_config = ConfigDict(extra="ignore")


class Created(Output):
    """Limit creation results to the public code.

    Attributes:
        short_code: Validated link identifier used by subsequent tools.
    """

    short_code: Code


class AnalyticsResult(Created):
    """Bound the timestamp list while retaining the reported click count.

    Attributes:
        total_clicks: Nonnegative aggregate from the API.
        timestamps: At most 1,000 parsed click times.
    """

    total_clicks: int = Field(ge=0)
    timestamps: list[datetime] = Field(max_length=1000)


class StatusResult(Created):
    """Represent lifecycle and review state without visiting the link.

    Attributes:
        status: Current availability category.
        expires_at: Expiration instant or None for no expiry.
        verdict: Pending or completed assessment.
    """

    status: Literal["active", "deleted", "expired", "blocked"]
    expires_at: datetime | None
    verdict: Literal["pending", "clean", "suspicious", "malicious"]


class FlaggedResult(Created):
    """Project a moderation candidate without its destination URL.

    Attributes:
        verdict: Reviewable risk category.
        score: Normalized risk score.
        reasons: Bounded list of short evidence labels.
        source: Classification method.
        created_at: Timestamp supplied by the moderation API.
    """

    verdict: Literal["suspicious", "malicious"]
    score: float = Field(ge=0, le=1)
    reasons: list[Annotated[str, Field(max_length=64)]] = Field(max_length=16)
    source: Literal["heuristic", "llm", "combined"]
    created_at: datetime


class SourceStates(Output):
    """Keep unavailable measurements distinct from successful reads.

    Attributes:
        analytics: Completion state of the click query.
        rate_limits: Completion state of the rejection query.
    """

    analytics: Literal["ok", "failed", "skipped"]
    rate_limits: Literal["ok", "failed", "skipped"]


class SignalsResult(Created):
    """Validate one completed activity window and its partial results.

    Attributes:
        window_minutes: Duration requested for the code.
        window_start: Start of the measurement window.
        window_end: End of the measurement window.
        click_count: Observed clicks when available.
        click_velocity: Current rate when available.
        rolling_average_velocity: Baseline rate when available.
        rate_limit_rejections: Recorded rejections when available.
        sources_status: Separate availability for each source.
        coverage: Marker for best-effort completed minutes and asynchronous
            clicks.
    """

    window_minutes: int = Field(ge=1, le=60)
    window_start: datetime
    window_end: datetime
    click_count: int | None = Field(ge=0)
    click_velocity: float | None = Field(ge=0)
    rolling_average_velocity: float | None = Field(ge=0)
    rate_limit_rejections: int | None = Field(ge=0)
    sources_status: SourceStates
    coverage: Literal[
        "best_effort_since_deployment; completed_minutes; async_clicks"
    ]
