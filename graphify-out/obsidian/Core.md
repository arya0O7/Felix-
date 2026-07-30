# Core

## Purpose
Foundation layer: config, database, Redis, security, clock abstraction.

## Components
- [[Config]] - HERMES_ env vars via pydantic-settings
- [[Database]] - asyncpg/SQLAlchemy async
- [[Redis]] - Caching and pub/sub
- [[Security]] - Authentication, authorization
- [[Clock Abstraction]] - Time handling for testing

## Connections
- Used by all modules via dependency injection
- Configures [[Event Bus]], [[Middleware]]

## Files
- `backend/app/core/config.py`
- `backend/app/core/database.py`
- `backend/app/core/redis.py`
- `backend/app/core/security.py`

#core #config #database #redis
