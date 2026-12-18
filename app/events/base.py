"""Define the synchronous boundary shared by publishers and workers.

Receipts belong to the transport. The worker decides when its database
effects are durable enough to acknowledge a batch.
"""

from dataclasses import dataclass
from typing import Protocol

from app.events.models import Event


@dataclass(frozen=True)
class Delivery:
    """Carry one raw broker record through processing and acknowledgement.

    Attributes:
        topic: Source topic or stream.
        payload: Unparsed bytes retained even for malformed events.
        receipt: Kafka offset, stream ID or local index as text.
        partition: Kafka partition, zero for unpartitioned adapters.
    """

    topic: str
    payload: bytes
    receipt: str
    partition: int = 0


class EventBus(Protocol):
    """Represent one active subscription or a synchronous publisher.

    Keep polling and acknowledgement on one consumer thread. Redelivery is
    possible after ambiguous writes or commits, so handlers must tolerate
    duplicates.
    """

    def publish(self, topic: str, event: Event) -> None:
        """Wait for acceptance off the request thread.

        Args:
            topic: Destination topic or stream.
            event: Envelope whose ID must survive retries.
        """
        ...

    def subscribe(self, topic: str, group: str) -> None:
        """Select the group whose progress subsequent polls advance.

        Args:
            topic: Source of deliveries.
            group: Independent consumer position.
        """
        ...

    def poll(self, timeout: float, limit: int) -> list[Delivery]:
        """Fetch records without confirming their effects.

        Args:
            timeout: Requested wait in seconds.
            limit: Maximum batch size requested.

        Returns:
            Deliveries with opaque receipts, possibly none.
        """
        ...

    def ack(self, messages: list[Delivery]) -> None:
        """Confirm a batch without skipping earlier partition records.

        Args:
            messages: Deliveries whose effects or diversion succeeded.
        """
        ...

    def lag(self) -> dict[str, float]:
        """Report transport-specific counts of work remaining for this group."""
        ...

    def queue_size(self, topic: str) -> float:
        """Estimate retained entries including those already processed.

        Args:
            topic: Broker queue to inspect.

        Returns:
            Entry count or Kafka offset-range upper bound.
        """
        ...

    def close(self) -> None:
        """Release adapter resources without acknowledging pending work."""
        ...
