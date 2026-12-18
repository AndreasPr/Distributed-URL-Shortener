"""Apply deployment and runtime controls before HTTP mutations.

These checks govern admission to the application. They do not change
database permissions or authorize the downstream operation.
"""

import re

from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

from app.core.config import settings
from app.services.feature_flags import effective


def anonymous_open() -> bool:
    """Check the creation switches and read-only mode before CAPTCHA setup."""
    return (
        not settings.READ_ONLY_MODE
        and effective("link_creation")
        and effective("anonymous_shorten")
    )


def public_controls() -> dict[str, bool]:
    """Describe locally visible feature availability for clients.

    Returns:
        Boolean controls without administrative history. Anonymous creation
        also requires configured challenge verification. Bulk and password
        values report their own switches independently of read-only mode.
    """
    return {
        "anonymous_shorten_enabled": anonymous_open()
        and bool(
            settings.TURNSTILE_SECRET_KEY and settings.TURNSTILE_HOSTNAMES
        ),
        "signups_enabled": effective("signups") and not settings.READ_ONLY_MODE,
        "link_creation_enabled": effective("link_creation")
        and not settings.READ_ONLY_MODE,
        "llm_enabled": effective("llm"),
        "read_only_mode": settings.READ_ONLY_MODE,
        "bulk_import_enabled": effective("bulk_import"),
        "password_links_enabled": effective("password_links_set"),
    }


def require_signup_enabled() -> None:
    """Guard first-time account provisioning without blocking returning users.

    Raises:
        HTTPException: New accounts are paused (503 with a retry delay).
    """
    if not public_controls()["signups_enabled"]:
        raise HTTPException(
            503,
            detail={
                "code": "signups_disabled",
                "message": "New accounts are temporarily disabled.",
            },
            headers={"Retry-After": "300"},
        )


class ReliabilityControls:
    """Reject paused writes before consuming their request bodies.

    Route matching identifies creation handlers independently of path
    parameters. Request state stays local to each asynchronous invocation.

    Attributes:
        app: Downstream ASGI application for admitted requests.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Retain the application that handles admitted requests."""
        self.app = app

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Apply write controls while leaving public navigation available.

        A closed anonymous endpoint increments its refusal counter and replies
        404. Other paused writes receive 503 with a retry delay. Local login,
        warning continuation and matched unlock requests have read-only
        exceptions. Read requests and non-HTTP scopes pass through.

        Args:
            scope: ASGI connection metadata used to identify the operation.
            receive: Incoming messages passed through on admission.
            send: Response channel for early refusals or downstream processing.
        """
        if scope["type"] == "http" and scope["method"] in {
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
        }:
            path = scope["path"].rstrip("/")
            if (
                scope["method"] == "POST"
                and path == "/shorten/anonymous"
                and not anonymous_open()
            ):
                from app.services.anonymous import counter

                counter.labels("flag_off").inc()
                await JSONResponse({"detail": "Not Found"}, status_code=404)(
                    scope, receive, send
                )
                return
            from starlette.routing import Match

            template = None
            routed_scope = {**scope, "path": path}
            for route in getattr(scope.get("app"), "routes", []):
                match, _ = route.matches(routed_scope)
                if match == Match.FULL:
                    template = getattr(route, "path", None)
                    break
            code = None
            if (
                settings.READ_ONLY_MODE
                and path != "/auth/dev-login"
                and not re.fullmatch(
                    r"/warnings/[A-Za-z0-9_-]{1,32}/continue", path
                )
                and not (
                    scope["method"] == "POST" and template == "/unlock/{code}"
                )
            ):
                code = "read_only_mode"
            elif (
                template in {"/shorten", "/urls/bulk", "/urls/bulk/validate"}
            ) and not effective("link_creation"):
                code = "link_creation_disabled"
            if code:
                await JSONResponse(
                    {
                        "detail": {
                            "code": code,
                            "message": (
                                "Changes are temporarily paused. "
                                "Existing links remain available."
                            ),
                        }
                    },
                    status_code=503,
                    headers={"Retry-After": "300"},
                )(scope, receive, send)
                return
        await self.app(scope, receive, send)
