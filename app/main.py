"""Assemble the HTTP application and manage its process resources.

Middleware and routers are registered at import time. The lifespan owns
background services, while the supervisor handles worker readiness.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
import os
import time

from fastapi import FastAPI
from prometheus_client import start_http_server

from app.api import billing
from app.api import stripe_webhook
from app.api.dev_auth import router as dev_auth_router
from app.api.routes import router
from app.api.trust import router as trust_router
from app.api.workspaces import router as workspaces_router
from app.core.config import settings
from app.events.publisher import publisher
from app.middleware.hardening import BodyLimitMiddleware
from app.middleware.hardening import install_error_handlers
from app.middleware.rate_limiter import rate_limit_middleware
from app.observability.cloud_metrics import CloudRequestMetrics
from app.observability.logging import configure_logging_with_tracing
from app.observability.metrics import configure_metrics
from app.observability.tracing import init_tracing
from app.observability.tracing import instrument_app
from app.observability.tracing import shutdown_tracing
from app.services.auth_startup import validate_local_binding
from app.services.feature_flags import snapshot as flag_snapshot
from app.services.reliability import ReliabilityControls

# Configure basic logging early so startup logs appear in platform logs
configure_logging_with_tracing("api")
logging.getLogger().info(
    "APP MODULE LOADED - PORT=%s", os.getenv("PORT", "not-set")
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Keep background services alive for the serving lifetime of the API.

    Shutdown closes supervised workers off the event loop, stops flag refreshes
    and releases the publisher and telemetry resources.

    Args:
        app: Application whose state exposes the supervisor in combined and
            worker roles.

    Yields:
        Control to the ASGI server once the publisher and flag refresher have
        started. Worker readiness can still be pending.

    Raises:
        RuntimeError: Startup safety checks reject the local binding.
    """
    started = time.monotonic()
    supervisor = None
    if settings.CLIENT_IP_MODE == "peer_only":
        logging.getLogger(__name__).warning(
            "CLIENT_IP_MODE=peer_only: anonymous per-IP "
            "limits are shared across "
            "visitors behind the platform proxy and are not enforced to avoid "
            "shared lockouts; no per-visitor IP attribution. Authenticated "
            "limits and report CAPTCHA remain required."
        )
    await _on_startup()
    if settings.BILLING_ENABLED:
        logging.getLogger(__name__).info(
            "billing %s mode active", settings.STRIPE_MODE
        )
    if settings.APP_ROLE in {"all", "worker"}:
        from app.workers.supervisor import hosted_supervisor

        supervisor = hosted_supervisor()
        app.state.supervisor = supervisor
        supervisor.start()
    logging.getLogger().info(
        "Startup complete duration_ms=%.1f", (time.monotonic() - started) * 1000
    )
    flag_snapshot.start()
    try:
        yield
    finally:
        try:
            if supervisor is not None:
                await asyncio.to_thread(supervisor.close)
                del app.state.supervisor
        finally:
            await asyncio.to_thread(flag_snapshot.stop)
            await _on_shutdown()


app = FastAPI(title="URL Shortener", lifespan=lifespan)

install_error_handlers(app)
app.middleware("http")(rate_limit_middleware)
app.add_middleware(BodyLimitMiddleware, limit=settings.MAX_REQUEST_BODY_BYTES)
app.add_middleware(ReliabilityControls)

app.add_middleware(
    stripe_webhook.BrowserCORS,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "X-API-Key",
        "Authorization",
        "X-Workspace-ID",
    ],
    expose_headers=[
        "RateLimit-Limit",
        "RateLimit-Remaining",
        "RateLimit-Reset",
        "Retry-After",
    ],
)

# Configure metrics before the app starts so middleware can be added
# successfully.
try:
    configure_metrics(app)
except Exception:
    # Metrics setup must not prevent API startup.
    logging.getLogger().exception("configure_metrics failed")


async def _on_startup() -> None:
    """Validate the listener before starting metrics and event publication.

    Tracing and logging setup failures are logged without preventing publisher
    startup. The final yield gives other tasks a turn without waiting for
    backing services.

    Raises:
        OSError: The configured metrics listener cannot bind.
    """
    validate_local_binding()
    logging.getLogger().info("APP STARTUP event - initializing observability")
    try:
        init_tracing(service_name="api")
    except Exception as exc:  # pragma: no cover - defensive
        # Tracing setup must not block startup or expose credentials.
        logging.getLogger().warning(
            "Tracing initialization failed (%s)", type(exc).__name__
        )

    try:
        configure_logging_with_tracing()
    except Exception:
        # Keep startup independent of trace log enrichment.
        logging.getLogger().exception("configure_logging_with_tracing failed")

    if settings.METRICS_PORT:
        app.state.metrics_server, app.state.metrics_thread = start_http_server(
            settings.METRICS_PORT
        )
    publisher.start()

    # Yield once; backing services never gate API-only startup.
    await asyncio.sleep(0)


app.include_router(dev_auth_router)
app.include_router(workspaces_router)
app.include_router(billing.router)
app.include_router(stripe_webhook.router)
app.add_middleware(billing.BillingNoStore)
app.include_router(trust_router)
app.include_router(router)
app.add_middleware(
    CloudRequestMetrics,
    routes=tuple(getattr(route, "path", "other") for route in app.routes),
)
instrument_app(app)


async def _on_shutdown() -> None:
    """Close the publisher and release the optional metrics listener.

    API mode waits for tracing shutdown. Other roles allow one second for
    publisher close and wait half a second for a daemon exporter thread.
    """
    if settings.APP_ROLE == "api":
        await asyncio.to_thread(publisher.close)
        await asyncio.to_thread(shutdown_tracing)
    else:
        await asyncio.to_thread(publisher.close, 1.0)
        # Exporters may block on unavailable endpoints; do not delay SIGTERM.
        from threading import Thread

        shutdown = Thread(target=shutdown_tracing, daemon=True)
        shutdown.start()
        await asyncio.to_thread(shutdown.join, 0.5)
    if hasattr(app.state, "metrics_server"):
        await asyncio.to_thread(app.state.metrics_server.shutdown)
        app.state.metrics_server.server_close()
        await asyncio.to_thread(app.state.metrics_thread.join)
