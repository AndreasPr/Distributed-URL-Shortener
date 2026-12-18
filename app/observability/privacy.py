"""Reduce sensitive data in logs and completed spans.

String masking handles recognized patterns only. Span export separately
restricts attributes, resources and links before batching.
"""

import re

from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace import Span
from opentelemetry.sdk.trace import SpanProcessor
from opentelemetry.trace import Link
from opentelemetry.trace import SpanContext
from opentelemetry.trace import Status


def redact(value: str) -> str:
    """Mask web addresses, query strings and credential-like fragments.

    Args:
        value: Text supplied by logging or tracing instrumentation.

    Returns:
        Text with recognized patterns replaced. Unmatched content remains.
    """
    value = re.sub(r"https?://[^\s\"'<>]+", "[url redacted]", value, flags=re.I)
    value = re.sub(r"\?[^\s\"'<>]+", "[query redacted]", value)
    value = re.sub(r"(?i)bearer\s+[^\s,;\"']+", "[credential redacted]", value)
    value = re.sub(
        r"(?i)(?:x-api-key|api[_-]?key|authorization|password|token)"
        r"[\s\"']*[:=][\s\"']*[^\s,;\"'}]+",
        "[credential redacted]",
        value,
    )
    # Generated API keys are 43 URL-safe characters; also mask unlabelled
    # tokens.
    return re.sub(r"[A-Za-z0-9_-]{32,}", "[token redacted]", value)


SAFE_ATTRIBUTES = {
    "http.method",
    "http.request.method",
    "http.status_code",
    "http.response.status_code",
    "http.route",
    "db.system",
    "db.operation",
    "messaging.system",
    "messaging.operation",
    "url.scheme",
    "url.host",
}


def _clean_context(value: SpanContext) -> SpanContext:
    # tracestate is arbitrary vendor text supplied by callers, not an
    # identifier.
    """Copy trace identity and flags without caller-controlled trace state."""
    return SpanContext(
        value.trace_id, value.span_id, value.is_remote, value.trace_flags
    )


class PrivacySpanProcessor(SpanProcessor):
    """Send a restricted copy of each completed span to the delegate.

    Only scalar attributes on the allowlist survive. Drop events, link
    attributes, vendor state and status descriptions. Start callbacks still
    receive the live span, so the delegate must be trusted.

    Attributes:
        delegate: Downstream processor responsible for batching and shutdown.
    """

    def __init__(self, delegate: SpanProcessor) -> None:
        """Set the downstream processor for the lifetime of this wrapper.

        Args:
            delegate: Processor receiving sanitized completed spans.
        """
        self.delegate = delegate

    def on_start(
        self, span: Span, parent_context: Context | None = None
    ) -> None:
        """Forward the live span before export-time filtering.

        Args:
            span: Newly recording SDK span.
            parent_context: Optional creation context.
        """
        self.delegate.on_start(span, parent_context)

    def on_end(self, span: ReadableSpan) -> None:
        """Rebuild a span with restricted resources and identifier-only links.

        Args:
            span: Finished SDK record left intact for other processors.
        """
        attributes = {
            key: redact(value) if isinstance(value, str) else value
            for key, value in (span.attributes or {}).items()
            if key in SAFE_ATTRIBUTES
            and isinstance(value, (str, int, float, bool))
        }
        safe = ReadableSpan(
            name=redact(span.name),
            context=_clean_context(span.context) if span.context else None,
            parent=_clean_context(span.parent) if span.parent else None,
            resource=Resource(
                {
                    key: redact(str(value))
                    for key, value in span.resource.attributes.items()
                    if key
                    in {
                        "service.name",
                        "service.version",
                        "deployment.environment",
                    }
                }
            ),
            attributes=attributes,
            events=(),
            links=[Link(_clean_context(link.context)) for link in span.links],
            kind=span.kind,
            status=Status(span.status.status_code),
            start_time=span.start_time,
            end_time=span.end_time,
            instrumentation_scope=span.instrumentation_scope,
        )
        self.delegate.on_end(safe)

    def shutdown(self) -> None:
        """Close the downstream processor and its exporter."""
        self.delegate.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Forward a bounded drain request to the delegate.

        Args:
            timeout_millis: Maximum wait in milliseconds.

        Returns:
            The delegate’s completion flag.
        """
        return self.delegate.force_flush(timeout_millis)
