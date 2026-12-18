"""Sample requests before outcomes are known and summarize failures separately.

Incoming parent flags cannot force redirect sampling. Error summaries are
independent spans and cannot restore an unsampled request trace.
"""

from collections.abc import Sequence

from opentelemetry import trace
from opentelemetry.sdk.trace.sampling import ALWAYS_OFF
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.sdk.trace.sampling import ParentBased
from opentelemetry.sdk.trace.sampling import Sampler
from opentelemetry.sdk.trace.sampling import SamplingResult
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased
from opentelemetry.trace import Link
from opentelemetry.trace import SpanKind
from opentelemetry.trace import TraceState
from opentelemetry.util.types import Attributes


class RequestSampler(Sampler):
    """Choose server traces by route and method at span creation.

    Drop health probes, sample ten percent of redirect trace IDs and keep
    writes and other server spans. Ordinary child spans follow their parent.
    """

    def should_sample(
        self,
        parent_context: trace.Context | None,
        trace_id: int,
        name: str,
        kind: SpanKind | None = None,
        attributes: Attributes = None,
        links: Sequence[Link] | None = None,
        trace_state: TraceState | None = None,
    ) -> SamplingResult:
        """Choose an SDK sampling policy using only creation-time inputs.

        Args:
            parent_context: Parent used for ordinary child decisions.
            trace_id: Identifier used for deterministic ratio selection.
            name: Span operation, including the independent error summary.
            kind: Distinguishes inbound requests from other spans.
            attributes: Route template and method supplied by instrumentation.
            links: Related contexts forwarded to the selected sampler.
            trace_state: Optional vendor state passed to the SDK.

        Returns:
            The selected sampler’s recording and export decision.
        """
        sampler: Sampler
        attrs = attributes or {}
        route = attrs.get("http.route", "")
        method = attrs.get("http.method", attrs.get("http.request.method", ""))
        if kind == SpanKind.SERVER:
            if route in {"/livez", "/health"}:
                sampler = ALWAYS_OFF
            elif method in {"POST", "PUT", "PATCH", "DELETE"}:
                sampler = ALWAYS_ON
            elif route in {"/{code}", "/{short_code}"}:
                # Ignore caller sampled flags: they must not defeat the 10% cap.
                sampler = TraceIdRatioBased(0.1)
            else:
                sampler = ALWAYS_ON
        elif name == "http.error":
            sampler = ALWAYS_ON
        else:
            sampler = ParentBased(ALWAYS_ON)
        return sampler.should_sample(
            parent_context, trace_id, name, kind, attributes, links, trace_state
        )

    def get_description(self) -> str:
        """Identify the redirect, write and error policies to the SDK."""
        return "redirect-head-10-percent; writes-all; error-summaries-all"


def record_error(route: str, status: int) -> None:
    """Emit a root error span even when the original trace was dropped.

    Args:
        route: Bounded route template without request identifiers.
        status: Numeric HTTP response status.
    """
    from opentelemetry.context import Context

    with trace.get_tracer(__name__).start_as_current_span(
        "http.error",
        context=Context(),
        attributes={"http.route": route, "http.status_code": status},
    ) as span:
        span.set_status(trace.Status(trace.StatusCode.ERROR))
