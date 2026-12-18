"""Represent source failures for callers that need structured details.

These objects retain supplied text. The MCP dispatcher uses its own public
error codes and does not expose this representation.
"""

from typing import Any


class SourceError(Exception):
    # Each source supplies its own unstructured error details.
    """Keep source-specific diagnostic context for internal consumers.

    Attributes:
        source: Origin of the failure.
        message: Text supplied by the caller.
        details: Optional diagnostic payload retained by reference.
    """

    def __init__(
        self, source: str, message: str, details: Any | None = None
    ) -> None:
        """Attach diagnostic context without formatting or redacting it.

        Args:
            source: Failing component.
            message: Exception message.
            details: Optional source-specific context.
        """
        self.source = source
        self.message = message
        self.details = details
        super().__init__(message)

    def to_dict(self) -> dict[str, object]:
        """Return the original fields without copying nested details."""
        return {
            "source": self.source,
            "message": self.message,
            "details": self.details,
        }
