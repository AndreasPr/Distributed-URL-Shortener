"""Allow anonymous link origins and create their system workspace.

Deployment inserts the reserved workspace and changes the URL constraint. It
does not enable anonymous creation. Downgrading removes anonymous links.
"""

from alembic import op
from app.models.identity import ANONYMOUS_WORKSPACE_ID

revision = "0016"
down_revision = "0015"
branch_labels = depends_on = None


def workspace() -> str:
    """Render the reserved workspace UUID as unhyphenated database text."""
    return ANONYMOUS_WORKSPACE_ID.replace("-", "")


def origin_check(values: str) -> None:
    """Replace the named constraint during upgrade or rollback.

    Args:
        values: Trusted SQL literal list supplied by this revision only.
    """
    with op.batch_alter_table("urls") as batch:
        batch.drop_constraint("ck_urls_created_via", type_="check")
        batch.create_check_constraint(
            "ck_urls_created_via", f"created_via IN ({values})"
        )


def upgrade() -> None:
    """Replace the origin check under lock and insert the reserved workspace."""
    origin_check("'human','api','agent','anonymous'")
    op.execute(
        (
            f"INSERT INTO workspaces(id,name,slug,plan) VALUES "
            f"('{workspace()}','Anonymous "
            f"system','_anonymous_system','free')"
        )
    )


def downgrade() -> None:
    """Delete anonymous links and their workspace and restore the old check."""
    op.execute(f"DELETE FROM urls WHERE workspace_id='{workspace()}'")
    origin_check("'human','api','agent'")
    op.execute(f"DELETE FROM workspaces WHERE id='{workspace()}'")
