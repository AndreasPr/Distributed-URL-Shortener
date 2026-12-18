"""Nullable informational origin; never infer or backfill historical\
 attribution.

Deployment permits future writers to record origin metadata. Historical
links retain unknown origins.
"""

import sqlalchemy as sa

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add nullable attribution and validate the check under table locks."""
    op.add_column(
        "urls", sa.Column("created_via", sa.String(16), nullable=True)
    )
    op.add_column(
        "urls", sa.Column("agent_label", sa.String(40), nullable=True)
    )
    with op.batch_alter_table("urls") as batch:
        batch.create_check_constraint(
            "ck_urls_created_via", "created_via IN ('human', 'api', 'agent')"
        )
    if op.get_context().dialect.name == "postgresql":
        op.execute("ALTER TABLE urls ENABLE ROW LEVEL SECURITY")
        op.execute("REVOKE ALL ON TABLE urls FROM PUBLIC")
        for role in ("anon", "authenticated"):
            op.execute(
                (
                    f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles "
                    f"WHERE rolname = '{role}') THEN REVOKE ALL ON TABLE "
                    f"urls FROM {role}; END IF; END $$"
                )
            )


def downgrade() -> None:
    """Drop the check and discard origin and agent label values."""
    with op.batch_alter_table("urls") as batch:
        batch.drop_constraint("ck_urls_created_via", type_="check")
        batch.drop_column("agent_label")
        batch.drop_column("created_via")
