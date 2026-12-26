"""Register process-local Prometheus counters, gauges and histograms.

Registration happens at import. Application setup chooses scrape visibility
while worker entry points own their separate listeners.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import FastAPI
from fastapi import HTTPException
from prometheus_client import Counter
from prometheus_client import Gauge
from prometheus_client import Histogram
from prometheus_fastapi_instrumentator import Instrumentator

from app.core.config import settings

instrumentator = Instrumentator(excluded_handlers=["/metrics"])

redirect_requests_total = Counter(
    "redirect_requests_total",
    "Total redirect requests served",
)

cache_hits_total = Counter(
    "cache_hits_total",
    "Total cache hits",
)

cache_misses_total = Counter(
    "cache_misses_total",
    "Total cache misses",
)

shorten_request_duration_seconds = Histogram(
    "shorten_request_duration_seconds",
    "Latency for shortening URLs",
)

analytics_events_processed_total = Counter(
    "analytics_events_processed_total",
    "Total analytics events processed by the worker",
)


def configure_metrics(app: FastAPI) -> None:
    """Instrument requests and choose whether the API exposes a scrape.

    Args:
        app: FastAPI instance configured before startup. A dedicated metrics
            port leaves a hidden 404 handler on the application port.
    """
    instrumentator.instrument(app)
    if settings.METRICS_PORT:

        @app.get("/metrics", include_in_schema=False)
        def internal_metrics_only() -> None:
            """Reject scrapes on the API port with a separate listener.

            Raises:
                HTTPException: Always returns a 404 to this caller.
            """
            raise HTTPException(404, "Not found")

    else:
        instrumentator.expose(app, endpoint="/metrics", include_in_schema=False)


def record_redirect() -> None:
    """Increment the redirect counter without attaching the short code."""
    redirect_requests_total.inc()


def record_cache_hit() -> None:
    """Count a lookup served from the redirect cache."""
    cache_hits_total.inc()


def record_cache_miss() -> None:
    """Count a redirect cache lookup that missed."""
    cache_misses_total.inc()


@contextmanager
def track_shorten_latency() -> Iterator[None]:
    """Observe elapsed shortening time even when the operation raises.

    Yields:
        Control to the measured block. The histogram records seconds on exit.
    """
    with shorten_request_duration_seconds.time():
        yield


def record_analytics_events_processed(count: int) -> None:
    """Add successful click processing attempts after acknowledgement.

    Args:
        count: Nonnegative number of processed records, including replays.

    Raises:
        ValueError: A negative increment was supplied.
    """
    analytics_events_processed_total.inc(count)


cache_errors_total = Counter(
    "cache_errors_total",
    "Total Redis connectivity errors and circuit-breaker rejections",
)


def record_cache_error() -> None:
    """Count a Redis connection failure or circuit rejection."""
    cache_errors_total.inc()


cache_fallback_total = Counter(
    "cache_fallback_total", "Redis unavailable: database fallback loads"
)
cache_lock_wait_total = Counter(
    "cache_lock_wait_total", "Requests waiting for a cache load"
)
circuit_breaker_state = Gauge(
    "circuit_breaker_state", "Redis circuit: 0 closed, 1 open, 2 half-open"
)
negative_cache_hits_total = Counter(
    "negative_cache_hits_total", "Unknown-code cache hits"
)


events_consumed_total = Counter(
    "events_consumed_total", "Delivered analytics messages"
)
events_failed_total = Counter(
    "events_failed_total", "Failed analytics processing attempts"
)
dlq_events_total = Counter(
    "dlq_events_total", "Confirmed dead-letter publications"
)
events_dropped_total = Counter(
    "events_dropped_total",
    "Click events abandoned locally; broker acceptance may be unknown",
)
consumer_lag = Gauge(
    "consumer_lag",
    "Broker backlog (stream length includes acknowledged records)",
    ["backend", "kind"],
)


dlq_queue_size = Gauge(
    "dlq_queue_size",
    "Retained DLQ entries; Kafka offset range is an upper bound, "
    "not unresolved failures",
    ["backend"],
)

analytics_broker_metrics_last_success_timestamp_seconds = Gauge(
    "analytics_broker_metrics_last_success_timestamp_seconds",
    "Unix time of the worker last successful backlog and DLQ inspection",
)


llm_requests_total = Counter(
    "llm_requests_total",
    "LLM attempts including retry and repair",
    ["provider"],
)
llm_errors_total = Counter(
    "llm_errors_total",
    "LLM attempt errors and admission rejections",
    ["provider", "kind"],
)
llm_latency_seconds = Histogram(
    "llm_latency_seconds",
    "Whole classification latency including waits and retries",
    ["provider"],
)
llm_budget_remaining = Gauge(
    "llm_budget_remaining",
    "Process UTC daily attempts remaining; refreshes on reservation",
)


abuse_checks_total = Counter(
    "abuse_checks_total", "Committed new URL verdicts", ["verdict", "source"]
)
llm_calls_saved_total = Counter(
    "llm_calls_saved_total",
    "Abuse decisions bypassing LLM via heuristics or cache",
)
abuse_queue_size = Gauge(
    "abuse_queue_size",
    "Abuse work: outbox rows or broker unread plus pending",
    ["kind"],
)

auth_success_total = Counter("auth_success_total", "Successful authentications")
auth_failure_total = Counter(
    "auth_failure_total", "Failed authentications", ["reason"]
)

auth_email_verification_total = Counter(
    "auth_email_verification_total",
    "Trusted email verification results",
    ["result"],
)


redis_degraded_total = Counter(
    "redis_degraded_total",
    "Redis operations bypassed or failed during degradation",
)
hosted_worker_alive = Gauge(
    "hosted_worker_alive", "Consumer thread liveness", ["worker"]
)
hosted_worker_healthy = Gauge(
    "hosted_worker_healthy", "Recent successful consumer loop", ["worker"]
)
hosted_worker_lag = Gauge(
    "hosted_worker_lag", "Unread plus pending; NaN when unknown", ["worker"]
)
hosted_worker_restarts_total = Counter(
    "hosted_worker_restarts_total", "Consumer restarts", ["worker"]
)
hosted_shutdown_timeouts_total = Counter(
    "hosted_shutdown_timeouts_total", "Shutdown budget exhausted"
)


signups_total = Counter(
    "signups_total", "Committed first-login user provisioning"
)
links_created_total = Counter("links_created_total", "Committed link creations")

# Bind children once so failure paths do no label lookup or formatting.
_suppressed_errors = Counter(
    "suppressed_errors_total",
    "Best-effort operations that failed without interrupting a request",
    ["site"],
)
redirect_limits_errors = _suppressed_errors.labels("redirect_limits")
activity_signals_errors = _suppressed_errors.labels("activity_signals")
bio_views_errors = _suppressed_errors.labels("bio_views")
redis_usage_errors = _suppressed_errors.labels("redis_usage")


WEBHOOK_TYPES = (
    "checkout.session.completed",
    "customer.subscription.created",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "invoice.paid",
    "invoice.payment_failed",
)
WEBHOOK_OUTCOMES = (
    "changed",
    "unchanged",
    "duplicate",
    "ignored",
    "mode_mismatch",
    "unknown_customer",
    "rejected_mismatch",
    "rejected_unknown_price",
    "invalid",
    "disabled",
    "unavailable",
    "error",
)
_webhook_events = Counter(
    "billing_webhook_events_total",
    "Stripe deliveries by supported event category and processing outcome.",
    ("event_type", "outcome"),
)
_webhook_counts = {
    (kind, result): _webhook_events.labels(kind, result)
    for kind in (*WEBHOOK_TYPES, "other")
    for result in WEBHOOK_OUTCOMES
}


def count_webhook(kind: str, result: str) -> None:
    """Increment only prebound local series, even for unknown event types."""
    _webhook_counts[kind if kind in WEBHOOK_TYPES else "other", result].inc()
