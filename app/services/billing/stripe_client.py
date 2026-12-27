"""Send explicit operator and billing requests through a bounded Stripe SDK.

Callers own authorization and supply a stable key per logical creation.
Provider errors and response bodies must never be logged.
"""

from collections.abc import Callable
from functools import wraps
import logging
import os
from typing import ParamSpec
from typing import Protocol

import stripe
from stripe import _util

from app.core import config
from app.services import entitlements

Payload = dict[str, object]


class BillingError(RuntimeError):
    """Report a sanitized configuration or provider refusal."""


class SubscriptionMissing(BillingError):
    """Distinguish a deleted subscription from other request failures."""


class BillingMisconfigured(BillingError):
    """Signal invalid credentials or local configuration."""


class BillingUnavailable(BillingError):
    """Signal a transient provider failure after SDK retries."""


class BillingClient(Protocol):
    """Define the provider operations that offline fakes can implement."""

    def create_customer(
        self,
        workspace_id: str,
        key: str,
        *,
        email: str | None = None,
        workspace_name: str | None = None,
    ) -> Payload:
        """Create the workspace customer once per idempotency key."""
        ...

    def create_checkout(
        self, workspace_id: str, customer: str, price: str, key: str
    ) -> Payload:
        """Request a single recurring item for the authorized workspace."""
        ...

    def create_portal(self, customer: str, key: str) -> Payload:
        """Return a short-lived portal session for the verified customer."""
        ...

    def retrieve_customer(self, identifier: str) -> Payload:
        """Read the customer metadata for a missing workspace mapping."""
        ...

    def retrieve_subscription(self, identifier: str) -> Payload:
        """Fetch the current subscription for reconciliation."""
        ...

    def list_subscriptions(self, customer: str, limit: int) -> Payload:
        """Read every customer subscription in pages of at most limit rows."""
        ...

    def list_invoices(
        self, customer: str, limit: int, starting_after: str | None = None
    ) -> Payload:
        """Read one customer-scoped page after an optional invoice ID."""
        ...

    def retrieve_price(self, identifier: str) -> Payload:
        """Read the recurring amount and currency for an operator check."""
        ...


P = ParamSpec("P")


def _request(operation: Callable[P, Payload]) -> Callable[P, Payload]:
    """Suppress SDK diagnostics and translate failures outside except blocks."""

    @wraps(operation)
    def protected(*args: P.args, **kwargs: P.kwargs) -> Payload:
        if not config.settings.BILLING_ENABLED:
            raise BillingError("Billing disabled")
        if stripe.log or _util.STRIPE_LOG or os.getenv("STRIPE_LOG"):
            raise BillingMisconfigured("Disable Stripe console logging")
        logging.getLogger("stripe").disabled = True
        error: BillingError
        try:
            return operation(*args, **kwargs)
        except (stripe.AuthenticationError, stripe.PermissionError):
            error = BillingMisconfigured("Billing configuration rejected")
        except stripe.InvalidRequestError as exc:
            if exc.code == "resource_missing" and exc.http_status == 404:
                error = SubscriptionMissing("Missing resource")
            else:
                error = BillingError("Billing request rejected")
        except (
            TimeoutError,
            ConnectionError,
            stripe.APIConnectionError,
            stripe.RateLimitError,
            stripe.APIError,
        ):
            error = BillingUnavailable("Billing temporarily unavailable")
        except stripe.StripeError:
            error = BillingError("Billing request rejected")
        raise error

    return protected


def _key(value: str) -> str:
    """Require an explicit retry identity for each provider write."""
    if not value.strip() or len(value) > 255:
        raise BillingError("Invalid idempotency key")
    return value


