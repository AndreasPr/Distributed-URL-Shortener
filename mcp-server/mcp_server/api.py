"""Send bounded HTTP requests to the configured shortener origin.

The caller chooses an operation after validating tool input. This client
supplies API key attribution and leaves scope checks to the service. It
follows no redirects and ignores ambient proxies.
"""

import json
from urllib.parse import urlsplit

import httpx
from mcp_server.config import settings


class APIError(Exception):
    """Carry a failure category that the dispatcher can return to a client.

    Attributes:
        code: Public error identifier. Callers must omit response bodies and
            sensitive values.
    """

    def __init__(self, code: str) -> None:
        """Preserve one error identifier without attaching upstream details.

        Args:
            code: Category for the structured error envelope.
        """
        self.code = code
        super().__init__(code)


def request(
    method: str,
    path: str,
    *,
    params: dict[str, int] | None = None,
    body: dict[str, object] | None = None,
) -> object:
    """Send one authenticated request and bound decoded response bytes.

    Use the configured timeout in seconds for HTTP operations. Plain HTTP is
    restricted to recognized local origins. No automatic retry is attempted,
    even when the outcome of a write is uncertain.

    Args:
        method: HTTP verb selected by the tool.
        path: Service path built from validated arguments.
        params: Optional numeric pagination or activity parameters.
        body: Optional JSON fields for creation or review.

    Returns:
        Parsed JSON for a successful response or a success mapping for HTTP
        204. Tool-specific validation happens in the dispatcher.

    Raises:
        APIError: Configuration checks, status, timeout, size, transport or
            response parsing failed.
        ValueError: The origin parser rejected malformed address syntax.
    """
    origin = urlsplit(settings.MCP_API_BASE_URL)
    if (
        origin.scheme not in {"http", "https"}
        or not origin.hostname
        or origin.username
        or origin.password
        or origin.query
        or origin.fragment
        or origin.path not in {"", "/"}
    ):
        raise APIError("invalid_api_origin")
    if origin.scheme == "http" and origin.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
        "api",
        "api-redis",
    }:
        raise APIError("https_required")
    if not settings.MCP_API_KEY:
        raise APIError("missing_api_key")
    headers = {"X-API-Key": settings.MCP_API_KEY, "X-Relaymark-Client": "mcp"}
    if settings.MCP_AGENT_LABEL:
        headers["X-Relaymark-Agent-Label"] = settings.MCP_AGENT_LABEL
    try:
        with httpx.Client(
            timeout=settings.MCP_HTTP_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            with client.stream(
                method,
                settings.MCP_API_BASE_URL.rstrip("/") + path,
                headers=headers,
                params=params,
                json=body,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise APIError(f"api_http_{response.status_code}")
                if response.status_code == 204:
                    return {"success": True}
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > 262144:
                        raise APIError("response_too_large")
                return json.loads(data)
    except APIError:
        raise
    except httpx.TimeoutException:
        raise APIError("api_timeout") from None
    except (httpx.HTTPError, ValueError):
        raise APIError("api_unavailable_or_invalid_response") from None
