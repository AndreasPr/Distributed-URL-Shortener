"""Define the synchronous contract for structured model replies.

Callers supply a Pydantic schema. Adapters validate output and report
usage separately from the domain decision. Transport details stay in
the provider implementation.
"""

from dataclasses import dataclass
from typing import Generic
from typing import Protocol
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Signal a provider failure that the classifier can route to review."""

    pass


class HTTPError(LLMError):
    """Report an unsuccessful HTTP status without copying the response body.

    Attributes:
        status_code: Numeric upstream status available for error handling.
    """

    def __init__(self, status_code: int) -> None:
        """Build a diagnostic message from the numeric status alone."""
        self.status_code = status_code
        super().__init__(f"LLM HTTP {status_code}")


class NotConfigured(LLMError):
    """Indicate disabled inference or an unusable provider configuration."""

    pass


class BudgetExceeded(LLMError):
    """Refuse an attempt when the current daily allowance is exhausted."""

    pass


class LLMTimeout(LLMError):
    """Indicate that admission or a provider request exceeded its wait."""

    pass


class InvalidOutput(LLMError):
    """Reject a response envelope or prediction that cannot be validated."""

    pass


@dataclass(frozen=True)
class Metadata:
    """Record the cost information available for one logical classification.

    Attributes:
        provider: Adapter name used for metrics.
        model: Configured model identifier.
        latency_ms: Elapsed milliseconds including admission and retries.
        input_tokens: Reported input usage, or None if unavailable.
        output_tokens: Reported output usage, or None if unavailable.
    """

    provider: str
    model: str
    latency_ms: float
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class Classification(Generic[T]):
    """Pair a validated result with observations from the same call.

    Attributes:
        value: Instance of the caller’s requested schema.
        metadata: Provider identity, elapsed time and reported usage.
    """

    value: T
    metadata: Metadata


class LLMProvider(Protocol):
    """Allow real and offline adapters to supply typed predictions."""

    def classify_json(
        self, system_prompt: str, user_content: str, schema: type[T]
    ) -> Classification[T]:
        """Request a prediction conforming to the caller’s schema.

        Args:
            system_prompt: Instructions supplied by the application.
            user_content: Data selected by the caller for classification.
            schema: Model used to validate the returned JSON.

        Returns:
            A validated prediction with timing and available usage details.

        Raises:
            LLMError: Admission, transport or output validation failed.
        """
        ...
