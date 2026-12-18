"""Post an explicitly requested review decision to Slack.

Both write permissions must be active. Human approval is a caller
responsibility. This adapter never sends the destination or a free-form
report.
"""

import httpx
from mcp_server.api import APIError
from mcp_server.config import settings
from mcp_server.schemas import SlackInput


def post_flag_report(report: dict[str, object]) -> dict[str, bool]:
    """Send one validated code and decision to the configured webhook.

    Use the shared HTTP timeout in seconds with redirects and ambient
    proxies disabled. A timeout can leave delivery uncertain.

    Args:
        report: Fields accepted by the strict notification schema.

    Returns:
        A sent flag after an HTTP 200 response.

    Raises:
        APIError: A permission is missing, configuration is invalid or the
            response status differs from 200.
        ValidationError: The input contains invalid or extra fields.
        httpx.HTTPError: Transport failed or timed out.
    """
    if not settings.MCP_ALLOW_WRITE or not settings.MCP_SLACK_POST_ENABLED:
        raise APIError("slack_disabled")
    if (
        not settings.SLACK_WEBHOOK_URL
        or not settings.SLACK_WEBHOOK_URL.startswith(
            "https://hooks.slack.com/services/"
        )
    ):
        raise APIError("invalid_slack_configuration")
    args = SlackInput.model_validate(report)
    with httpx.Client(
        timeout=settings.MCP_HTTP_TIMEOUT_SECONDS,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        response = client.post(
            settings.SLACK_WEBHOOK_URL,
            json={
                "text": (
                    f"URL review: {args.short_code}; decision: "
                    f"{args.decision}"
                )
            },
        )
        if response.status_code != 200:
            raise APIError("slack_request_failed")
    return {"sent": True}
