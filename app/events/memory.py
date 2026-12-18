"""Exercise group recovery without running a broker.

All records live in one adapter instance. Closing it does not persist state
or simulate cross-process coordination.
"""

from collections import defaultdict
from threading import RLock
import time

from app.events.base import Delivery
from app.events.models import Event


class InMemoryEventBus:
    """Keep an append-only test log and one active subscription.

    Serialize subscription changes with polling externally. Lag snapshots
    are advisory and do not take the mutation lock.

    Attributes:
        messages: Retained records by topic.
        offsets: Next unread index per topic and group.
        pending: Delivered receipts awaiting confirmation per group.
        acked: History of acknowledgements including repeats.
        topic: Active source.
        group: Current consumer group.
        recovery: Pending snapshot captured on subscription.
        lock: Reentrant guard for appends, polls, acknowledgements and size
            reads.
    """

    def __init__(self) -> None:
        """Start with an empty log and no selected group."""
        self.messages: dict[str, list[Delivery]] = defaultdict(list)
        self.offsets: dict[tuple[str, str], int] = defaultdict(int)
        self.pending: dict[tuple[str, str], dict[str, Delivery]] = defaultdict(
            dict
        )
        self.acked: list[Delivery] = []
        self.topic = ""
        self.group = ""
        self.recovery: list[Delivery] = []
        self.lock = RLock()

    def publish(self, topic: str, event: Event) -> None:
        """Append a serialized event under a topic-local index.

        Args:
            topic: Local log name.
            event: Envelope encoded as JSON bytes.
        """
        self.inject(topic, event.model_dump_json().encode())

    def inject(self, topic: str, payload: bytes) -> None:
        """Append raw bytes so tests can exercise malformed deliveries.

        Args:
            topic: Local destination.
            payload: Bytes returned unchanged by polling.
        """
        with self.lock:
            self.messages[topic].append(
                Delivery(topic, payload, str(len(self.messages[topic])))
            )

    def subscribe(self, topic: str, group: str) -> None:
        """Stage the selected group’s pending deliveries for replay.

        Args:
            topic: Log to read.
            group: Offset and pending set to resume.
        """
        self.topic, self.group = topic, group
        self.recovery = list(self.pending[(topic, group)].values())

    def poll(self, timeout: float, limit: int) -> list[Delivery]:
        """Drain recovery batches before advancing the unread cursor.

        Args:
            timeout: Seconds to sleep after an empty read, without repolling.
            limit: Maximum deliveries from either source.

        Returns:
            One batch, tracked as pending until acknowledged.
        """
        with self.lock:
            key = (self.topic, self.group)
            if self.recovery:
                recovered, self.recovery = (
                    self.recovery[:limit],
                    self.recovery[limit:],
                )
                return recovered
            start = self.offsets[key]
            messages = self.messages[self.topic][start : start + limit]
            self.offsets[key] += len(messages)
            self.pending[key].update({m.receipt: m for m in messages})
        if not messages:
            time.sleep(timeout)
        return messages

    def ack(self, messages: list[Delivery]) -> None:
        """Remove pending receipts and record each acknowledgement.

        Args:
            messages: Deliveries for the active group. Repeated receipts still
                appear in the history.
        """
        with self.lock:
            for message in messages:
                self.pending[(message.topic, self.group)].pop(
                    message.receipt, None
                )
                self.acked.append(message)

    def lag(self) -> dict[str, float]:
        """Return pending and unread counts for the active subscription."""
        key = (self.topic, self.group)
        return {
            "pending": len(self.pending[key]),
            "unread": len(self.messages[self.topic]) - self.offsets[key],
        }

    def queue_size(self, topic: str) -> float:
        """Count the whole log, including acknowledged entries.

        Args:
            topic: Local log to measure.

        Returns:
            Number of deliveries retained in memory.
        """
        with self.lock:
            return float(len(self.messages[topic]))

    def close(self) -> None:
        """Leave in-memory state available for test assertions."""
        pass
