"""Serialize schema upgrades across starting processes.

The advisory lock belongs to the migration transaction. It does not
require a persistent session or coordinate application writes.
"""

from sqlalchemy import create_engine
from sqlalchemy import pool
from sqlalchemy import text

from alembic import command
from alembic.config import Config
from app.core.config import settings

MIGRATION_LOCK = 831517423


def migrate() -> None:
    """Upgrade to Alembic head under a PostgreSQL advisory lock.

    Use a separate connection with a two-second lock timeout and a
    sixty-second statement timeout. Commit on success or roll back on
    failure, then dispose of the engine even if upgrading failed.

    Raises:
        SQLAlchemyError: Connection, lock acquisition or SQL execution failed.
        CommandError: Alembic could not resolve or apply the revision.
    """
    engine = create_engine(
        settings.DB_URL,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 2},
    )
    try:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL statement_timeout = '60000ms'"))
            connection.execute(text("SET LOCAL lock_timeout = '2000ms'"))
            # Transaction-scoped locks cannot leak to another pooler client.
            connection.execute(
                text("SELECT pg_advisory_xact_lock(:key)"),
                {"key": MIGRATION_LOCK},
            )
            config = Config("alembic.ini")
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
    finally:
        engine.dispose()
