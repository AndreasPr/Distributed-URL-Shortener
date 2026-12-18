"""Diagnose exporter configuration without exposing request data.

A single startup probe reports a category. A shared logging filter limits
repeated diagnostics without changing exporter retries.
"""

from collections.abc import Callable
import logging
import os
import threading
import time
from urllib.parse import unquote

from opentelemetry.instrumentation.utils import suppress_instrumentation
import requests


class ExportErrorThrottle(logging.Filter):
    """Share one warning window across exporter threads.

    Attributes:
        clock: Monotonic seconds supplier.
        last: Time of the most recently admitted warning or error.
        lock: Serializes admission across the attached loggers.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Allow the first warning immediately.

        Args:
            clock: Seconds source for measuring the suppression interval.
        """
        super().__init__()
        self.clock = clock
        self.last = float("-inf")
        self.lock = threading.Lock()

    def filter(self, record: logging.LogRecord) -> bool:
        """Replace admitted warnings and errors with a fixed diagnostic.

        Args:
            record: Mutable logging record. Admitted warnings lose arguments
                and exception details.

        Returns:
            True below warning level or once per ten-minute window for higher
            levels.
        """
        if record.levelno < logging.WARNING:
            return True
        with self.lock:
            now = self.clock()
            if now - self.last < 600:
                return False
            self.last = now
        record.msg = (
            "OTLP export failed; check credentials/connectivity; "
            "repeats suppressed for 10 minutes"
        )
        record.args = ()
        record.exc_info = record.exc_text = record.stack_info = None
        return True


def install_export_throttle() -> None:
    """Share a filter across SDK emitters without stacking duplicates."""
    throttle = ExportErrorThrottle()
    # Filters on ancestor loggers do not filter child records. Attach to
    # emitters.
    for name in (
        "opentelemetry.exporter.otlp.proto.http.trace_exporter",
        "opentelemetry.exporter.otlp.proto.http.metric_exporter",
        "opentelemetry.sdk._shared_internal",
        "opentelemetry.sdk.metrics._internal.export",
        # SDK header parser otherwise echoes invalid values.
        "opentelemetry.util.re",
    ):
        logger = logging.getLogger(name)
        if not any(isinstance(f, ExportErrorThrottle) for f in logger.filters):
            logger.addFilter(throttle)


def sdk_disabled() -> bool:
    """Check the case-insensitive SDK disable switch for an explicit true."""
    return os.getenv("OTEL_SDK_DISABLED", "false").lower() == "true"


def startup_check(endpoint: str) -> str:
    """Send one empty trace probe with redirects disabled.

    Use one-second connection and read timeouts. Skip network access when
    disabled and log only a failure category for unsuccessful probes.

    Args:
        endpoint: OTLP base address to which the trace path is appended.

    Returns:
        ok for 2xx, unauthorized for 401 or 403, disabled for opt-out, or
        unreachable for other responses and handled request errors.
    """
    category = "disabled"
    if not sdk_disabled():
        raw = os.getenv(
            "OTEL_EXPORTER_OTLP_TRACES_HEADERS",
            os.getenv("OTEL_EXPORTER_OTLP_HEADERS", ""),
        )
        headers = {
            key.strip(): unquote(value.strip())
            for item in raw.split(",")
            for key, sep, value in [item.partition("=")]
            if sep
        }
        headers["Content-Type"] = "application/x-protobuf"
        try:
            # Empty ExportTraceServiceRequest: no user data, one request, no
            # retry.
            with (
                suppress_instrumentation(),
                requests.post(
                    endpoint.rstrip("/") + "/v1/traces",
                    data=b"",
                    headers=headers,
                    timeout=(1, 1),
                    allow_redirects=False,
                    stream=True,
                ) as response,
            ):
                category = (
                    "ok"
                    if 200 <= response.status_code < 300
                    else (
                        "unauthorized"
                        if response.status_code in {401, 403}
                        else "unreachable"
                    )
                )
        except (requests.RequestException, ValueError):
            category = "unreachable"
    if category != "ok":
        logging.getLogger(__name__).warning(
            "OTLP startup check category=%s", category
        )
    return category
