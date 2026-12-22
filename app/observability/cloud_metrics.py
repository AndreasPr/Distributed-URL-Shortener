"""Export a bounded subset of service metrics over OTLP.

The API records request duration by route template and counts by route and
status class. Selected Prometheus observations bridge existing counters without
forwarding arbitrary labels or the entire registry.
"""

from collections.abc import Iterable
import time

from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
    OTLPMetricExporter,
)
from opentelemetry.metrics import Observation
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.metrics.view import ExplicitBucketHistogramAggregation
from opentelemetry.sdk.metrics.view import View
from opentelemetry.sdk.resources import Resource
from prometheus_client import REGISTRY
from starlette.routing import compile_path
from starlette.types import ASGIApp
from starlette.types import Message
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

from app.observability.export_health import sdk_disabled
from app.observability.sampling import record_error

# Budget reservations only. These templates have no handlers and are never
# added to the runtime matcher until the application registers them.
RESERVED_BILLING_TEMPLATES = (
    "/billing/checkout",
    "/billing/portal",
    "/billing/summary",
    "/billing/invoices",
    "/billing/invoices/{invoice_id}",
    "/billing/subscription",
    "/billing/subscription/cancel",
    "/billing/subscription/resume",
    "/billing/payment-method",
    "/webhooks/stripe",
)
MAX_ROUTES = 48
_ROUTE_VALUES = MAX_ROUTES + len(RESERVED_BILLING_TEMPLATES) + 1  # other
BOUNDS = (0.025, 0.1, 0.5, 2.0)
# Five status counters per route. Latency shares five buckets (including
# +Inf), sum and count across statuses. 59*5 + 59*5 + 59 + 59 + 32 = 740.
SERIES_BUDGET = _ROUTE_VALUES * (5 + len(BOUNDS) + 1 + 2) + 32
COUNTERS = {
    "cache_hits_total": "relaymark_cache_hits",
    "cache_misses_total": "relaymark_cache_misses",
    "redis_degraded_total": "relaymark_redis_degraded",
    "auth_failure_total": "relaymark_auth_failures",
    "signups_total": "relaymark_signups",
    "links_created_total": "relaymark_links_created",
}
_provider: MeterProvider | None = None
_request_count = None
_request_latency = None


def counter_value(sample_name: str) -> Iterable[Observation]:
    # Collapse any internal labels, including auth reason, to a single series.
    """Collapse matching Prometheus samples into one unlabeled observation.

    Args:
        sample_name: Exact registered counter sample name.

    Yields:
        A single sum, zero when no sample matches.
    """
    total = sum(
        sample.value
        for family in REGISTRY.collect()
        for sample in family.samples
        if sample.name == sample_name
    )
    yield Observation(total)


def worker_lag(options: object = None) -> Iterable[Observation]:
    """Restrict exported backlog measurements to the two hosted consumers.

    Args:
        options: Collection context supplied by the SDK and unused here.

    Yields:
        Lag observations labelled only by the allowed worker name.
    """
    for family in REGISTRY.collect():
        for sample in family.samples:
            if sample.name == "hosted_worker_lag" and sample.labels.get(
                "worker"
            ) in {
                "analytics",
                "abuse",
            }:
                yield Observation(
                    sample.value, {"worker": sample.labels["worker"]}
                )


def pool_usage(options: object = None) -> Iterable[Observation]:
    """Observe queue pool occupancy without checking out a connection.

    Args:
        options: Unused SDK callback context.

    Yields:
        Used and idle connection counts when a queue pool is available.
    """
    from sqlalchemy.pool import QueuePool

    from app.db.database import engine

    if engine is not None and isinstance(engine.pool, QueuePool):
        yield Observation(engine.pool.checkedout(), {"state": "used"})
        yield Observation(engine.pool.checkedin(), {"state": "idle"})


