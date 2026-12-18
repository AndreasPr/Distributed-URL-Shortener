"""Persist per-user email-check attempts across API replicas.

Deployment makes the last email check available across processes. It does
not contact the identity service or verify existing accounts.
"""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Lock users briefly to add a nullable check timestamp without backfill."""
    op.add_column(
        "users", sa.Column("email_verification_checked_at", sa.TIMESTAMP())
    )


def downgrade() -> None:
    """Drop the column and discard the recorded check times."""
    op.drop_column("users", "email_verification_checked_at")
