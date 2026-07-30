"""Shared FastAPI dependencies.

Dependencies defined here can be injected into any endpoint using
FastAPI's `Depends()` mechanism. This keeps route handlers focused on
business logic while cross-cutting concerns remain centralized.
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis
from app.core.security import AuthPrincipal, get_current_principal


# Type aliases for cleaner endpoint signatures
DBSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[object, Depends(get_redis)]
CurrentPrincipal = Annotated[AuthPrincipal, Depends(get_current_principal)]
