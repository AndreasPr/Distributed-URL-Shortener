"""Build the process connection pool and lend sessions to requests.

Pool construction failure leaves the factory unavailable. Callers own
commits and must not share a session between concurrent requests.
"""

from collections.abc import Generator
import logging

from sqlalchemy import Connection
from sqlalchemy import create_engine
from sqlalchemy import Engine
from sqlalchemy import event
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

engine: Engine | None
SessionLocal: sessionmaker[Session] | None

try:
    engine = create_engine(
        settings.DB_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=2 if settings.APP_ROLE == "all" else 10,
        pool_recycle=300 if settings.APP_ROLE == "all" else -1,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 5,
            **(
                {}
                if settings.APP_ROLE == "all"
                else {
                    "options": "-c statement_timeout=5000 -c lock_timeout=2000"
                }
            ),
        },
    )

    @event.listens_for(engine, "begin")
    def transaction_limits(connection: Connection) -> None:
        """Bound PostgreSQL statement and lock waits in combined mode.

        Args:
            connection: Newly begun transaction. Other roles set limits at
                connection time instead.

        Raises:
            SQLAlchemyError: The database rejected a transaction setting.
        """
        # SET LOCAL is transaction-scoped, compatible with transaction poolers.
        if settings.APP_ROLE != "all":
            return
        connection.exec_driver_sql("SET LOCAL statement_timeout = '5000ms'")
        connection.exec_driver_sql("SET LOCAL lock_timeout = '2000ms'")

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as exc:  # pragma: no cover - defensive
    # Keep import possible when engine construction fails.
    logger.exception("Failed to create DB engine at import: %s", exc)
    engine = None
    SessionLocal = None


def get_db() -> Generator[Session, None, None]:
    """Close the request session on exit, including on handler failure.

    Yields:
        A fresh session without autoflush. Closing releases its connection
        and rolls back any unfinished transaction.

    Raises:
        RuntimeError: Engine initialization left no session factory.
    """
    if SessionLocal is None:
        raise RuntimeError("Database not configured")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
