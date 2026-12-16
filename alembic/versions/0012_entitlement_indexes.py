"""Index workspace stock counts; no data, RLS or privilege changes."""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_urls_workspace_deleted", "urls", ["workspace_id", "deleted_at"]
    )
    op.create_index(
        "ix_api_keys_workspace_revoked",
        "api_keys",
        ["workspace_id", "revoked_at"],
    )


def downgrade():
    op.drop_index("ix_api_keys_workspace_revoked", table_name="api_keys")
    op.drop_index("ix_urls_workspace_deleted", table_name="urls")
