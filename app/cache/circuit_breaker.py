"""Coordinate Redis recovery probes within one process.

The breaker records transitions and grants permits. Callers perform I/O
outside the lock and report the outcome against the permit generation.
"""

from threading import Lock
import time
from typing import Callable

from app.observability.metrics import circuit_breaker_state


class CircuitBreaker:
    """Serialize state transitions across threads without locking Redis I/O.

    Only one probe may run after cooldown. Late results from an earlier
    generation cannot close a newly opened circuit.

    Attributes:
        threshold: Failures required to trip a closed circuit.
        cooldown: Seconds to wait before admitting a probe.
        clock: Time source in seconds, monotonic by default.
        state: Numeric state shared with the monitoring gauge.
    """

    def __init__(
        self,
        threshold: int = 3,
        cooldown: float = 5.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Start closed with no outstanding failures.

        Args:
            threshold: Consecutive failures allowed before opening at the limit.
            cooldown: Delay in seconds after opening.
            clock: Callable supplying elapsed time in seconds.
        """
        self.threshold = threshold
        self.cooldown = cooldown
        self.clock = clock
        self._lock = Lock()
        self._state = 0  # closed=0, open=1, half-open=2
        self._failures = 0
        self._opened_at = 0.0
        self._generation = 0

    @property
    def state(self) -> int:
        """Read the locked state (0 closed, 1 open, 2 probing)."""
        with self._lock:
            return self._state

    def permit(self) -> int | None:
        """Reserve the recovery probe if the cooldown has elapsed.

        Returns:
            A generation to pass to success or failure, or None when callers
            should bypass Redis because the circuit is open or probing.
        """
        with self._lock:
            if self._state == 1:
                if self.clock() - self._opened_at < self.cooldown:
                    return None
                self._state = 2
                self._generation += 1
                circuit_breaker_state.set(2)
                return self._generation
            if self._state == 2:
                return None  # Only one recovery probe may be in flight.
            return self._generation

    def success(self, generation: int) -> None:
        """Clear failures and close the circuit after a current probe succeeds.

        Args:
            generation: Permit returned before I/O. Stale outcomes are ignored.
        """
        with self._lock:
            if generation != self._generation:
                return
            self._failures = 0
            if self._state == 2:
                self._generation += 1
            self._state = 0
            circuit_breaker_state.set(0)

    def failure(self, generation: int, *, immediate: bool = False) -> None:
        """Count a current failure and reopen immediately on a failed probe.

        Args:
            generation: Permit for this attempt, ignored after a transition.
            immediate: Open without waiting for the normal threshold.
        """
        with self._lock:
            if generation != self._generation:
                return
            self._failures += 1
            if (
                immediate
                or self._state == 2
                or self._failures >= self.threshold
            ):
                self._state = 1
                self._opened_at = self.clock()
                self._generation += 1
                circuit_breaker_state.set(1)
