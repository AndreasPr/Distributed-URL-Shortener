"""Use application settings to run online or offline migrations.

Alembic loads application metadata and uses DATABASE_URL or DB_URL. Offline
execution renders SQL. Online execution reuses a supplied connection or
opens a short-lived engine. Importing this module runs the selected
migration context.
"""

from sqlalchemy import create_engine
from sqlalchemy import pool
from sqlalchemy.engine import Connection

from alembic import context
from app.core.config import settings
from app.models.analytics import Analytics
from app.models.api_key import APIKey
import app.models.trust  # noqa: F401 - register trust-control tables
from app.models.url import Base
from app.models.url_verdict import AbuseOutbox
from app.models.url_verdict import URLVerdict

# Import both models to populate the shared metadata.
target_metadata = Base.metadata
assert Analytics.__table__.metadata is target_metadata
assert APIKey.__table__.metadata is target_metadata
assert URLVerdict.__table__.metadata is target_metadata
assert AbuseOutbox.__table__.metadata is target_metadata


def migrate(connection: Connection) -> None:
    """Run pending operations inside the configured Alembic transaction.

    Args:
        connection: Online connection owned by the caller. Schema comparisons
            include types and server defaults.

    Raises:
        SQLAlchemyError: The database rejected a migration operation.
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        url=settings.DB_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    connection = context.config.attributes.get("connection")
    if connection is not None:
        migrate(connection)
    else:
        engine = create_engine(
            settings.DB_URL,
            poolclass=pool.NullPool,
            connect_args={
                "connect_timeout": 5,
                "options": "-c statement_timeout=60000 -c lock_timeout=5000",
            },
        )
        try:
            with engine.connect() as connection:
                migrate(connection)
        finally:
            engine.dispose()
