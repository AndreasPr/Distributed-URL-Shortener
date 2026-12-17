"""Configure group consumption of raw Kafka records.

The worker owns decoding, dead-letter handling and offset commits.
Constructing a consumer does not start a polling loop.
"""

from kafka import KafkaConsumer

from app.core.config import settings


def create_consumer(topic: str, group: str) -> KafkaConsumer:
    """Subscribe to a topic with automatic offset commits disabled.

    Args:
        topic: Stream to poll in batches bounded by EVENT_BATCH_SIZE.
        group: Consumer group sharing partition assignments and offsets.

    Returns:
        A consumer for one polling thread. Missing offsets reset to the
        earliest available record.

    Raises:
        KafkaError: The client cannot initialize against the broker.
    """
    # Keep raw bytes so malformed JSON is handled by the worker's DLQ path.
    return KafkaConsumer(
        topic,
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        auto_offset_reset="earliest",
        group_id=group,
        enable_auto_commit=False,
        api_version_auto_timeout_ms=1000,
        request_timeout_ms=10000,
        session_timeout_ms=6000,
        heartbeat_interval_ms=2000,
        max_poll_records=settings.EVENT_BATCH_SIZE,
    )
