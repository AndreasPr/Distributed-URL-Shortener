"""Add optional password protection; existing links remain unprotected."""

import sqlalchemy as sa

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "urls", sa.Column("password_hash", sa.String(255), nullable=True)
    )
    op.add_column(
        "urls", sa.Column("password_set_at", sa.TIMESTAMP(), nullable=True)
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


def downgrade():
    op.drop_column("urls", "password_set_at")
    op.drop_column("urls", "password_hash")
