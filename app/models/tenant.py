"""Attach workspace and creator references to tenant records.

The default workspace supports legacy inserts. The mixin does not add
query filters or infer the caller from a session.
"""

from sqlalchemy import ForeignKey
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

# Import registers identity tables before metadata.create_all in local
# tools/tests.
from app.models.identity import DEFAULT_WORKSPACE_ID


class TenantRecord:
    """Keep ownership distinct from optional human attribution.

    Attributes:
        workspace_id: Required workspace, defaulting to the legacy tenant.
        created_by_user_id: User reference when a creator is recorded.
    """

    workspace_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("workspaces.id"),
        nullable=False,
        default=DEFAULT_WORKSPACE_ID,
        server_default=DEFAULT_WORKSPACE_ID.replace("-", ""),
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id"),
        nullable=True,
    )
