"""Start hosted workers after preparation and restart failed consumers.

Daemon threads keep preparation and broker retries off request threads.
Shutdown uses cooperative signalling and cannot forcibly end blocked I/O.
"""

from collections.abc import Callable
import logging
import math
from threading import Event
from threading import Lock
from threading import Thread
import time
from typing import Protocol

from app.observability.metrics import hosted_shutdown_timeouts_total
from app.observability.metrics import hosted_worker_alive
from app.observability.metrics import hosted_worker_healthy
from app.observability.metrics import hosted_worker_lag
from app.observability.metrics import hosted_worker_restarts_total

logger = logging.getLogger(__name__)


class Consumer(Protocol):
    """Expose progress to the process supervisor without sharing sessions.

    Attributes:
        stop: Event checked by the consumer loop.
        last_success: Monotonic seconds at last progress.
        lag_value: Estimated records remaining or NaN.
    """

    stop: Event
    last_success: float
    lag_value: float

    def run(self) -> None:
        """Run until shutdown or an unrecovered failure."""
        ...


class Supervisor:
    """Coordinate preparation and one restart loop per named consumer.

    Use one lifecycle per instance. A lock protects membership and shutdown
    signalling. Worker progress readings are approximate.

    Attributes:
        factories: Constructors keyed by worker name.
        prepare: Prerequisite retried before any consumer starts.
        backoff: Initial retry delay in seconds.
        cap: Maximum retry delay in seconds.
        stop: Shared signal interrupting supervisor waits.
        ready: Preparation completed, regardless of worker health.
        lock: Guard for worker and thread maps.
        workers: Currently registered consumers.
        threads: Restart loops by worker name.
        bootstrap: Preparation and monitoring thread.
    """

    def __init__(
        self,
        factories: dict[str, Callable[[], Consumer]],
        prepare: Callable[[], None] = lambda: None,
        backoff: float = 0.5,
        cap: float = 30,
    ) -> None:
        """Allocate lifecycle state without starting threads.

        Args:
            factories: Callables returning independently owned consumers.
            prepare: Retryable prerequisite such as database migration.
            backoff: First retry delay in seconds.
            cap: Upper bound on each retry wait in seconds.
        """
        self.factories, self.prepare = factories, prepare
        self.backoff, self.cap = backoff, cap
        self.stop = Event()
        self.ready = Event()
        self.lock = Lock()
        self.workers: dict[str, Consumer] = {}
        self.threads: dict[str, Thread] = {}
        self.bootstrap: Thread | None = None

    def start(self) -> None:
        """Launch the bootstrap daemon once from the process lifecycle."""
        self.bootstrap = Thread(
            target=self._prepare, daemon=True, name="hosted-startup"
        )
        self.bootstrap.start()

    def _prepare(self) -> None:
        """Retry preparation with capped backoff before starting consumers.

        A stop during preparation prevents worker launch. After startup
        refresh the health gauges every quarter second until signalled.
        """
        attempt = 0
        while not self.stop.is_set():
            try:
                self.prepare()
                break
            except Exception as exc:
                # Retry migration startup without terminating the supervisor.
                logger.error(
                    "Hosted migration unavailable (%s)", type(exc).__name__
                )
                self.stop.wait(
                    min(self.cap, self.backoff * 2 ** min(attempt, 10))
                )
                attempt += 1
        with self.lock:
            if self.stop.is_set():
                return
            self.ready.set()
            for name, factory in self.factories.items():
                thread = Thread(
                    target=self._run,
                    args=(name, factory),
                    daemon=True,
                    name=name,
                )
                self.threads[name] = thread
                thread.start()
        while not self.stop.wait(0.25):
            self.snapshot()

    def _run(self, name: str, factory: Callable[[], Consumer]) -> None:
        """Reconstruct a stopped consumer unless shutdown is in progress.

        Count restarts after failures and normal returns. A run lasting at
        least a minute resets the exponential delay.

        Args:
            name: Fixed worker label.
            factory: Constructor invoked on the consumer thread.
        """
        attempt = 0
        while not self.stop.is_set():
            started = time.monotonic()
            try:
                worker = factory()
                with self.lock:
                    self.workers[name] = worker
                    if self.stop.is_set():
                        worker.stop.set()
                worker.run()
            except Exception as exc:
                # Restart a crashed consumer independently of redirect traffic.
                logger.warning(
                    "Hosted consumer stopped (%s, %s)", name, type(exc).__name__
                )
            finally:
                with self.lock:
                    self.workers.pop(name, None)
                hosted_worker_alive.labels(name).set(0)
                hosted_worker_healthy.labels(name).set(0)
            if self.stop.is_set():
                return
            hosted_worker_restarts_total.labels(name).inc()
            if time.monotonic() - started >= 60:
                attempt = 0
            self.stop.wait(min(self.cap, self.backoff * 2 ** min(attempt, 10)))
            attempt += 1

    def snapshot(self) -> dict[str, dict[str, float | bool | None]]:
        """Update Prometheus gauges and return process-local worker status.

        Returns:
            Per-worker liveness, progress within the last 15 seconds and finite
            lag. Stale or unknown lag becomes None in the response and NaN in
            the gauge.
        """
        result: dict[str, dict[str, float | bool | None]] = {}
        with self.lock:
            for name in self.factories:
                worker = self.workers.get(name)
                alive = worker is not None
                healthy = (
                    alive and time.monotonic() - worker.last_success < 15
                    if worker
                    else False
                )
                lag = worker.lag_value if healthy and worker else float("nan")
                hosted_worker_alive.labels(name).set(int(alive))
                hosted_worker_healthy.labels(name).set(int(healthy))
                hosted_worker_lag.labels(name).set(lag)
                result[name] = {
                    "alive": alive,
                    "healthy": healthy,
                    "lag": lag if math.isfinite(lag) else None,
                }
        return result

    def close(self, timeout: float = 7) -> None:
        """Signal live consumers and join threads against a shared deadline.

        Args:
            timeout: Total join budget in seconds. Threads still alive at
                expiry trigger a counter and an error log.
        """
        deadline = time.monotonic() + timeout
        with self.lock:
            self.stop.set()
            for worker in self.workers.values():
                worker.stop.set()
            threads = list(self.threads.values())
        if self.bootstrap:
            threads.append(self.bootstrap)
        for thread in threads:
            thread.join(max(0, deadline - time.monotonic()))
        if any(thread.is_alive() for thread in threads):
            hosted_shutdown_timeouts_total.inc()
            logger.error(
                (
                    "Hosted shutdown deadline reached; pending events "
                    "remain unacknowledged"
                )
            )
        self.snapshot()


