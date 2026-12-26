"""Accept bounded Stripe snapshots independently of browser credentials.

The SDK verifies the original bytes before any event reaches storage.
"""

import json
import logging

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.middleware.cors import CORSMiddleware
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send
import stripe

from app.core.config import settings
from app.db.database import get_db
from app.observability import metrics
from app.services.billing import stripe_client as sc
from app.services.billing import webhook

router = APIRouter()
PATH = "/webhooks/stripe"
logger = logging.getLogger(__name__)


class BrowserCORS(CORSMiddleware):
    """Exclude only Stripe delivery and its browser preflight from CORS."""

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Pass exact deliveries through without browser response headers."""
        if (
            scope["type"] == "http"
            and scope["path"] == PATH
            and scope["method"] in {"POST", "OPTIONS"}
        ):
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)


def _verify(body: bytes, signature: str) -> sc.Payload:
    """Authenticate the exact payload before decoding its envelope."""
    raw = body.decode()
    stripe.WebhookSignature.verify_header(
        raw, signature, settings.STRIPE_WEBHOOK_SECRET, tolerance=300
    )
    event = json.loads(raw)
    if (
        not isinstance(event, dict)
        or type(event.get("livemode")) is not bool
        or not all(
            isinstance(event.get(k), str) and 0 < len(event[k]) <= 255
            for k in ("id", "type")
        )
    ):
        raise ValueError("Invalid envelope")
    return event


@router.post(
    PATH,
    response_model=dict[str, bool],
    openapi_extra={
        "parameters": [
            {
                "name": "Stripe-Signature",
                "in": "header",
                "required": True,
                "schema": {"type": "string"},
            }
        ],
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": {"type": "object"}}},
        },
        "responses": {
            str(code): {"description": label}
            for code, label in (
                (400, "Invalid delivery"),
                (413, "Payload too large"),
                (500, "Processing failed"),
                (503, "Unavailable"),
            )
        },
    },
)
async def stripe_delivery(
    request: Request, db: Session = Depends(get_db)
) -> JSONResponse:
    """Receive signed Stripe subscription and invoice notifications.

    Send the original JSON bytes with the Stripe-Signature header.

    \f

    Args:
        request: Delivery bounded by the body middleware.
        db: Session dedicated to the event claim and state transaction.

    Returns:
        Generic acknowledgment or a redacted error with retry semantics.
    """
    if not settings.BILLING_ENABLED:
        metrics.count_webhook("other", "disabled")
        return JSONResponse(
            {
                "detail": {
                    "code": "billing_not_enabled",
                    "message": "Billing is disabled.",
                }
            },
            503,
        )
    try:
        event = _verify(
            await request.body(), request.headers.get("stripe-signature", "")
        )
    except (
        ValueError,
        stripe.SignatureVerificationError,
        RecursionError,
        OverflowError,
    ):
        metrics.count_webhook("other", "invalid")
        return JSONResponse({"error": "Invalid delivery"}, 400)
    kind = str(event["type"])
    try:
        result = await run_in_threadpool(webhook.process, db, event)
    except (sc.BillingError, ConnectionError, TimeoutError):
        await run_in_threadpool(db.rollback)
        metrics.count_webhook(kind, "unavailable")
        return JSONResponse({"error": "Billing unavailable"}, 503)
    except Exception:
        # Suppress SDK and SQL parameters at the external delivery boundary.
        await run_in_threadpool(db.rollback)
        logger.error("Stripe event processing failed")
        metrics.count_webhook(kind, "error")
        return JSONResponse({"error": "Processing failed"}, 500)
    metrics.count_webhook(kind, result)
    return JSONResponse({"received": True})
