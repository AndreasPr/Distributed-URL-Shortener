"""Wire tracing and HTTP export into each service process.

Initialization installs global instrumentation. Importing this module alone
starts no exporter. Span filtering and sampling live in separate modules.
"""

import logging
from threading import Thread
from urllib.parse import urlsplit

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from requests import PreparedRequest

from app.core.config import settings
from app.observability.cloud_metrics import init_cloud_metrics
from app.observability.cloud_metrics import shutdown_cloud_metrics
from app.observability.export_health import install_export_throttle
from app.observability.export_health import sdk_disabled
from app.observability.export_health import startup_check
from app.observability.privacy import PrivacySpanProcessor
from app.observability.sampling import RequestSampler

logger = logging.getLogger(__name__)
_provider: TracerProvider | None = None
_check_started = False


def _redact_redis_arguments(
    span: trace.Span,
    instance: object,
    args: list[object],
    kwargs: dict[str, object],
) -> None:
    """Replace the Redis statement attribute before export."""
    span.set_attribute("db.statement", "[arguments redacted]")


def _redact_http_url(span: trace.Span, request: PreparedRequest) -> None:
    """Retain scheme and host while replacing the full request address.

    Args:
        span: Client span updated in place.
        request: Prepared outbound request whose address is parsed.
    """
    parsed = urlsplit(request.url or "")
    span.set_attribute("http.url", "[redacted]")
    span.set_attribute("url.scheme", parsed.scheme)
    if parsed.hostname:
        span.set_attribute("url.host", parsed.hostname)


def _response_hook(
    span: trace.Span, scope: dict[str, object], message: dict[str, object]
) -> None:
    """Log only the HTTP status when a response starts.

    Args:
        span: Instrumentation span, unused by this hook.
        scope: ASGI connection metadata omitted from logs.
        message: Outbound event inspected for the response status.
    """
    if message.get("type") == "http.response.start":
        logger.info("HTTP response status=%s", message.get("status"))


def instrument_app(app: FastAPI) -> None:
    # Must run before Starlette constructs the middleware stack, not in startup.
    """Install HTTP instrumentation before the middleware stack is built.

    Args:
        app: FastAPI service whose health probes are excluded.
    """
    FastAPIInstrumentor.instrument_app(
        app,
        client_response_hook=_response_hook,
        excluded_urls=r"/livez(?:\?.*)?$,/health(?:\?.*)?$",
    )


def init_tracing(service_name: str = "api") -> trace.Tracer:
    """Initialize the process provider from the startup thread.

    Start a diagnostic daemon once without waiting for its result. Disabled
    SDKs skip exporter setup. Otherwise batch sanitized spans with a
    five-second HTTP timeout. Only the production API starts cloud metrics.
    The first initialized provider owns subsequent calls.

    Args:
        service_name: Resource identity used for this process.

    Returns:
        A tracer from the current OpenTelemetry provider.
    """
    global _provider, _check_started
    if _provider is None:
        install_export_throttle()
        if not _check_started:
            _check_started = True
            Thread(
                target=startup_check,
                args=(settings.OTEL_EXPORTER_OTLP_ENDPOINT,),
                daemon=True,
            ).start()
        if sdk_disabled():
            return trace.get_tracer(__name__)
        resource = Resource(
            {
                "service.name": service_name,
                "deployment.environment": settings.ENVIRONMENT,
            }
        )
        _provider = TracerProvider(resource=resource, sampler=RequestSampler())
        # Local Jaeger accepts traces, not OTLP metrics; keep local Prometheus.
        if service_name == "api" and settings.ENVIRONMENT == "production":
            init_cloud_metrics(resource, settings.OTEL_EXPORTER_OTLP_ENDPOINT)
        exporter = OTLPSpanExporter(
            endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT.rstrip("/")
            + "/v1/traces",
            timeout=5,
        )
        _provider.add_span_processor(
            PrivacySpanProcessor(BatchSpanProcessor(exporter))
        )
        trace.set_tracer_provider(_provider)
        RedisInstrumentor().instrument(request_hook=_redact_redis_arguments)
        RequestsInstrumentor().instrument(request_hook=_redact_http_url)
        # The application engine already exists when startup runs.
        from app.db.database import engine

        SQLAlchemyInstrumentor().instrument(engine=engine)
    return trace.get_tracer(__name__)


def shutdown_tracing() -> None:
    """Stop cloud metrics and allow five seconds for trace flushing."""
    shutdown_cloud_metrics()
    if _provider is not None:
        _provider.force_flush(timeout_millis=5000)
        _provider.shutdown()


def get_tracer() -> trace.Tracer:
    """Retrieve this module’s tracer without initializing exporters."""
    return trace.get_tracer(__name__)
