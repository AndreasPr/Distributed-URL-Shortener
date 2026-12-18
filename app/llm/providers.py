"""Send structured classification requests under a shared admission policy.

Adapters translate provider envelopes into JSON for local validation.
The caller chooses the data to disclose and decides how a failed or
uncertain prediction affects a link.
"""

import json
import random
import re
import time
from typing import Any
from urllib.parse import urlsplit

from opentelemetry.instrumentation.utils import suppress_instrumentation
from pydantic import ValidationError
import requests

from app.core.config import settings
from app.llm.base import BudgetExceeded
from app.llm.base import Classification
from app.llm.base import HTTPError
from app.llm.base import InvalidOutput
from app.llm.base import LLMError
from app.llm.base import LLMTimeout
from app.llm.base import Metadata
from app.llm.base import NotConfigured
from app.llm.base import T
from app.llm.limits import GLOBAL_LIMITS
from app.llm.limits import Limits
from app.observability.metrics import llm_errors_total
from app.observability.metrics import llm_latency_seconds
from app.observability.metrics import llm_requests_total
from app.services.feature_flags import effective


class Provider:
    """Hold one concurrency slot across a classification and its retries.

    Each generation attempt consumes budget, including an output repair.
    Default instances in the same process share the admission limits.

    Attributes:
        name: Adapter label for request, failure and latency metrics.
        model: Model identifier recorded with successful results.
        limits: Shared capacity, pacing and daily accounting state.
    """

    name = "fake"

    def __init__(self, model: str, *, limits: Limits | None = None) -> None:
        """Bind a model without starting a request or reserving capacity.

        Args:
            model: Identifier selected by the adapter.
            limits: Optional isolated admission state for this instance.
        """
        self.model = model
        self.limits = limits if limits is not None else GLOBAL_LIMITS

    def classify_json(
        self, system_prompt: str, user_content: str, schema: type[T]
    ) -> Classification[T]:
        """Validate a structured reply and allow one schema repair.

        Wait for a slot before charging attempts. Hold it through retries and
        repair, then release it even on failure. The repair repeats the input
        with a formatting instruction and omits the previous reply. The socket
        timeout does not bound the duration of the entire classification.

        Args:
            system_prompt: Application instructions separate from user data.
            user_content: Caller-selected input that may leave the process.
            schema: Pydantic type used for strict JSON validation.

        Returns:
            Validated output, elapsed milliseconds and available usage counts.
            Counts include returned generations even when validation led to
            repair. Missing usage is left unknown.

        Raises:
            NotConfigured: Runtime controls disable inference.
            LLMTimeout: No slot became available or a request timed out.
            BudgetExceeded: An attempt could not reserve daily capacity.
            HTTPError: A terminal upstream status prevented completion.
            InvalidOutput: The second reply still failed validation.
            LLMError: The adapter encountered another transport failure.
        """
        if not effective("llm"):
            raise NotConfigured("LLM calls are disabled")
        started = time.monotonic()
        acquired = self.limits.slots.acquire(
            timeout=settings.LLM_TIMEOUT_SECONDS
        )
        if not acquired:
            llm_errors_total.labels(self.name, "capacity").inc()
            llm_latency_seconds.labels(self.name).observe(
                time.monotonic() - started
            )
            raise LLMTimeout("LLM concurrency wait timed out")
        try:
            input_tokens: int | None = None
            output_tokens: int | None = None
            for repair in range(2):
                prompt = system_prompt
                if repair:
                    # Never echo invalid output or sensitive validation errors.
                    prompt += (
                        "\nReturn only valid JSON matching the supplied schema."
                    )
                try:
                    raw, tokens_in, tokens_out = self._attempts(
                        prompt, user_content, schema.model_json_schema()
                    )
                    if tokens_in is not None:
                        input_tokens = (input_tokens or 0) + tokens_in
                    if tokens_out is not None:
                        output_tokens = (output_tokens or 0) + tokens_out
                    value = schema.model_validate_json(raw, strict=True)
                except (ValidationError, ValueError, TypeError, InvalidOutput):
                    llm_errors_total.labels(self.name, "schema").inc()
                    if repair:
                        raise InvalidOutput(
                            "LLM output failed schema validation"
                        ) from None
                else:
                    return Classification(
                        value,
                        Metadata(
                            self.name,
                            self.model,
                            (time.monotonic() - started) * 1000,
                            input_tokens,
                            output_tokens,
                        ),
                    )
            raise InvalidOutput("LLM output failed schema validation")
        finally:
            self.limits.slots.release()
            llm_latency_seconds.labels(self.name).observe(
                time.monotonic() - started
            )

    def _attempts(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Reserve and count each attempt for a single generation.

        Only retryable statuses trigger exponential backoff with jitter.
        A Gemini start also observes the shared pacing interval. Timeouts
        and connection failures propagate without a transport retry.

        Args:
            system: Instructions for the initial generation or its repair.
            user: Input preserved across attempts.
            schema: JSON schema supplied to the adapter.

        Returns:
            Reply text and optional input and output token counts.

        Raises:
            BudgetExceeded: No reservation remains for this attempt.
            HTTPError: A terminal status or exhausted retry allowance.
            LLMError: A provider error outside the retry policy.
        """
        for attempt in range(settings.LLM_MAX_RETRIES + 1):
            try:
                self.limits.reserve()
            except BudgetExceeded:
                llm_errors_total.labels(self.name, "budget").inc()
                raise
            llm_requests_total.labels(self.name).inc()
            try:
                if self.name == "gemini":
                    self.limits.pace(settings.GEMINI_MIN_INTERVAL_SECONDS)
                return self._generate(system, user, schema)
            except Retryable as exc:
                llm_errors_total.labels(self.name, "upstream").inc()
                if attempt == settings.LLM_MAX_RETRIES:
                    raise HTTPError(exc.status_code) from None
                delay = settings.LLM_BACKOFF_SECONDS * 2**attempt
                time.sleep(random.uniform(delay / 2, delay))
            except LLMError:
                llm_errors_total.labels(self.name, "transport").inc()
                raise
        raise LLMError("LLM retry limit exhausted")

    def _generate(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Define the adapter hook for one already admitted generation.

        Args:
            system: Application instructions.
            user: Classification input.
            schema: Expected output structure.

        Returns:
            Implementations supply reply text and optional usage counts.

        Raises:
            NotImplementedError: The base class has no transport.
        """
        raise NotImplementedError


class Retryable(HTTPError):
    """Mark an upstream status eligible for another budgeted attempt."""

    pass


class HTTPProvider(Provider):
    # Provider envelopes contain arbitrary nested JSON before parsing.
    """Share transport safeguards across synchronous HTTP adapters.

    Each call owns its session. Automatic instrumentation and redirects are
    disabled to avoid exporting request details or forwarding credentials.
    """

    def _post(
        self, url: str, headers: dict[str, str], payload: dict[str, object]
    ) -> dict[str, Any]:
        # No automatic HTTP spans: upstream bodies/keys must not enter
        # telemetry.
        # No redirects: never forward authentication to another endpoint.
        """Read one size-limited JSON envelope without following redirects.

        Connection and read waits use separate timeouts in seconds. The elapsed
        deadline is checked between chunks and cannot interrupt a blocked read.
        The caller decides whether to retry or request a schema repair.

        Args:
            url: Endpoint chosen by the adapter.
            headers: Provider-specific headers for this request only.
            payload: JSON-compatible request assembled by the adapter.

        Returns:
            The decoded object before provider-specific field extraction.

        Raises:
            Retryable: Rate limiting or a server error (429 or 5xx).
            HTTPError: Any other status except 200.
            LLMTimeout: A socket timeout or elapsed response deadline.
            InvalidOutput: Invalid JSON or a non-object envelope.
            LLMError: A connection failure or an oversized response.
        """
        started = time.monotonic()
        try:
            with suppress_instrumentation(), requests.Session() as session:
                session.trust_env = False
                with session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=(
                        min(3.0, settings.LLM_TIMEOUT_SECONDS),
                        settings.LLM_TIMEOUT_SECONDS,
                    ),
                    allow_redirects=False,
                    stream=True,
                ) as response:
                    if (
                        response.status_code == 429
                        or 500 <= response.status_code < 600
                    ):
                        raise Retryable(response.status_code)
                    if response.status_code != 200:
                        raise HTTPError(response.status_code)
                    body = bytearray()
                    for chunk in response.iter_content(chunk_size=4096):
                        if (
                            time.monotonic() - started
                            > settings.LLM_TIMEOUT_SECONDS
                        ):
                            raise LLMTimeout("LLM response deadline exceeded")
                        body.extend(chunk)
                        if len(body) > 1_048_576:
                            raise LLMError("LLM response too large")
                    data = json.loads(body)
                    if not isinstance(data, dict):
                        raise InvalidOutput("Invalid LLM response envelope")
                    return data
        except requests.Timeout:
            raise LLMTimeout("LLM request timed out") from None
        except requests.RequestException:
            raise LLMError("LLM connection failed") from None
        except (ValueError, UnicodeError):
            raise InvalidOutput("Invalid LLM response envelope") from None

    @staticmethod
    def tokens(value: object) -> int | None:
        """Accept nonnegative integer usage counts, excluding boolean values."""
        return value if type(value) is int and value >= 0 else None


