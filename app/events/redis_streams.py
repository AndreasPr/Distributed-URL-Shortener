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
    (
        "Synchronous subset; redis-py stubs also include "
        "async command return types."
    )

    def xadd(self, name: str, fields: dict[str, str]) -> object: ...

    def xgroup_create(
        self, name: str, groupname: str, id: str, mkstream: bool
    ) -> object: ...

    def xautoclaim(
        self,
        name: str,
        groupname: str,
        consumername: str,
        min_idle_time: int,
        start_id: str,
        count: int,
    ) -> Any: ...

    def xreadgroup(
        self,
        groupname: str,
        consumername: str,
        streams: dict[str, str],
        count: int,
        block: int,
    ) -> Any: ...

    def xack(self, name: str, groupname: str, *ids: str) -> object: ...

    def xpending(self, name: str, groupname: str) -> dict[str, Any]: ...

    def xlen(self, name: str) -> int: ...

    def xinfo_groups(self, name: str) -> list[dict[str, Any]]: ...

    def xgroup_destroy(self, name: str, groupname: str) -> object: ...

    def close(self) -> None: ...


class RedisStreamsEventBus:

    def __init__(self, client: StreamClient | None = None) -> None:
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
        self.client.xadd(topic, {"event": event.model_dump_json()})

    @hosted_operation
    def subscribe(self, topic: str, group: str) -> None:
        self.topic, self.group = topic, group
        try:
            self.client.xgroup_create(topic, group, id="0-0", mkstream=True)
        except ResponseError as exc:
            if not str(exc).startswith("BUSYGROUP"):
                raise

    def _decode(self, records: Any) -> list[Delivery]:
        return [
            Delivery(self.topic, fields.get(b"event", b""), receipt.decode())
            for receipt, fields in records
        ]

    @hosted_operation
    def poll(self, timeout: float, limit: int) -> list[Delivery]:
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
        if messages:
            self.client.xack(
                self.topic, self.group, *(m.receipt for m in messages)
            )

    @hosted_operation
    def lag(self) -> dict[str, float]:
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
        return float(self.client.xlen(topic))

    def close(self) -> None:
        if self.group.startswith("dlq-inspect-"):
            self.client.xgroup_destroy(self.topic, self.group)
        self.client.close()
