"""Workspace bio presentation and references to existing safe short links.

Deployment stores page presentation separately from the existing link
destinations. It does not publish any page.
"""

import sqlalchemy as sa

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add page and reference tables without copying destinations."""
    op.create_table(
        "bio_pages",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("handle", sa.String(30), nullable=False, unique=True),
        sa.Column("display_name", sa.String(60), nullable=False),
        sa.Column("bio", sa.String(280), nullable=False),
        sa.Column("theme", sa.String(30), nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False),
        sa.Column("disabled_at", sa.TIMESTAMP()),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_table(
        "bio_links",
        sa.Column(
            "page_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("bio_pages.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "url_id",
            sa.Integer(),
            sa.ForeignKey("urls.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("title", sa.String(60), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
    )
    if op.get_context().dialect.name == "postgresql":
        for table in ("bio_pages", "bio_links"):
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
    """Discard page references and pages while retaining short links."""
    op.drop_table("bio_links")
    op.drop_table("bio_pages")
