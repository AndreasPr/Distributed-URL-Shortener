"""Bound incoming HTTP bodies and sanitize outbound error details.

The ASGI wrapper limits bytes before parsing. Exception handlers shape
validation and server failures without deciding authentication or quotas.
"""

import asyncio
import logging

from fastapi import FastAPI
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse
from starlette.types import ASGIApp
from starlette.types import Message
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

logger = logging.getLogger(__name__)


def anonymous_invalid() -> JSONResponse:
    """Count one invalid anonymous request without reflecting submitted fields.

    Returns:
        A non-cacheable 422 response shared by size and schema failures.
    """
    from app.services.anonymous import counter

    counter.labels("invalid").inc()
    return JSONResponse(
        {
            "detail": {
                "code": "anonymous_request_invalid",
                "message": "Check the URL and security check.",
            }
        },
        status_code=422,
        headers={"Cache-Control": "no-store"},
    )


class BodyLimitMiddleware:
    """Buffer each HTTP body independently before passing it downstream.

    Attributes:
        app: Next ASGI application, also used directly for non-HTTP traffic.
        limit: Default maximum body size in bytes. The bulk routes have a
            separate configured ceiling.
    """

    def __init__(self, app: ASGIApp, limit: int) -> None:
        """Keep the downstream application and default byte ceiling across
        requests.
        """
        self.app = app
        self.limit = limit

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Read the body once and replay it as a single request message.

        A disconnect ends processing. The ten-second read budget produces 408
        on timeout. Excess bytes produce 413 except for anonymous creation,
        which uses the fixed invalid-request response.

        Args:
            scope: ASGI protocol and path used to choose the byte limit.
            receive: Source of chunks and disconnect notifications.
            send: Channel for downstream responses or an early error.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        from app.core.config import settings

        limit = (
            settings.BULK_BODY_BYTES
            if scope.get("path", "").rstrip("/")
            in {"/urls/bulk", "/urls/bulk/validate"}
            else self.limit
        )
        if (
            scope.get("path") == "/webhooks/stripe"
            and scope.get("method") == "POST"
        ):
            limit = 256 * 1024
        # Check actual bytes too: Content-Length is untrusted and can be absent.
        body = bytearray()
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > limit:
                        if (
                            scope.get("method") == "POST"
                            and scope["path"] == "/shorten/anonymous"
                        ):
                            await anonymous_invalid()(scope, receive, send)
                            return
                        await JSONResponse(
                            {"detail": "Request body too large"},
                            status_code=413,
                        )(scope, receive, send)
                        return
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            await JSONResponse(
                {"detail": "Request body timed out"}, status_code=408
            )(scope, receive, send)
            return
        delivered = False

        async def replay() -> Message:
            """Replay the body once before resuming transport reads."""
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {
                "type": "http.request",
                "body": bytes(body),
                "more_body": False,
            }

        await self.app(scope, replay, send)


def install_error_handlers(app: FastAPI) -> None:
    """Install application-wide handlers for validation and unexpected errors.

    Sensitive paths receive fixed errors. Other validation responses retain the
    location, message and type. Unexpected errors expose no exception text to
    clients.

    Args:
        app: FastAPI instance whose exception registry is modified.
    """

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Avoid echoing sensitive input even through validation field names.

        Args:
            request: Matched path and method selecting the error format.
            exc: Validation failure whose input and context must stay private.

        Returns:
            A 422 response with either a fixed error or reduced field details.
        """
        if (
            request.method == "POST"
            and request.scope["path"] == "/shorten/anonymous"
        ):
            return anonymous_invalid()
        if request.url.path.startswith("/unlock/"):
            return JSONResponse(
                {
                    "detail": {
                        "code": "invalid_password_request",
                        "message": (
                            "Provide only a password of 6–128 characters "
                            "(at most 512 UTF-8 bytes)."
                        ),
                    }
                },
                status_code=422,
                headers={"Cache-Control": "no-store"},
            )
        if request.url.path.rstrip("/") in {
            "/urls/bulk",
            "/urls/bulk/validate",
        }:
            return JSONResponse(
                {
                    "detail": {
                        "code": "invalid_bulk_request",
                        "message": (
                            "Use a rows array within the configured limit "
                            "and no extra fields."
                        ),
                    }
                },
                status_code=422,
            )
        if isinstance(exc.body, dict) and "password" in exc.body:
            # Extra field names can themselves contain the submitted secret.
            return JSONResponse(
                {
                    "detail": {
                        "code": "invalid_link_request",
                        "message": "Check link fields and password length.",
                    }
                },
                status_code=422,
                headers={"Cache-Control": "no-store"},
            )
        # Pydantic's input/ctx can contain credentials and submitted payloads.
        return JSONResponse(
            {
                "detail": [
                    {
                        "loc": error["loc"],
                        "msg": error["msg"],
                        "type": error["type"],
                    }
                    for error in exc.errors()
                ]
            },
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Record the exception class without logging its message.

        Args:
            request: Request supplied by the framework and omitted from the
                log.
            exc: Unhandled failure used only for its type.

        Returns:
            Generic JSON with status 500.
        """
        logger.error("Unhandled request error (%s)", type(exc).__name__)
        return JSONResponse(
            {"detail": "Internal server error"}, status_code=500
        )
