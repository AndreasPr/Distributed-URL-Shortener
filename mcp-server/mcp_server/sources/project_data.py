"""Read project signals using the existing HTTP client.

This compatibility helper validates inputs locally. It does not query
storage directly or perform the MCP dispatcher’s audit.
"""

from mcp_server.api import request
from mcp_server.schemas import SignalsInput


def get_activity_signals(short_code: str, window_minutes: int = 60) -> object:
    """Request per-code activity using the configured API credential.

    Args:
        short_code: Identifier validated before path construction.
        window_minutes: Requested observation window from one to 60 minutes.

    Returns:
        Decoded API response without additional projection.

    Raises:
        ValidationError: The code or window is invalid.
        APIError: The service denies access or the bounded request fails.
    """
    args = SignalsInput(short_code=short_code, window_minutes=window_minutes)
    return request(
        "GET",
        f"/admin/activity/{args.short_code}",
        params={"window_minutes": args.window_minutes},
    )
