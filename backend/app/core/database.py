"""Database engine and session management.

We use SQLAlchemy 2.0 async with asyncpg for PostgreSQL. The session factory
and dependency injection are configured here to keep database concerns
centralized.

Architectural decision: Async sessions are used throughout to ensure the API
remains non-blocking under high concurrency. If PostgreSQL is offline or unauthenticated,
get_db yields None so repositories gracefully use in-memory state.
"""

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession | None, None]:
    """FastAPI dependency that yields a database session or None if Postgres is unavailable.

    The session is automatically closed after the request completes.
    """
    try:
        async with async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    except Exception as e:
        logger.debug("Database session unavailable (in-memory mode active): %s", e)
        yield None
