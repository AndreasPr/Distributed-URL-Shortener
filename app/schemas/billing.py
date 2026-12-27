"""Define the browser-visible billing contract.

Only explicit projections of provider data cross the HTTP boundary.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict

Tier = Literal["pro", "team"]
Interval = Literal["month", "year"]


class StrictModel(BaseModel):
    """Reject extra fields and implicit type conversions."""

    model_config = ConfigDict(strict=True, extra="forbid")


class CheckoutRequest(StrictModel):
    """Choose a paid workspace plan and recurring interval."""

    plan: Tier
    interval: Interval


class BillingURL(StrictModel):
    """Open this temporary Stripe session in the browser."""

    url: str


class DisplayPrice(StrictModel):
    """Recurring amount in cents for one billing interval."""

    interval: Interval
    amount: int
    currency: Literal["usd"]


class PaidPlan(StrictModel):
    """Available workspace limits and monthly and yearly prices."""

    id: Tier
    daily: int
    total: int
    members: int
    api_keys: int
    bulk_rows: int
    bulk_enabled: bool
    password_enabled: bool
    bio_pages: int
    bio_links: int
    prices: list[DisplayPrice]


class BillingSummary(StrictModel):
    """Current workspace access and any scheduled subscription changes."""

    enabled: bool
    plan: str
    effective_plan: str
    mode: Literal["test", "live"] | None = None
    status: str | None = None
    interval: Interval | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool | None = None
    past_due_since: datetime | None = None
    grace_ends_at: datetime | None = None
    plans: list[PaidPlan] | None = None
    checkout_paused: bool = False
    has_customer: bool | None = None


class Invoice(StrictModel):
    """Invoice with Unix creation time and amounts in minor units."""

    id: str
    number: str | None
    status: str | None
    created: int
    currency: str
    amount_due: int
    amount_paid: int
    hosted_invoice_url: str | None
    invoice_pdf: str | None


class InvoicePage(StrictModel):
    """Invoices for one workspace and the cursor for the next page."""

    items: list[Invoice]
    has_more: bool
    next_cursor: str | None
