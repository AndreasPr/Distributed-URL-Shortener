"""Deliver events through Redis Streams consumer groups.

Each adapter tracks one claim cursor. Group acknowledgement leaves stream
history intact. Retention is outside this module.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any
from typing import cast
from typing import ParamSpec
from typing import Protocol
from typing import TypeVar
from uuid import uuid4

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import ResponseError
from redis.retry import Retry

from app.cache.redis_client import read_cache
from app.core.config import settings
from app.events.base import Delivery
from app.events.models import Event

P = ParamSpec("P")
T = TypeVar("T")


def hosted_operation(fn: Callable[P, T]) -> Callable[P, T]:
    """Apply the shared Redis breaker only to combined hosted processes.

    Args:
        fn: Synchronous operation, possibly returning None.

    Returns:
        A wrapper that preserves successful results and passes through
        standalone calls.

    Raises:
        ConnectionError: The wrapped hosted call encountered degradation or an
            open circuit.
    """

    @wraps(fn)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
        if settings.APP_ROLE != "all":
            return fn(*args, **kwargs)
        result = read_cache(lambda: (fn(*args, **kwargs),))
        if result is None:
            raise ConnectionError("Redis event bus degraded")
        return result[0]

    return wrapped


class StreamClient(Protocol):
    """Describe the synchronous Redis commands used by one adapter.

    Stream IDs and fields arrive as bytes. Command replies vary by server
    version and redis-py decoding.
    """

    def xadd(self, name: str, fields: dict[str, str]) -> object:
        """Append fields under a server-assigned stream ID."""
        ...

    def xgroup_create(
        self, name: str, groupname: str, id: str, mkstream: bool
    ) -> object:
        """Initialize a group cursor, optionally creating the stream."""
        ...

    # Any covers version-dependent nested redis-py replies and metadata.
    def xautoclaim(
        self,
        name: str,
        groupname: str,
        consumername: str,
        min_idle_time: int,
        start_id: str,
        count: int,
    ) -> Any:
        """Transfer idle pending records and return the next scan cursor."""
        ...

    def xreadgroup(
        self,
        groupname: str,
        consumername: str,
        streams: dict[str, str],
        count: int,
        block: int,
    ) -> Any:
        """Block for up to the requested milliseconds for group entries."""
        ...

    def xack(self, name: str, groupname: str, *ids: str) -> object:
        """Release pending IDs for one group without trimming the log."""
        ...

    def xpending(self, name: str, groupname: str) -> dict[str, Any]:
        """Read summary counts for delivered but unconfirmed entries."""
        ...

    def xlen(self, name: str) -> int:
        """Count retained entries independently of acknowledgements."""
        ...

    def xinfo_groups(self, name: str) -> list[dict[str, Any]]:
        """Inspect the progress of every group on a stream."""
        ...

    def xgroup_destroy(self, name: str, groupname: str) -> object:
        """Remove a temporary group and its pending list."""
        ...

    def close(self) -> None:
        """Release the client connection resources."""
        ...


class RedisStreamsEventBus:
    """Recover idle deliveries before asking for new stream entries.

    Confine subscription and cursor updates to one consumer loop. Claims can
    overlap slow processing elsewhere, so repeated delivery is possible.

    Attributes:
        client: Synchronous connection owner.
        topic: Selected stream key.
        group: Active consumer group.
        consumer: Random identity for this adapter.
        cursor: Start ID for the next idle scan.
    """

    def __init__(self, client: StreamClient | None = None) -> None:
        """Prepare a new consumer identity without creating a group.

        Args:
            client: Optional synchronous client closed with this adapter. The
                default disables automatic retries.
        """
        self.client = (
            client
            if client is not None
            else cast(
                StreamClient,
                Redis.from_url(
                    settings.REDIS_URL,
                    socket_connect_timeout=0.2,
                    retry=Retry(NoBackoff(), 0),
                    socket_timeout=1.0,
                ),
            )
        )
        self.topic = ""
        self.group = ""
        self.consumer = uuid4().hex
        self.cursor = "0-0"

    @hosted_operation
    def publish(self, topic: str, event: Event) -> None:
        # No automatic trim: trimming pending records can lose unprocessed
        # events.
        """Append a JSON envelope without trimming pending records.

        Args:
            topic: Destination stream.
            event: Envelope stored in the event field.

        Raises:
            ConnectionError: The hosted circuit refused the operation.
        """
        self.client.xadd(topic, {"event": event.model_dump_json()})

    @hosted_operation
    def subscribe(self, topic: str, group: str) -> None:
        """Create a group at the beginning of retained history if absent.

        Args:
            topic: Stream to create if missing.
            group: Existing groups retain their progress.

        Raises:
            ResponseError: Redis rejected creation for a reason other than an
                existing group.
        """
        self.topic, self.group = topic, group
        try:
            self.client.xgroup_create(topic, group, id="0-0", mkstream=True)
        except ResponseError as exc:
            if not str(exc).startswith("BUSYGROUP"):
                raise

    def _decode(
        self, records: list[tuple[bytes, dict[bytes, bytes]]]
    ) -> list[Delivery]:
        """Convert stream IDs to text but leave event validation to workers.

        Args:
            records: Redis ID and field pairs.

        Returns:
            Deliveries with empty bytes for missing event fields.
        """
        return [
            Delivery(self.topic, fields.get(b"event", b""), receipt.decode())
            for receipt, fields in records
        ]

    @hosted_operation
    def poll(self, timeout: float, limit: int) -> list[Delivery]:
        """Claim idle records first, then read new entries if none returned.

        Args:
            timeout: New-read wait in seconds clamped to 1–200 milliseconds.
                Claim idle time is configured separately.
            limit: Requested count for each command.

        Returns:
            Claimed or newly delivered records awaiting explicit XACK.

        Raises:
            ConnectionError: The hosted circuit is unavailable.
        """
        claimed = self.client.xautoclaim(
            self.topic,
            self.group,
            self.consumer,
            min_idle_time=settings.EVENT_CLAIM_IDLE_MS,
            start_id=self.cursor,
            count=limit,
        )
        self.cursor = claimed[0].decode()
        if claimed[1]:
            return self._decode(claimed[1])
        records = self.client.xreadgroup(
            self.group,
            self.consumer,
            {self.topic: ">"},
            count=limit,
            block=max(1, min(200, int(timeout * 1000))),
        )
        return [
            message for _, batch in records for message in self._decode(batch)
        ]

    @hosted_operation
    def ack(self, messages: list[Delivery]) -> None:
        """Remove receipts from the pending list without deleting entries.

        Args:
            messages: Completed records from this stream and group.
        """
        if messages:
            self.client.xack(
                self.topic, self.group, *(m.receipt for m in messages)
            )

    @hosted_operation
    def lag(self) -> dict[str, float]:
        """Read independent snapshots of stream length and group progress.

        Returns:
            Pending count and retained length plus unread count for a matching
            group. Unknown Redis lag becomes NaN.
        """
        pending = self.client.xpending(self.topic, self.group)
        result = {
            "stream_length": self.client.xlen(self.topic),
            "pending": pending["pending"],
        }
        for group in self.client.xinfo_groups(self.topic):
            name = group["name"]
            if (
                name.decode() if isinstance(name, bytes) else name
            ) == self.group:
                # Redis can report unknown lag after deletions or arbitrary IDs.
                # NaN prevents an old gauge value from masquerading as current.
                result["unread"] = (
                    float(group["lag"])
                    if group.get("lag") is not None
                    else float("nan")
                )
        return result

    @hosted_operation
    def queue_size(self, topic: str) -> float:
        """Measure retained history regardless of group progress.

        Args:
            topic: Stream key to inspect.

        Returns:
            Length reported by XLEN.
        """
        return float(self.client.xlen(topic))

    def close(self) -> None:
        """Destroy temporary DLQ inspection groups only, then close Redis."""
        if self.group.startswith("dlq-inspect-"):
            self.client.xgroup_destroy(self.topic, self.group)
        self.client.close()
