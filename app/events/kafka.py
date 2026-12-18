"""Map event receipts to Kafka partition offsets.

Publishing waits for confirmation. Application transactions and retry policy
stay with workers, outside the Kafka commit.
"""

from typing import Any

from kafka.structs import OffsetAndMetadata
from kafka.structs import TopicPartition

from app.events.base import Delivery
from app.events.models import Event
from app.kafka.consumer import create_consumer
from app.kafka.producer import create_producer


class KafkaEventBus:
    """Own lazy Kafka clients for one publisher or consumer loop.

    Keep the consumer confined to its polling thread. Ordering is per
    partition and an uncertain commit can cause replay.

    Attributes:
        producer: Send client created on first publish.
        consumer: Group client installed by subscribe.
    """

    def __init__(self) -> None:
        """Defer broker discovery until the first send or subscription."""
        # The lazy Kafka clients lack typed send futures and poll records.
        self.producer: Any = None
        self.consumer: Any = None

    def publish(self, topic: str, event: Event) -> None:
        """Send UTF-8 JSON and wait up to five seconds on the send future.

        Args:
            topic: Destination Kafka topic.
            event: Envelope to serialize without a partition key.

        Raises:
            KafkaError: Producer setup, send or confirmation failed. A timeout
                does not prove the record was lost.
        """
        if self.producer is None:
            self.producer = create_producer()
        # This synchronous confirmation runs only in publisher/worker/CLI
        # threads.
        self.producer.send(topic, event.model_dump_json().encode()).get(
            timeout=5
        )

    def subscribe(self, topic: str, group: str) -> None:
        """Open a manual-commit consumer for one topic.

        Args:
            topic: Topic whose partitions are assigned by Kafka.
            group: Identifier used to resume committed offsets.
        """
        self.consumer = create_consumer(topic, group)

    def poll(self, timeout: float, limit: int) -> list[Delivery]:
        """Flatten partition batches while preserving order within each one.

        Args:
            timeout: Seconds converted to at least one millisecond.
            limit: Maximum records requested from Kafka.

        Returns:
            Raw values paired with their offsets and partitions.

        Raises:
            RuntimeError: No consumer has subscribed.
        """
        if self.consumer is None:
            raise RuntimeError("Subscribe before polling")
        records = self.consumer.poll(
            timeout_ms=max(1, int(timeout * 1000)), max_records=limit
        )
        return [
            Delivery(m.topic, m.value, str(m.offset), m.partition)
            for batch in records.values()
            for m in batch
        ]

    def ack(self, messages: list[Delivery]) -> None:
        """Commit one past the highest processed offset in each partition.

        Args:
            messages: Completed records with no unprocessed gaps. Empty batches
                cause no commit.

        Raises:
            RuntimeError: No consumer has subscribed.
            KafkaError: The synchronous group commit failed.
        """
        if self.consumer is None:
            raise RuntimeError("Subscribe before acknowledging")
        offsets: dict[TopicPartition, OffsetAndMetadata] = {}
        for message in messages:
            partition = TopicPartition(message.topic, message.partition)
            next_offset = int(message.receipt) + 1
            if (
                partition not in offsets
                or next_offset > offsets[partition].offset
            ):
                offsets[partition] = OffsetAndMetadata(next_offset, "", -1)
        if offsets:
            self.consumer.commit(offsets=offsets, timeout_ms=5000)

    def lag(self) -> dict[str, float]:
        """Sum uncommitted offset ranges across assigned partitions.

        Returns:
            An empty mapping before subscription. New groups count from the
            earliest retained offset in each partition.
        """
        if self.consumer is None:
            return {}
        ends = self.consumer.end_offsets(self.consumer.assignment())
        lag = 0
        for partition, end in ends.items():
            committed = self.consumer.committed(partition, timeout_ms=5000)
            if committed is None:
                # A new group starts at earliest retained data, not offset zero.
                committed = self.consumer.beginning_offsets([partition])[
                    partition
                ]
            lag += max(0, end - committed)
        return {"uncommitted": float(lag)}

    def queue_size(self, topic: str) -> float:
        """Sum retained offset ranges independently of consumer progress.

        Args:
            topic: Kafka topic to inspect.

        Returns:
            An upper bound on retained records, zero without partitions.

        Raises:
            RuntimeError: No consumer is available for metadata queries.
        """
        if self.consumer is None:
            raise RuntimeError("Subscribe before inspecting queue size")
        partitions = self.consumer.partitions_for_topic(topic) or set()
        if not partitions:
            return 0.0
        selected = [
            TopicPartition(topic, partition) for partition in partitions
        ]
        starts = self.consumer.beginning_offsets(selected)
        ends = self.consumer.end_offsets(selected)
        return float(sum(max(0, ends[p] - starts[p]) for p in selected))

    def close(self) -> None:
        """Close the consumer without auto-commit, then close the producer."""
        if self.consumer is not None:
            self.consumer.close(autocommit=False, timeout_ms=5000)
        if self.producer is not None:
            self.producer.close(timeout=5)
