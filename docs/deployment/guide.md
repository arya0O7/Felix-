# Deployment Guide

## Docker Deployment

### Development
```bash
docker compose up -d
```

### Production
```bash
# Set production secrets in .env
cp .env.example .env
# Edit .env with production values

# Deploy with production compose
docker compose -f docker-compose.prod.yml up -d --build
```

## Environment Variables

All configuration is managed via environment variables with the `HERMES_` prefix. See `.env.example` for the full list.

### Required for Production

| Variable | Description |
|----------|-------------|
| `HERMES_POSTGRES_PASSWORD` | Strong PostgreSQL password |
| `HERMES_DEBUG` | Must be `false` |
| `HERMES_LOG_LEVEL` | Set to `INFO` or `WARNING` |
| `HERMES_CORS_ORIGINS` | Allowed frontend origins |

## Infrastructure

- **PostgreSQL 16**: Primary data store
- **Redis 7**: Caching, pub/sub, rate limiting
- **Nginx**: Frontend static serving + reverse proxy
- **Uvicorn**: ASGI server with worker scaling

## Health Checks

Both `docker-compose.yml` and `docker-compose.prod.yml` include health checks for PostgreSQL and Redis. The backend application exposes `/health/health` (liveness) and `/health/ready` (readiness) endpoints for container orchestration.