class GeminiProvider(HTTPProvider):
    """Adapt Gemini structured responses to the shared validation contract.

    Attributes:
        name: Provider label that also selects pacing on each attempt.
    """

    name = "gemini"

    def __init__(self, *, limits: Limits | None = None) -> None:
        """Check the model identifier before using it in the request path.

        Args:
            limits: Optional admission state including the pacing clock.

        Raises:
            NotConfigured: Missing configuration or invalid model identifier.
        """
        if not settings.GEMINI_API_KEY or not settings.GEMINI_MODEL:
            raise NotConfigured(
                "Gemini requires GEMINI_API_KEY and GEMINI_MODEL"
            )
        if not re.fullmatch(r"[A-Za-z0-9._-]+", settings.GEMINI_MODEL):
            raise NotConfigured("Invalid Gemini model identifier")
        super().__init__(settings.GEMINI_MODEL, limits=limits)

    def _generate(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Collect visible text from one structured candidate.

        Args:
            system: Separate system instruction.
            user: Text of the user message.
            schema: Response schema supplied in generation settings.

        Returns:
            Joined non-thought text and available prompt and candidate counts.

        Raises:
            InvalidOutput: The candidate or its parts cannot be read.
            LLMError: The shared HTTP request failed.
        """
        data = self._post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent",
            {"x-goog-api-key": settings.GEMINI_API_KEY},
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseJsonSchema": schema,
                    "maxOutputTokens": settings.LLM_MAX_OUTPUT_TOKENS,
                },
            },
        )
        try:
            text = "".join(
                p["text"]
                for p in data["candidates"][0]["content"]["parts"]
                if not p.get("thought")
            )
            usage = data.get("usageMetadata", {})
            return (
                text,
                self.tokens(usage.get("promptTokenCount")),
                self.tokens(usage.get("candidatesTokenCount")),
            )
        except (KeyError, IndexError, TypeError, AttributeError):
            raise InvalidOutput("Invalid Gemini response envelope") from None


class OllamaProvider(HTTPProvider):
    """Restrict chat generation to a configured local Ollama origin.

    Attributes:
        name: Adapter label for local inference metrics.
    """

    name = "ollama"

    def __init__(self, *, limits: Limits | None = None) -> None:
        """Check the configured origin and local model before sending data.

        Args:
            limits: Optional admission state for local inference.

        Raises:
            NotConfigured: The origin or model violates the local-only policy.
            ValueError: The URL parser rejects the configured authority.
        """
        base = urlsplit(settings.OLLAMA_BASE_URL)
        if (
            base.scheme not in {"http", "https"}
            or base.hostname
            not in {
                "localhost",
                "127.0.0.1",
                "::1",
                "host.docker.internal",
                "ollama",
            }
            or base.username
            or base.password
            or base.query
            or base.fragment
            or base.path not in {"", "/"}
        ):
            raise NotConfigured("Ollama requires a local server origin")
        if (
            not settings.OLLAMA_MODEL
            or "cloud" in settings.OLLAMA_MODEL.lower()
        ):
            raise NotConfigured("Ollama requires a local OLLAMA_MODEL")
        super().__init__(settings.OLLAMA_MODEL, limits=limits)

    def _generate(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Request a non-streaming chat completion in the supplied format.

        Args:
            system: Content of the system message.
            user: Content of the following user message.
            schema: Structured format requested from the local server.

        Returns:
            Message content with optional prompt and generation counts.

        Raises:
            InvalidOutput: The response lacks accessible message content.
            LLMError: The local HTTP exchange failed.
        """
        data = self._post(
            settings.OLLAMA_BASE_URL.rstrip("/") + "/api/chat",
            {},
            {
                "model": self.model,
                "stream": False,
                "format": schema,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "options": {"num_predict": settings.LLM_MAX_OUTPUT_TOKENS},
            },
        )
        try:
            return (
                data["message"]["content"],
                self.tokens(data.get("prompt_eval_count")),
                self.tokens(data.get("eval_count")),
            )
        except (KeyError, TypeError):
            raise InvalidOutput("Invalid Ollama response envelope") from None


class ClaudeProvider(HTTPProvider):
    """Support explicit Claude configuration without automatic fallback.

    Attributes:
        name: Provider identifier for usage and error reporting.
    """

    name = "claude"

    def __init__(self, *, limits: Limits | None = None) -> None:
        """Require explicit configuration before using the messages adapter.

        Args:
            limits: Optional process budget and concurrency controls.

        Raises:
            NotConfigured: The credential or model selection is missing.
        """
        if not settings.ANTHROPIC_API_KEY or not settings.ANTHROPIC_MODEL:
            raise NotConfigured(
                "Claude requires ANTHROPIC_API_KEY and ANTHROPIC_MODEL"
            )
        super().__init__(settings.ANTHROPIC_MODEL, limits=limits)

    def _generate(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Collect text blocks from a structured Claude messages response.

        Args:
            system: Top-level instructions for the request.
            user: Text sent as a user message.
            schema: JSON schema attached to the output configuration.

        Returns:
            Concatenated text and available input and output usage counts.

        Raises:
            InvalidOutput: Content blocks or usage details cannot be parsed.
            LLMError: The messages request failed.
        """
        data = self._post(
            "https://api.anthropic.com/v1/messages",
            {
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
            },
            {
                "model": self.model,
                "system": system,
                "max_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
                "messages": [{"role": "user", "content": user}],
                "output_config": {
                    "format": {"type": "json_schema", "schema": schema}
                },
            },
        )
        try:
            text = "".join(
                p["text"] for p in data["content"] if p["type"] == "text"
            )
            usage = data.get("usage", {})
            return (
                text,
                self.tokens(usage.get("input_tokens")),
                self.tokens(usage.get("output_tokens")),
            )
        except (KeyError, TypeError, AttributeError):
            raise InvalidOutput("Invalid Claude response envelope") from None


class FakeProvider(Provider):
    """Exercise validation and admission offline with a fixed reply.

    The default empty object works only with schemas that accept it. The
    adapter still consumes the supplied limits and repeats the same reply
    on repair.

    Attributes:
        response: Fixture text returned independently of classification input.
    """

    def __init__(
        self, response: str = "{}", *, limits: Limits | None = None
    ) -> None:
        """Bind a repeatable fixture without contacting a model service.

        Args:
            response: Raw JSON text, which may intentionally fail validation.
            limits: Optional test-specific budget and slots.
        """
        super().__init__("deterministic", limits=limits)
        self.response = response

    def _generate(
        self, system: str, user: str, schema: dict[str, object]
    ) -> tuple[str, int | None, int | None]:
        """Return the fixed reply without usage measurements."""
        return self.response, None, None