class StripeGateway:
    """Keep credentials and retry settings on a single SDK instance."""

    def __init__(self) -> None:
        """Prepare transport without opening a connection."""
        if not config.settings.BILLING_ENABLED:
            raise BillingError("Billing disabled")
        self._api = stripe.StripeClient(
            config.settings.STRIPE_SECRET_KEY,
            stripe_version=config.settings.STRIPE_API_VERSION,
            http_client=stripe.RequestsClient(timeout=10),
            max_network_retries=2,
        ).v1

    @_request
    def create_customer(
        self,
        workspace_id: str,
        key: str,
        *,
        email: str | None = None,
        workspace_name: str | None = None,
    ) -> Payload:
        """Send the verified invoice address and workspace metadata."""
        metadata = {"workspace_id": workspace_id}
        if workspace_name is not None:
            metadata["workspace_name"] = workspace_name
        return self._api.customers.create(
            {"metadata": metadata, **({"email": email} if email else {})},
            options={"idempotency_key": _key(key)},
        ).to_dict()

    @_request
    def create_checkout(
        self, workspace_id: str, customer: str, price: str, key: str
    ) -> Payload:
        """Create a subscription checkout without discounts.

        Args:
            workspace_id: Authorized tenant for both session and subscription.
            customer: Stripe customer already associated with that tenant.
            price: Configured recurring price reference.
            key: Stable retry identity for this checkout attempt.

        Returns:
            Session data for the caller. Never log the returned URL.

        Raises:
            BillingError: Invalid price, disabled deployment or SDK failure.
        """
        if price not in {p.price_id for p in entitlements.prices()}:
            raise BillingMisconfigured("Unconfigured price")
        metadata = {"workspace_id": workspace_id}
        return self._api.checkout.sessions.create(
            {
                "customer": customer,
                "mode": "subscription",
                "line_items": [{"price": price, "quantity": 1}],
                "client_reference_id": workspace_id,
                "metadata": metadata,
                "subscription_data": {"metadata": metadata},
                "success_url": config.settings.BILLING_SUCCESS_URL,
                "cancel_url": config.settings.BILLING_CANCEL_URL,
                "allow_promotion_codes": False,
            },
            options={"idempotency_key": _key(key)},
        ).to_dict()

    @_request
    def create_portal(self, customer: str, key: str) -> Payload:
        """Return a customer portal session with a trusted return URL."""
        return self._api.billing_portal.sessions.create(
            {
                "customer": customer,
                "return_url": config.settings.BILLING_CANCEL_URL,
            },
            options={"idempotency_key": _key(key)},
        ).to_dict()

    @_request
    def retrieve_customer(self, identifier: str) -> Payload:
        """Read customer identity from Stripe rather than delivery metadata."""
        return self._api.customers.retrieve(identifier).to_dict()

    @_request
    def retrieve_subscription(self, identifier: str) -> Payload:
        """Fetch current state without caching the provider response."""
        return self._api.subscriptions.retrieve(identifier).to_dict()

    @_request
    def list_subscriptions(self, customer: str, limit: int) -> Payload:
        """Include canceled contracts and follow pages before returning.

        Args:
            customer: Server-side mapping for the selected workspace.
            limit: Page size. An older active plan may be on another page.

        Returns:
            Complete subscription list for selection by the billing service.
        """
        page = self._api.subscriptions.list(
            {"customer": customer, "status": "all", "limit": limit}
        )
        return {"data": [item.to_dict() for item in page.auto_paging_iter()]}

    @_request
    def list_invoices(
        self, customer: str, limit: int, starting_after: str | None = None
    ) -> Payload:
        """Read a bounded invoice page without following pagination links."""
        return self._api.invoices.list(
            {
                "customer": customer,
                "limit": limit,
                **(
                    {"starting_after": starting_after} if starting_after else {}
                ),
            }
        ).to_dict()

    @_request
    def retrieve_price(self, identifier: str) -> Payload:
        """Return provider price data for comparison with the catalog."""
        return self._api.prices.retrieve(identifier).to_dict()


def verify(*, dry_run: bool, client: BillingClient | None = None) -> bool:
    """Compare catalog terms with Stripe without printing provider data.

    Args:
        dry_run: Check validated configuration alone without creating a client.
        client: Optional offline implementation of the provider protocol.

    Returns:
        True when enabled and all requested checks match. Prints only mode,
        tier, interval and outcome. SDK failures propagate as BillingError.
    """
    if not config.settings.BILLING_ENABLED:
        raise BillingError("Billing disabled")
    print("Billing mode", config.settings.STRIPE_MODE)
    if dry_run:
        print("Configuration valid. Prices unchecked.")
        return True
    gateway: BillingClient = client or StripeGateway()
    ok = True
    for price in entitlements.prices():
        data = gateway.retrieve_price(price.price_id)
        recurring = data.get("recurring")
        match = (
            isinstance(recurring, dict)
            and recurring.get("interval") == price.interval
            and recurring.get("interval_count") == 1
            and data.get("currency") == price.currency
            and data.get("unit_amount") == price.amount
            and data.get("livemode") is (config.settings.STRIPE_MODE == "live")
        )
        print(price.plan, price.interval, "match" if match else "mismatch")
        ok = ok and match
    return ok
