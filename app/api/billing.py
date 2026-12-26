"""Expose billing operations only to scoped human sessions.

No webhook receiver or payment details pass through these handlers.
"""

from collections.abc import Callable
from collections.abc import Coroutine
from dataclasses import dataclass
import logging
from uuid import UUID

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Header
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from fastapi import Response
from fastapi import Security
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp
from starlette.types import Message
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

from app.api import auth
from app.api import principal
from app.api import workspaces
from app.core import config
from app.db import database
from app.middleware import rate_limiter
from app.models import identity
from app.schemas import billing as schema
from app.services.billing import console
from app.services.billing import stripe_client

logger = logging.getLogger(__name__)
PREFIX = "/workspaces/{workspace_id}/billing"


def _error(status: int, code: str, message: str) -> HTTPException:
    """Expose a fixed failure independent of submitted and provider data."""
    return HTTPException(
        status,
        {"code": code, "message": message},
        headers=(
            {"Retry-After": "30"} if code == "billing_unavailable" else None
        ),
    )


class BillingRoute(APIRoute):
    """Translate billing failures before the shared error serializer."""

    def get_route_handler(
        self,
    ) -> Callable[[Request], Coroutine[object, object, Response]]:
        """Hide provider text, field names and SQL parameters."""
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError:
                raise _error(
                    422, "billing_invalid_request", "Invalid billing request."
                ) from None
            except stripe_client.BillingMisconfigured:
                logger.error("Billing configuration rejected")
                raise _error(
                    503,
                    "billing_misconfigured",
                    "Billing configuration unavailable.",
                ) from None
            except (
                stripe_client.BillingUnavailable,
                TimeoutError,
                ConnectionError,
                SQLAlchemyError,
            ):
                raise _error(
                    503,
                    "billing_unavailable",
                    "Billing temporarily unavailable.",
                ) from None
            except stripe_client.BillingError:
                raise _error(
                    502,
                    "billing_request_failed",
                    "Billing provider rejected the request.",
                ) from None

        return handle


router = APIRouter(prefix=PREFIX, route_class=BillingRoute)


@dataclass(frozen=True)
class Access:
    """Bind an authorized request to its tenant and human actor.

    Attributes:
        workspace: Tenant checked against the selected session.
        actor: Human subject UUID.
    """

    workspace: identity.Workspace
    actor: str


def _charge(request: Request, actor: str, tenant: str, capacity: int) -> None:
    """Debit independent user and workspace buckets without an IP dimension."""
    template = request.scope["route"].path
    for identity_key in ("user:" + actor, "workspace:" + tenant):
        result = rate_limiter.check_bucket(
            template, identity_key, capacity, capacity / 3600
        )
        request.state.rate_limit_headers = result.headers()
        if not result.allowed:
            raise HTTPException(
                429, "Rate limit exceeded", headers=result.headers()
            )


def session_principal(
    request: Request,
    db: Session = Depends(database.get_db),
    bearer: HTTPAuthorizationCredentials | None = Security(auth.bearer_scheme),
    x_workspace_id: str | None = Header(default=None),
) -> principal.Principal:
    """Advertise bearer sessions alone while preserving credential checks.

    Args:
        request: Request with the original authentication headers.
        db: Request session for membership verification.
        bearer: Bearer credential advertised in OpenAPI.
        x_workspace_id: Selected tenant, checked by shared authentication.

    Returns:
        Authenticated subject for the human-only authorization check.
    """
    return auth.get_principal(
        request, request.headers.get("x-api-key"), db, bearer, x_workspace_id
    )


def access(
    request: Request,
    workspace_id: UUID,
    user: principal.Principal = Depends(session_principal),
    db: Session = Depends(database.get_db),
) -> Access:
    """Enforce tenant isolation before eligibility and quota checks.

    Args:
        request: Matched route supplies the policy and token bucket key.
        workspace_id: Requested tenant.
        user: Authenticated caller, including rejected automation credentials.
        db: Request transaction used to lock checkout against plan changes.

    Returns:
        Authorized workspace and human subject.

    Raises:
        HTTPException: Foreign tenant, denied role, paused billing or quota.
    """
    operation = request.scope["route"].path.rsplit("/", 1)[1]
    if str(workspace_id) != user.workspace_id:
        raise HTTPException(404, "Workspace not found")
    if user.auth_method != "user" or not user.user_id:
        raise HTTPException(403, "Human session required")
    if user.role != "owner" and not (
        operation == "summary" and user.role == "admin"
    ):
        raise HTTPException(403, "Insufficient permission")
    if operation != "summary":
        auth.require_verified_user(user)
        if not config.settings.BILLING_ENABLED:
            raise _error(503, "billing_not_enabled", "Billing is disabled.")
    _charge(
        request,
        user.user_id,
        user.workspace_id,
        {
            "summary": 120,
            "invoices": 60,
            "checkout": 10,
            "sync": 10,
            "portal": 10,
        }[operation],
    )
    tenant = workspaces.workspace_for(
        db, user, workspace_id, lock=operation == "checkout"
    )
    return Access(tenant, user.user_id)


