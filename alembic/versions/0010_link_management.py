"""Add link metadata and reversible archive state without rewriting URL rows.

Deployment extends the link editor storage. Existing links receive no
generated titles or tags.
"""

import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add nullable fields under DDL locks and index the new tag table."""
    op.add_column("urls", sa.Column("title", sa.String(120), nullable=True))
    op.add_column(
        "urls", sa.Column("archived_at", sa.TIMESTAMP(), nullable=True)
    )
    op.create_table(
        "link_tags",
        sa.Column(
            "url_id",
            sa.Integer(),
            sa.ForeignKey("urls.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
        ),
        sa.Column("tag", sa.String(32), primary_key=True),
    )
    op.create_index(
        "ix_link_tags_workspace_tag", "link_tags", ["workspace_id", "tag"]
    )
    if op.get_context().dialect.name == "postgresql":
        op.execute("ALTER TABLE link_tags ENABLE ROW LEVEL SECURITY")
        op.execute("REVOKE ALL ON TABLE link_tags FROM PUBLIC")
        for role in ("anon", "authenticated"):
            op.execute(
                (
                    f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles "
                    f"WHERE rolname = '{role}') THEN REVOKE ALL ON TABLE "
                    f"link_tags FROM {role}; END IF; END $$"
                )
            )


def downgrade() -> None:
    """Remove tag storage and discard archive timestamps and titles."""
    op.drop_table("link_tags")
    op.drop_column("urls", "archived_at")
    op.drop_column("urls", "title")
