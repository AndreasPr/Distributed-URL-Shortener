"""Coalesce overlapping loads for the same cache key.

A completed result lives only as long as its waiting callers need it.
Separate processes do not share these futures.
"""

from concurrent.futures import Future
from concurrent.futures import TimeoutError
from threading import Lock
from typing import Callable
from typing import Generic
from typing import TypeVar

from app.observability.metrics import cache_lock_wait_total

T = TypeVar("T")


class SingleFlight(Generic[T]):
    """Coordinate waiters by key without serializing unrelated loads."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._pending: dict[str, Future[T]] = {}

    def invalidate(self, key: str) -> None:
        """Detach an in-flight load without cancelling existing waiters.

        Args:
            key: Entry whose next caller should start a fresh load.
        """
        with self._lock:
            self._pending.pop(key, None)

    def run(self, key: str, load: Callable[[], T], wait: float = 0.25) -> T:
        """Share an active load until a waiter reaches its time budget.

        Args:
            key: Identifier shared by equivalent requests.
            load: Operation safe to repeat concurrently after a timeout.
            wait: Seconds a follower will wait. The owner has no time limit.

        Returns:
            The shared result or an independent result if work is still pending
            at timeout. Each follower increments the cache wait counter.

        Raises:
            BaseException: The owner's failure reaches waiting callers. A
                fallback load propagates its own failure.
        """
        with self._lock:
            future = self._pending.get(key)
            owner = future is None
            if future is None:
                future = Future()
                self._pending[key] = future
        if not owner:
            cache_lock_wait_total.inc()
            try:
                return future.result(timeout=wait)
            except TimeoutError:
                if future.done():
                    raise
                # Availability wins over indefinite serialization of a stuck
                # load.
                return load()
        try:
            result = load()
            future.set_result(result)
            return result
        except BaseException as exc:
            # Wake waiters even on cancellation and re-raise the same failure.
            future.set_exception(exc)
            raise
        finally:
            with self._lock:
                if self._pending.get(key) is future:
                    del self._pending[key]