def gateway() -> stripe_client.BillingClient:
    """Prepare transport only for authorized billing requests."""
    return stripe_client.StripeGateway()


@router.post("/checkout", response_model=schema.BillingURL)
def checkout(
    body: schema.CheckoutRequest,
    scope: Access = Depends(access),
    db: Session = Depends(database.get_db),
    client: stripe_client.BillingClient = Depends(gateway),
) -> schema.BillingURL:
    """Start checkout for a monthly or yearly workspace subscription.

    A verified owner can select a paid plan. Manage existing subscriptions
    through the portal.

    \f

    Args:
        body: Catalog selection.
        scope: Locked tenant and authorized owner.
        db: Transaction for the customer mapping and audit.
        client: Provider adapter.

    Returns:
        Hosted checkout destination.
    """
    owner = _verified_owner(db, scope)
    return console.checkout(db, scope.workspace, owner, body, client)


def _verified_owner(db: Session, scope: Access) -> identity.User:
    """Check that the session owner is still active and verified."""
    owner = db.get(identity.User, scope.actor)
    if (
        owner is None
        or not owner.email_verified
        or owner.deleted_at
        or owner.suspended_at
    ):
        raise HTTPException(403, "Verified owner required")
    return owner


@router.post(
    "/sync",
    response_model=schema.BillingSummary,
    response_model_exclude_unset=True,
)
def sync(
    scope: Access = Depends(access),
    db: Session = Depends(database.get_db),
    client: stripe_client.BillingClient = Depends(gateway),
) -> schema.BillingSummary:
    """Refresh the workspace subscription and return its billing summary.

    A verified owner can request a refresh after checkout if payment
    changes have not yet appeared.

    \f

    Args:
        scope: Selected workspace and authorized owner.
        db: Request session for the two short transactions.
        client: Provider adapter.

    Returns:
        The same plan and access fields as the summary endpoint.
    """
    _verified_owner(db, scope)
    return console.sync(db, scope.workspace.id, scope.actor, client)


@router.post("/portal", response_model=schema.BillingURL)
def portal(
    scope: Access = Depends(access),
    db: Session = Depends(database.get_db),
    client: stripe_client.BillingClient = Depends(gateway),
) -> schema.BillingURL:
    """Open the billing portal for an existing workspace customer.

    Only a verified workspace owner can request a temporary portal link.

    \f

    Args:
        scope: Authorized tenant and owner.
        db: Request session for the audit transaction.
        client: Provider adapter.

    Returns:
        Hosted portal destination.
    """
    return console.portal(db, scope.workspace.id, scope.actor, client)


@router.get(
    "/summary",
    response_model=schema.BillingSummary,
    response_model_exclude_unset=True,
)
def summary(
    scope: Access = Depends(access), db: Session = Depends(database.get_db)
) -> schema.BillingSummary:
    """Read the workspace plan and available billing options.

    Workspace owners and administrators can view current access, including
    any payment grace period.

    \f

    Args:
        scope: Authorized tenant.
        db: Read session for local subscription data.

    Returns:
        Plan summary without provider identifiers.
    """
    return console.summary(db, scope.workspace)


@router.get("/invoices", response_model=schema.InvoicePage)
def invoices(
    limit: int = Query(12, ge=1, le=24),
    starting_after: str | None = Query(
        None, pattern=r"^in_[A-Za-z0-9]{1,100}$"
    ),
    scope: Access = Depends(access),
    db: Session = Depends(database.get_db),
    client: stripe_client.BillingClient = Depends(gateway),
) -> schema.InvoicePage:
    """List invoices for the current workspace.

    Verified owners can request another page using the previous cursor.

    \f

    Args:
        limit: Page size from one to 24.
        starting_after: Optional invoice cursor.
        scope: Verified tenant owner.
        db: Session used to find the customer.
        client: Provider adapter.

    Returns:
        One page of invoice summaries.
    """
    return console.invoices(
        db, scope.workspace.id, client, limit, starting_after
    )


class BillingNoStore:
    """Prevent caching even when outer controls refuse a billing request."""

    def __init__(self, app: ASGIApp) -> None:
        """Bind only the four billing routes, including early failures."""
        self.app = app

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Mark matched HTTP responses without changing their bodies."""
        if (
            scope["type"] != "http"
            or "/billing/" not in scope["path"]
            or not any(
                isinstance(route, APIRoute)
                and route.path_regex.fullmatch(scope["path"])
                for route in router.routes
            )
        ):
            await self.app(scope, receive, send)
            return

        async def private(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, private)
