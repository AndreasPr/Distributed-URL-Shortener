"""Validate versioned envelopes for click and abuse processing.

Publishers supply identity and timing. Consumers reject missing wire fields
that constructor defaults could otherwise silently replace.
"""

from datetime import datetime
from datetime import timezone
from typing import Literal
from uuid import UUID
from uuid import uuid4

from pydantic import AwareDatetime
from pydantic import BaseModel
from pydantic import Field


# Common wire fields include a stable UUID, aware timestamp, version and trace
# carrier. Keep descriptions out of generated broker schemas.
class Event(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    occurred_at: AwareDatetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    schema_version: Literal[1] = 1
    trace_context: dict[str, str] = Field(default_factory=dict)


# The analytics worker uses the event UUID to deduplicate clicks on a code.
class ClickEvent(Event):
    event_type: Literal["url.clicked"] = "url.clicked"
    short_code: str = Field(
        min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$"
    )

    @classmethod
    def from_wire(cls, payload: bytes) -> "ClickEvent":
        """Recover a click with its original deduplication key.

        Args:
            payload: JSON bytes from the click topic.

        Returns:
            A validated click with all envelope fields supplied explicitly.

        Raises:
            ValueError: JSON, field constraints or envelope completeness
                failed.
        """
        event = cls.model_validate_json(payload)
        required = {
            "event_id",
            "event_type",
            "occurred_at",
            "schema_version",
            "trace_context",
            "short_code",
        }
        if not required <= event.model_fields_set:
            # Never generate a new UUID on redelivery of an incomplete envelope.
            raise ValueError("Incomplete event envelope")
        return event


# Preserve original bytes in base64 with their source topic, failure category
# and attempt count for inspection or replay.
class DeadLetter(Event):
    event_type: Literal["event.failed"] = "event.failed"
    source_topic: str
    payload_base64: str
    error: str
    attempts: int = 3


# Refer to the created link by code so the worker can read its current state.
class URLCreatedEvent(Event):
    event_type: Literal["url.created"] = "url.created"
    short_code: str = Field(
        min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$"
    )

    @classmethod
    def from_wire(cls, payload: bytes) -> "URLCreatedEvent":
        """Require the creation identity and timing published by the outbox.

        Args:
            payload: Raw creation record from the broker.

        Returns:
            A validated link reference for the abuse worker.

        Raises:
            ValueError: Invalid JSON, unsupported field values or missing
                required wire fields.
        """
        event = cls.model_validate_json(payload)
        if (
            not {
                "event_id",
                "event_type",
                "occurred_at",
                "schema_version",
                "short_code",
                "trace_context",
            }
            <= event.model_fields_set
        ):
            raise ValueError("Incomplete creation event")
        return event