def hosted_supervisor() -> Supervisor:
    # Even importing Alembic/consumer modules belongs off the startup
    # critical path.
    """Build the hosted pair without loading migrations on the caller thread.

    Returns:
        An unstarted supervisor that migrates before constructing independent
        sessions and bus adapters.
    """

    def prepare() -> None:
        """Apply database migrations on the bootstrap thread."""
        from app.db.startup import migrate

        migrate()

    def create(name: str) -> Consumer:
        """Build a consumer with its own adapter and session.

        Args:
            name: Selects analytics or the abuse worker.

        Returns:
            A consumer ready to subscribe.

        Raises:
            RuntimeError: Database configuration is missing.
        """
        from app.db.database import SessionLocal
        from app.events import create_event_bus
        from app.workers.abuse_worker import AbuseWorker
        from app.workers.analytics_worker import AnalyticsWorker

        if SessionLocal is None:
            raise RuntimeError("Database not configured")
        bus = create_event_bus()
        db = SessionLocal()
        try:
            return (
                AnalyticsWorker(bus, db)
                if name == "analytics"
                else AbuseWorker(bus, db)
            )
        except Exception:
            # Release both resources if worker construction fails.
            db.close()
            bus.close()
            raise

    return Supervisor(
        {
            "analytics": lambda: create("analytics"),
            "abuse": lambda: create("abuse"),
        },
        prepare=prepare,
    )
