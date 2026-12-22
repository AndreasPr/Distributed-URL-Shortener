"""Create workspace billing references and webhook receipt storage.

No existing workspace is enrolled or modified.
"""

import sqlalchemy as sa

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = depends_on = None


def upgrade() -> None:
    """Constrain provider references and restrict public database clients."""
    op.create_table(
        "billing_customers",
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("stripe_customer_id", sa.Text, nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime,
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_table(
        "billing_subscriptions",
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "stripe_subscription_id", sa.Text, nullable=False, unique=True
        ),
        sa.Column("stripe_price_id", sa.Text, nullable=False),
        sa.Column("plan", sa.Text, nullable=False),
        sa.Column("billing_interval", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("current_period_end", sa.DateTime, nullable=False),
        sa.Column(
            "cancel_at_period_end",
            sa.Boolean,
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("past_due_since", sa.DateTime),
        sa.Column(
            "updated_at",
            sa.DateTime,
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("plan IN ('pro','team')"),
        sa.CheckConstraint("billing_interval IN ('month','year')"),
        sa.CheckConstraint(
            "status IN ('incomplete','incomplete_expired',"
            "'trialing','active','past_due','canceled','unpaid','paused')"
        ),
    )
    op.create_table(
        "stripe_events",
        sa.Column("event_id", sa.Text, primary_key=True),
        sa.Column("event_type", sa.Text, nullable=False),
        sa.Column("livemode", sa.Boolean, nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime,
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("processed_at", sa.DateTime),
        sa.Column("outcome", sa.Text),
    )
    op.create_index(
        "ix_stripe_events_received_at", "stripe_events", ["received_at"]
    )
    if op.get_context().dialect.name == "postgresql":
        for table in (
            "billing_customers",
            "billing_subscriptions",
            "stripe_events",
        ):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON TABLE {table} FROM PUBLIC")
            for role in ("anon", "authenticated"):
                op.execute(
                    (
                        f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles "
                        f"WHERE rolname = '{role}') THEN REVOKE ALL ON TABLE "
                        f"{table} FROM {role}; END IF; END $$"
                    )
                )


def downgrade() -> None:
    """Drop billing data and its indexes while preserving workspace rows."""
    for table in (
        "stripe_events",
        "billing_subscriptions",
        "billing_customers",
    ):
        op.drop_table(table)
