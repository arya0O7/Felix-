"""SQLAlchemy declarative base for all ORM models.

Architectural decision: A single shared Base is used across all models
so that Alembic's autogenerate can detect all tables in one pass.
The Base is kept in app.models to avoid circular imports — ORM models
import from here, never the other way around.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base for all database models."""

    pass
