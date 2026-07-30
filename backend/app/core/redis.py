"""Redis client management.

Redis serves multiple purposes in the system:
- Caching frequently accessed market data and computed indicators
- Pub/Sub for real-time event distribution between services
- Rate limiting for external API calls
- Session storage (future authentication support)

Architectural decision: A single async Redis connection pool is shared across
the application. Individual services obtain connections via the get_redis
dependency, ensuring proper connection lifecycle management.
"""

from collections.abc import AsyncGenerator

import redis.asyncio as aioredis

from app.core.config import get_settings

settings = get_settings()

redis_pool = aioredis.ConnectionPool.from_url(
    settings.redis_url,
    max_connections=20,
    decode_responses=True,
)


async def get_redis() -> AsyncGenerator[aioredis.Redis, None]:
    """FastAPI dependency that yields a Redis client from the connection pool."""
    client = aioredis.Redis(connection_pool=redis_pool)
    try:
        yield client
    finally:
        await client.aclose()
