"""Verify a browser challenge for a specific public action.

The provider must confirm both the expected action and an allowed host.
Callers handle rate limiting and persist accepted submissions.
"""

import json

from fastapi import HTTPException
import requests

from app.core.config import settings


def verify_captcha(token: str, action: str) -> None:
    """Require a successful provider check before a public write.

    The request disables redirects and bounds response size and socket
    timeouts. No database changes or retries occur here.

    Args:
        token: Challenge response submitted by the browser.
        action: Exact action expected by the endpoint.

    Raises:
        HTTPException: Missing configuration, request failure or unreadable
            response (503). Rejection or mismatched host or action yields 400.
    """
    if not settings.TURNSTILE_SECRET_KEY or not settings.TURNSTILE_HOSTNAMES:
        raise HTTPException(503, "Report security check is not configured")
    try:
        with requests.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={"secret": settings.TURNSTILE_SECRET_KEY, "response": token},
            timeout=(2, 2),
            allow_redirects=False,
            stream=True,
        ) as response:
            if response.status_code != 200:
                raise ValueError("unavailable")
            data = bytearray()
            for chunk in response.iter_content(1024):
                data.extend(chunk)
                if len(data) > 16384:
                    raise ValueError("oversized")
            result = json.loads(data)
    except (requests.RequestException, ValueError):
        raise HTTPException(
            503, "Security check unavailable; please retry"
        ) from None
    if (
        not isinstance(result, dict)
        or result.get("success") is not True
        or result.get("hostname") not in settings.TURNSTILE_HOSTNAMES
        or result.get("action") != action
    ):
        raise HTTPException(400, "Security check failed; please retry")
