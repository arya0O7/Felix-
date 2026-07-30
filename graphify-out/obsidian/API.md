# API

## Purpose
Versioned REST endpoints. URL-based `/api/v1/`. All routes registered in router.py.

## Components
- [[Router]] - Route registration
- [[Endpoints]] - Domain-specific routes
- [[DI System]] - FastAPI dependency injection

## Connections
- Calls [[Market Data]], [[Market Structure]], [[Smart Money]], etc. via services
- Uses [[Middleware]] for cross-cutting concerns
- Instantiates services in [[Core]] lifespan

## Files
- `backend/app/api/v1/router.py`
- `backend/app/api/v1/endpoints/`

#api #rest #fastapi
