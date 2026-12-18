"""Correlate process logs with active spans at record creation.

The record factory removes exception details and masks recognized sensitive
patterns. Callers still need to keep private payloads out of log messages.
"""

from datetime import datetime
from datetime import timezone
import json
import logging
import os

from opentelemetry import trace

from app.observability.privacy import redact

_service = "api"
_factory = logging.getLogRecordFactory()


class TraceIDFilter(logging.Filter):
    """Attach thread-context trace identifiers and sanitize a log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Render arguments once and remove stack and exception details.

        Args:
            record: Record mutated in place with service and span identity.

        Returns:
            True so the sanitized record continues to handlers.
        """
        context = trace.get_current_span().get_span_context()
        record.trace_id = format(context.trace_id, "032x")
        record.span_id = format(context.span_id, "016x")
        record.service = _service
        record.msg = redact(record.getMessage())
        record.args = ()
        # Exception strings/stack traces can embed SQL parameters and
        # credentials.
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        return True


class JSONFormatter(logging.Formatter):
    """Serialize a fixed selection of correlation fields and message text."""

    def format(self, record: logging.LogRecord) -> str:
        """Encode one UTC log entry without arbitrary record extras.

        Args:
            record: Input with optional trace and service fields.

        Returns:
            JSON text using zero identifiers when correlation is missing.
        """
        return json.dumps(
            {
                "timestamp": datetime.fromtimestamp(
                    record.created, timezone.utc
                ).isoformat(),
                "level": record.levelname,
                "message": redact(record.getMessage()),
                "service": getattr(record, "service", _service),
                "trace_id": getattr(record, "trace_id", "0" * 32),
                "span_id": getattr(record, "span_id", "0" * 16),
            }
        )


def _record_factory(*args: object, **kwargs: object) -> logging.LogRecord:
    """Capture active trace identity before handing a record to handlers.

    Args:
        args: Positional inputs to the original logging factory.
        kwargs: Named factory inputs forwarded unchanged.

    Returns:
        A filtered log record ready for formatting.
    """
    record = _factory(*args, **kwargs)
    TraceIDFilter().filter(record)
    return record


def configure_logging_with_tracing(service_name: str = "api") -> None:
    """Install process-wide correlation and route server logs through root.

    Call during startup. Replace root handler formatters and disable raw
    access logging to avoid leaking query strings.

    Args:
        service_name: Process identity shared across threads.

    Raises:
        ValueError: The configured log level is invalid.
    """
    global _service
    _service = service_name
    logging.setLogRecordFactory(_record_factory)
    root = logging.getLogger()
    root.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    for handler in root.handlers:
        handler.setFormatter(JSONFormatter())
    # Uvicorn's raw access log contains arbitrary paths/query strings. The
    # instrumented response hook emits a correlated, payload-free replacement.
    logging.getLogger("uvicorn.access").disabled = True
    for name in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True


def get_logger_with_tracing(name: str) -> logging.Logger:
    """Attach the correlation filter once to a named logger.

    Args:
        name: Logging hierarchy name.

    Returns:
        The shared logger for that name.
    """
    logger = logging.getLogger(name)
    if not any(isinstance(f, TraceIDFilter) for f in logger.filters):
        logger.addFilter(TraceIDFilter())
    return logger
