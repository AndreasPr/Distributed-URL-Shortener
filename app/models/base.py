"""Share a metadata registry across mapped tables.

Models join the registry when imported. Schema changes belong in migrations.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Collect mapped tables for schema inspection and local database setup."""

    pass
