"""Bound request buffering and keep client errors free of internal details."""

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
    def __init__(self, app: ASGIApp, limit: int) -> None:
        self.app = app
        self.limit = limit

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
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
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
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
    async def unexpected_error(request: Request, exc: Exception):
        logger.error("Unhandled request error (%s)", type(exc).__name__)
        return JSONResponse(
            {"detail": "Internal server error"}, status_code=500
        )
