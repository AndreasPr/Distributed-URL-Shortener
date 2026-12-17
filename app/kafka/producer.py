"""Defer Kafka connection setup to the background publisher.

Redirect handlers can offer a code to the queue without waiting for a
broker acknowledgment. The queue does not guarantee durable delivery.
"""

from kafka import KafkaProducer

from app.core.config import settings


def create_producer() -> KafkaProducer:
    """Require acknowledgments from all in-sync replicas.

    Returns:
        A producer with a one-second blocking limit for buffer or metadata
        waits and a five-second broker request timeout.

    Raises:
        KafkaError: Broker discovery or producer initialization failed.
    """
    return KafkaProducer(
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        acks="all",
        max_block_ms=1000,
        request_timeout_ms=5000,
        api_version_auto_timeout_ms=1000,
    )


def publish_click_event(short_code: str) -> None:
    """Offer a click to the local queue without confirming delivery.

    A stopped publisher, full queue or invalid event can count as a drop
    without raising to the redirect handler.

    Args:
        short_code: Link identifier to pair with the current trace context.
    """
    # Only enqueue here: send/metadata lookup/confirmation may block on
    # the broker.
    from app.events.publisher import publisher

    publisher.enqueue(short_code)
