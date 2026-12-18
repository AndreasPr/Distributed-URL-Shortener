"""Carry W3C traceparent across broker boundaries.

Only trace identity crosses through these helpers. Baggage and arbitrary
headers stay outside the carrier, and event payload validation belongs to
consumers.
"""

from collections.abc import Iterator
from contextlib import contextmanager
import json

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)

propagator = TraceContextTextMapPropagator()


def inject_context() -> dict[str, str]:
    """Return the active traceparent when propagation supplies one."""
    carrier: dict[str, str] = {}
    propagator.inject(carrier)
    return {
        key: value for key, value in carrier.items() if key == "traceparent"
    }


def extract_context(carrier: dict[str, str]) -> Context:
    """Extract the event parent independently of any preceding delivery.

    Args:
        carrier: Envelope mapping from which only traceparent is used.

    Returns:
        A fresh context with the extracted parent when valid.
    """
    return propagator.extract(
        {"traceparent": carrier.get("traceparent", "")}, context=Context()
    )


@contextmanager
def event_span(
    name: str, carrier: dict[str, str], kind: trace.SpanKind
) -> Iterator[trace.Span]:
    """Scope broker work to the parent encoded by this event.

    Link consumer work to a valid parent as well as continuing its trace.
    Missing or invalid parents start independent traces. Callers own error
    status because automatic exception recording is disabled.

    Args:
        name: Operation name without message contents.
        carrier: Trace fields from this delivery.
        kind: Producer or consumer role.

    Yields:
        The current span, ended on context exit.
    """
    context = extract_context(carrier)
    parent = trace.get_current_span(context).get_span_context()
    links = (
        [trace.Link(parent)]
        if parent.is_valid and kind == trace.SpanKind.CONSUMER
        else []
    )
    # Parent keeps producer and consumer in one trace; a link makes causality
    # explicit too. Invalid/missing context starts a new trace, never the
    # prior event.
    with trace.get_tracer(__name__).start_as_current_span(
        name,
        context=context,
        kind=kind,
        links=links,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        yield span


def wire_context(payload: bytes) -> dict[str, str]:
    """Read traceparent before full envelope validation.

    Args:
        payload: Raw JSON from a broker delivery.

    Returns:
        A string traceparent, possibly empty for a missing field, or an empty
        mapping for malformed JSON or incompatible field types.
    """
    try:
        document = json.loads(payload)
        carrier = document.get("trace_context", {})
        value = carrier.get("traceparent", "")
        return {"traceparent": value} if isinstance(value, str) else {}
    except (ValueError, AttributeError):
        return {}
