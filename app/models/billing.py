"""Map workspace subscriptions and minimal webhook receipts.

Payment details and provider payloads stay outside these tables.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint
from sqlalchemy import false
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import Text
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base


class BillingCustomer(Base):
    """Associate a workspace with one unique Stripe customer.

    Attributes:
        workspace_id: Tenant key, removed with the workspace.
        stripe_customer_id: Provider reference without contact data.
        created_at: UTC mapping creation time.
    """

    __tablename__ = "billing_customers"
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    stripe_customer_id: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class BillingSubscription(Base):
    """Retain one subscription per workspace, including terminal states.

    Attributes:
        workspace_id: Cascading tenant primary key.
        stripe_subscription_id: Unique provider reference.
        stripe_price_id: Configured recurring price.
        plan: Purchased tier even after access ends.
        billing_interval: Month or year.
        status: Provider lifecycle state.
        current_period_end: UTC end of the single item period.
        cancel_at_period_end: Scheduled cancellation, without early downgrade.
        past_due_since: Start of the current delinquency, otherwise null.
        updated_at: UTC time of the last distinct state.
    """

    __tablename__ = "billing_subscriptions"
    __table_args__ = (
        CheckConstraint("plan IN ('pro','team')"),
        CheckConstraint("billing_interval IN ('month','year')"),
        CheckConstraint(
            "status IN ('incomplete','incomplete_expired','trialing',"
            "'active','past_due','canceled','unpaid','paused')"
        ),
    )
    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    stripe_subscription_id: Mapped[str] = mapped_column(Text, unique=True)
    stripe_price_id: Mapped[str] = mapped_column(Text)
    plan: Mapped[str] = mapped_column(Text)
    billing_interval: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    current_period_end: Mapped[datetime]
    cancel_at_period_end: Mapped[bool] = mapped_column(server_default=false())
    past_due_since: Mapped[datetime | None]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


class StripeEvent(Base):
    """Reserve event IDs for deduplication without storing payloads.

    Attributes:
        event_id: Provider event identifier.
        event_type: Event category.
        livemode: Provider environment marker.
        received_at: UTC receipt time for retention scans.
        processed_at: UTC completion time, absent while pending.
        outcome: Optional processing result code.
    """

    __tablename__ = "stripe_events"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)
    event_type: Mapped[str] = mapped_column(Text)
    livemode: Mapped[bool]
    received_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), index=True
    )
    processed_at: Mapped[datetime | None]
    outcome: Mapped[str | None] = mapped_column(Text)
