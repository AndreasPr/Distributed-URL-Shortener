"""Relay creation records and persist the first abuse verdict for a link.

The outbox can publish more than once. A committed verdict guards against
duplicate effects, while classification itself may repeat.
"""

import base64
from datetime import timezone
import logging
import signal
from threading import Event as StopEvent
import time
from uuid import UUID

from opentelemetry import trace
from prometheus_client import start_http_server
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.abuse.classifier import Classifier
from app.abuse.persistence import store
from app.core.config import settings
from app.db.database import SessionLocal
from app.events import create_event_bus
from app.events.base import Delivery
from app.events.base import EventBus
from app.events.models import DeadLetter
from app.events.models import URLCreatedEvent
from app.models.url import URL
from app.models.url_verdict import AbuseOutbox
from app.models.url_verdict import URLVerdict
from app.observability.context import event_span
from app.observability.context import inject_context
from app.observability.context import wire_context
from app.observability.logging import configure_logging_with_tracing
from app.observability.metrics import abuse_queue_size
from app.observability.tracing import init_tracing
from app.observability.tracing import shutdown_tracing

logger = logging.getLogger(__name__)


class AbuseWorker:
    """Run one outbox relay and consumer on a dedicated thread or process.

    Keep all database and bus operations on that loop. Another thread may
    signal shutdown through stop.

    Attributes:
        bus: Creation stream and dead-letter adapter.
        db: Session used for relay, lookup and verdict transactions.
        classifier: Evaluates destinations outside the lookup transaction.
        stop: Cooperative exit signal.
        last_success: Monotonic time of the last complete iteration.
        lag_value: Estimated outstanding broker records or NaN.
    """

    def __init__(
        self, bus: EventBus, db: Session, classifier: Classifier | None = None
    ) -> None:
        """Choose the configured classifier without opening a subscription.

        Args:
            bus: Adapter owned by the loop.
            db: Session closed on exit.
            classifier: Override for the default heuristic or combined policy.
        """
        self.bus, self.db = bus, db
        self.classifier = (
            classifier
            if classifier is not None
            else Classifier(
                variant=(
                    "combined"
                    if settings.LLM_EXPLICIT and settings.LLM_DAILY_BUDGET > 0
                    else "heuristics"
                )
            )
        )
        self.stop = StopEvent()
        self.last_success = float("-inf")
        self.lag_value = float("nan")

    def relay(self) -> None:
        """Publish up to ten unlocked outbox rows in creation order.

        Skip locked rows and keep the original UUID across retries. Delete
        published rows in one commit. A send or commit failure rolls back
        those deletions and propagates, so earlier sends can repeat.

        Raises:
            ValueError: An outbox event ID cannot be decoded as a UUID.
            SQLAlchemyError: Selecting, deleting or committing rows failed.
        """
        rows = (
            self.db.query(AbuseOutbox)
            .order_by(AbuseOutbox.created_at)
            .with_for_update(skip_locked=True)
            .limit(10)
            .all()
        )
        try:
            for row in rows:
                with event_span(
                    "abuse.publish", row.trace_context, trace.SpanKind.PRODUCER
                ):
                    self.bus.publish(
                        settings.ABUSE_TOPIC,
                        URLCreatedEvent(
                            short_code=row.short_code,
                            event_id=UUID(row.event_id),
                            occurred_at=row.created_at.replace(
                                tzinfo=timezone.utc
                            ),
                            trace_context=inject_context(),
                        ),
                    )
                self.db.delete(row)
            self.db.commit()
        except Exception:
            # Roll back outbox state so failed publication remains retryable.
            self.db.rollback()
            raise

    def process(self, message: Delivery) -> None:
        """Resolve one creation before acknowledging its receipt.

        Send invalid envelopes straight to the dead-letter topic. For a live
        link without a verdict, release the read transaction before
        inference and let the store commit the result. Missing, deleted and
        previously assessed links need no inference. A failed
        acknowledgement can replay completed work.

        Args:
            message: Raw creation delivery with broker receipt.

        Raises:
            SQLAlchemyError: Link lookup or persistence failed. Classifier and
                broker failures also propagate to the retry loop.
        """
        with event_span(
            "abuse.process",
            wire_context(message.payload),
            trace.SpanKind.CONSUMER,
        ):
            try:
                event = URLCreatedEvent.from_wire(message.payload)
            except (ValidationError, ValueError):
                # Invalid wire data has no recoverable DB work. Preserve for
                # inspection.
                self.bus.publish(
                    settings.ABUSE_DLQ_TOPIC,
                    DeadLetter(
                        source_topic=message.topic,
                        payload_base64=base64.b64encode(
                            message.payload
                        ).decode(),
                        error="invalid_creation_event",
                        attempts=1,
                        trace_context=inject_context(),
                    ),
                )
                self.bus.ack([message])
                return
            try:
                url = (
                    self.db.query(URL)
                    .filter_by(short_code=event.short_code)
                    .first()
                )
                existing = (
                    self.db.query(URLVerdict)
                    .filter_by(short_code=event.short_code)
                    .first()
                )
                if (
                    url is not None
                    and url.deleted_at is None
                    and existing is None
                ):
                    long_url = url.long_url
                    self.db.rollback()  # No open transaction during inference.
                    result = self.classifier.classify(long_url)
                    store(self.db, event.short_code, result)
                else:
                    self.db.commit()
                self.bus.ack([message])
                logger.info("Abuse event processed")
            except Exception:
                # Discard partial verdicts before propagating processing errors.
                self.db.rollback()
                trace.get_current_span().set_status(trace.StatusCode.ERROR)
                raise

    def metrics(self) -> None:
        """Publish separate database and broker backlog estimates.

        Roll back the outbox count transaction before querying the broker.
        Missing unread data yields NaN unless the adapter reports
        uncommitted offsets.
        """
        abuse_queue_size.labels("outbox").set(
            self.db.query(AbuseOutbox).count()
        )
        self.db.rollback()
        lag = self.bus.lag()
        backlog = lag.get(
            "uncommitted",
            lag.get("unread", float("nan")) + lag.get("pending", 0),
        )
        self.lag_value = backlog
        abuse_queue_size.labels("broker").set(backlog)

    def run(self) -> None:
        """Alternate maintenance and publishing with one pending delivery.

        Retry the pending record before polling another. Roll back loop
        failures and wait one interruptible second. Run retention at most
        hourly after success. Exit closes the session and bus without
        advancing unfinished work. Subscription errors escape to the caller.
        """
        pending: Delivery | None = None
        last_metrics = float("-inf")
        last_purge = float("-inf")
        try:
            self.bus.subscribe(settings.ABUSE_TOPIC, settings.ABUSE_GROUP)
            while not self.stop.is_set():
                try:
                    if time.monotonic() - last_purge >= 3600:
                        from app.services.data_rights import purge_due

                        purge_due(self.db)
                        last_purge = time.monotonic()
                    self.relay()
                    if pending is None:
                        messages = self.bus.poll(0.2, 1)
                        pending = messages[0] if messages else None
                    if pending is not None:
                        self.process(pending)
                        pending = None
                    if time.monotonic() - last_metrics > 5:
                        self.metrics()
                        last_metrics = time.monotonic()
                    self.last_success = time.monotonic()
                except Exception as exc:
                    # Keep failed events unacknowledged.
                    self.db.rollback()
                    logger.warning(
                        "Abuse processing unavailable (%s); retaining event",
                        type(exc).__name__,
                    )
                    self.stop.wait(1)
        finally:
            # No batch buffer: an interrupted event remains unacknowledged.
            self.db.close()
            self.bus.close()


def main() -> None:
    """Serve standalone abuse metrics and handle termination signals.

    SIGTERM and SIGINT signal the loop to stop. Flag refresh and tracing
    shut down after the worker exits.

    Raises:
        RuntimeError: No database session factory is available.
    """
    from app.services.feature_flags import snapshot as flag_snapshot

    if SessionLocal is None:
        raise RuntimeError("Database not configured")
    configure_logging_with_tracing("abuse-worker")
    init_tracing(service_name="abuse-worker")
    start_http_server(settings.ABUSE_METRICS_PORT)
    worker = AbuseWorker(create_event_bus(), SessionLocal())
    signal.signal(signal.SIGTERM, lambda *_: worker.stop.set())
    signal.signal(signal.SIGINT, lambda *_: worker.stop.set())
    flag_snapshot.start()
    try:
        worker.run()
    finally:
        flag_snapshot.stop()
        shutdown_tracing()


if __name__ == "__main__":
    main()
