"""Select the transport for a publisher or consumer.

Adapter imports are deferred until selection. Connection ownership and
delivery policy belong to the caller and the chosen adapter.
"""

from app.core.config import settings
from app.events.base import EventBus


def create_event_bus() -> EventBus:
    """Build an independent adapter for the configured event bus.

    Returns:
        A fresh Kafka, Redis Streams or process-local bus.

    Raises:
        ValueError: The configured transport is unknown.
    """
    if settings.EVENT_BUS == "kafka":
        from app.events.kafka import KafkaEventBus

        return KafkaEventBus()
    if settings.EVENT_BUS == "redis_streams":
        from app.events.redis_streams import RedisStreamsEventBus

        return RedisStreamsEventBus()
    if settings.EVENT_BUS == "memory":
        from app.events.memory import InMemoryEventBus

        return InMemoryEventBus()
    raise ValueError("EVENT_BUS must be kafka, redis_streams or memory")