def init_cloud_metrics(resource: Resource, endpoint: str) -> None:
    """Install the process meter and periodic HTTP exporter once.

    Skip setup for a disabled SDK or existing provider. The reader exports
    every minute with a five-second timeout. Requests update local
    instruments without waiting for the collector.

    Args:
        resource: Service and deployment identity shared with tracing.
        endpoint: OTLP base address before the metrics suffix.
    """
    global _provider, _request_count, _request_latency
    if sdk_disabled() or _provider is not None:
        return
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(
            endpoint=endpoint.rstrip("/") + "/v1/metrics", timeout=5
        ),
        export_interval_millis=60000,
        export_timeout_millis=5000,
    )
    _provider = MeterProvider(
        resource=resource,
        metric_readers=[reader],
        views=[
            View(
                instrument_name="relaymark_request_duration",
                aggregation=ExplicitBucketHistogramAggregation(BOUNDS),
            )
        ],
    )
    meter = _provider.get_meter(__name__)
    _request_count = meter.create_counter("relaymark_requests")
    _request_latency = meter.create_histogram(
        "relaymark_request_duration", unit="s"
    )
    for source, name in COUNTERS.items():

        def callback(
            options: object, source: str = source
        ) -> Iterable[Observation]:
            """Read the counter bound when this instrument was registered.

            Args:
                options: SDK collection context.
                source: Prometheus sample name captured for this iteration.

            Returns:
                Observations for one cloud counter.
            """
            return counter_value(source)

        meter.create_observable_counter(name, callbacks=[callback])
    meter.create_observable_gauge(
        "relaymark_event_bus_lag", callbacks=[worker_lag]
    )
    meter.create_observable_gauge(
        "relaymark_db_pool_connections", callbacks=[pool_usage]
    )
    meter.create_observable_gauge(
        "relaymark_heartbeat", callbacks=[lambda options: [Observation(1)]]
    )


def shutdown_cloud_metrics() -> None:
    """Give the existing meter provider a one-second shutdown budget."""
    if _provider is not None:
        _provider.shutdown(timeout_millis=1000)


class CloudRequestMetrics:
    """Measure HTTP outcomes even when routing or handling fails.

    Keep timing and status local to each ASGI invocation. The budget allows
    48 registered templates, ten reservations and other. The bound includes
    32 fixed series and totals 740 per resource.

    Attributes:
        app: Inner ASGI application.
        routes: Bounded set of templates permitted as labels.
        patterns: Compiled matchers for failures before route selection.
    """

    def __init__(self, app: ASGIApp, routes: tuple[str, ...]) -> None:
        """Bound the label set and compile pre-routing matchers once.

        Args:
            app: Downstream ASGI callable.
            routes: Registered templates in matching order.
        """
        self.app = app
        self.routes = frozenset(sorted(set(routes))[:MAX_ROUTES])
        self.patterns = [
            (route, compile_path(route)[0])
            for route in dict.fromkeys(routes)
            if route in self.routes
        ]

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Record elapsed seconds and final status class on HTTP exit.

        Treat missing response starts as 500. Exclude health checks and
        scrapes. Emit a separate error summary for status codes of 400 or
        higher. Downstream exceptions propagate after accounting.

        Args:
            scope: ASGI connection metadata, never exported as raw paths.
            receive: Downstream request channel.
            send: Outbound channel wrapped to observe response start.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.monotonic()
        status = 500

        async def capture(message: Message) -> None:
            """Capture the status and forward the original ASGI message."""
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, capture)
        finally:
            route = getattr(scope.get("route"), "path", None)
            if route is None:
                # Pre-routing auth/limit/body-limit rejections still use
                # templates.
                route = next(
                    (
                        name
                        for name, pattern in self.patterns
                        if pattern.fullmatch(scope.get("path", ""))
                    ),
                    "other",
                )
            route = route if route in self.routes else "other"
            if route not in {"/livez", "/health", "/metrics"}:
                attrs = {
                    "route": route,
                    "status_class": f"{min(5, max(1, status // 100))}xx",
                }
                if _request_count is not None:
                    _request_count.add(1, attrs)
                if _request_latency is not None:
                    _request_latency.record(
                        time.monotonic() - started, {"route": route}
                    )
                if status >= 400:
                    record_error(route, status)
