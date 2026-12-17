"""Store workspace credentials without retaining the issued secret.

The row carries scopes and revocation state. Authentication applies them
to requests and checks the optional creator separately.
"""

from datetime import datetime

from sqlalchemy import func
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import TIMESTAMP
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.tenant import TenantRecord
from app.models.url import Base


class APIKey(TenantRecord, Base):
    """Identify a workspace key after its one-time secret has been shown.

    Attributes:
        id: Stable identifier for revocation.
        name: Required operator label, up to 100 characters.
        key_hash: Unique digest used for lookup.
        prefix: Display hint of up to eight characters.
        scopes: Granted operations stored as a JSON list.
        created_at: Database issuance timestamp.
        revoked_at: Null until revoked. Revocation retains the row.
        last_used_at: Null when no use has been recorded.
    """

    __tablename__ = "api_keys"
    __table_args__ = (
        Index("ix_api_keys_workspace_revoked", "workspace_id", "revoked_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    prefix: Mapped[str] = mapped_column(String(8), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.now(), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True
    )
