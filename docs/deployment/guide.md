# Deployment Guide

Two services deploy together: **Hermes X** (`:8000`) and **OmniTrader** (`:8100`). OmniTrader is an optional peer — Hermes X starts and serves without it, returning `503` from `/api/v1/omnitrader/*`.

## Docker Deployment

### Development

```bash
cp .env.example .env      # compose reads the ROOT .env, not backend/.env
docker compose up -d
```

Brings up postgres, redis, backend (`:8000`), omnitrader (`:8100`), frontend (`:80`).

### Production

```bash
cp .env.example .env
# edit .env with production values — see "Required for production" below
docker compose -f docker-compose.prod.yml up -d --build
```

Adds an observability stack on top of the dev services. `omnitrader` in the prod file is **internal-only** — it publishes no host port and is reachable only over `hermes-network` at `http://omnitrader:8100`.

| Service | Host port |
|---------|-----------|
| backend | 8000 |
| frontend (Nginx) | 80 |
| omnitrader | *internal only* |
| postgres, redis | *internal only* |
| prometheus | 9090 |
| grafana | 3001 → container 3000 |
| loki | 3100 |
| alertmanager | 9093 |

## Environment Variables

All Hermes X configuration is read from `HERMES_`-prefixed environment variables. See `.env.example` for the full list.

Note that `docker compose` reads the **root** `.env`, while local uvicorn reads `backend/.env` — `.env` resolves relative to the working directory. Keep both in sync or symlink one to the other.

### Required for production

| Variable | Requirement |
|----------|-------------|
| `HERMES_JWT_SECRET` | **At least 32 characters.** `validate_security()` refuses shorter values at startup. Generate with `python3 -c "import secrets; print(secrets.token_hex(24))"`. |
| `HERMES_POSTGRES_PASSWORD` | Strong password. The values `hermes_secret`, `change_me_in_production` and `hermes-development-secret-change-me` are **explicitly rejected**. Compose fails fast if it is unset. |
| `HERMES_POSTGRES_USER` | Defaults to `hermes`. |
| `HERMES_POSTGRES_DB` | Defaults to `hermes_x`. |
| `HERMES_ENVIRONMENT` | Must be `production`. **This is what disables the development token endpoint** — see below. |
| `HERMES_DEBUG` | Must be `false`. |
| `HERMES_LOG_LEVEL` | `INFO` or `WARNING`. |
| `HERMES_CORS_ORIGINS` | Allowed frontend origins. |
| `HERMES_OMNITRADER_URL` | `http://omnitrader:8100` inside compose. |
| `GRAFANA_PASSWORD` | Grafana admin password. Defaults to `hermes` — **change it**. |

`docker-compose.prod.yml` hardcodes `HERMES_ENVIRONMENT=production`, `HERMES_DEBUG=false`, `HERMES_LOG_LEVEL=INFO` and `HERMES_OMNITRADER_URL` in the backend service, so they override whatever is in `.env`.

## Security: the development token endpoint

`POST /api/v1/auth/token` mints a JWT with **all permissions** and no credential check. It is a development affordance.

Its only guard is `HERMES_ENVIRONMENT`: the endpoint returns `403` when the value is `production` or `prod`, and serves tokens for **any other value**, including unset. `docker-compose.prod.yml` sets it explicitly, which is what closes the endpoint.

**If you deploy outside that compose file — Kubernetes, a bare uvicorn, a different orchestrator — you must set `HERMES_ENVIRONMENT=production` yourself.** Forgetting it leaves an unauthenticated endpoint that grants full API access, including order execution. Verify after every deploy:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<host>/api/v1/auth/token \
  -H 'content-type: application/json' -d '{}'
```

Expect `403`. Anything else means the endpoint is live.

Also note that `/api/v1/health/*` and the un-gated `/api/v1/market/*` mount require no token by design. Everything else on `/api/v1/*` requires a bearer token.

## Infrastructure

- **PostgreSQL 16** — primary data store. Named volume `postgres_data`.
- **Redis 7** — caching, pub/sub, rate limiting. AOF persistence, 256 MB `allkeys-lru`. Volume `redis_data`.
- **Nginx** — frontend static serving + reverse proxy.
- **Uvicorn** — ASGI server with worker scaling.
- **Prometheus / Grafana / Loki / Alertmanager** — metrics, dashboards, logs, alerting. Config under `infrastructure/`; volumes `prometheus_data`, `grafana_data`, `loki_data`. Prometheus retains 30 days.

Resource limits are set per service via `deploy.resources`; backend gets 2 CPU / 1 GB, omnitrader 1 CPU / 512 MB.

## Health Checks

Postgres and Redis have compose-level healthchecks, and `backend` gates on `service_healthy` for both. `omnitrader` deliberately has **no** `depends_on` from the backend — it is an optional peer, and making the backend wait on it would turn an optional dependency into a hard one.

Application probes:

| Path | Purpose |
|------|---------|
| `/api/v1/health` | Liveness |
| `/api/v1/health/ready` | Readiness — checks dependent service connectivity |
| `/api/v1/health/health/liveness` | Kubernetes liveness |
| `/api/v1/health/health/readiness` | Kubernetes readiness |
| `/api/v1/health/health/metrics` | Metrics |
| `/api/v1/omnitrader/health` | Bridge status. Always `200`; read the `connected` boolean. |

All health paths are un-gated — no bearer token needed, so orchestrators can probe them directly.

Use `/api/v1/omnitrader/health` for bridge monitoring rather than any bridge data route: it reports peer state in the body instead of as a `503`, so it won't trip a naive HTTP-status alert when OmniTrader is intentionally down.

## Database migrations

Run after deploy, from `backend/`:

```bash
alembic upgrade head
```

**Caveat:** only `alembic/versions/001_initial_schema.py` exists, against 20 model files. Migration coverage lags the models — verify the schema matches before relying on `upgrade head` in production.

## Post-deploy checklist

1. `POST /api/v1/auth/token` returns **403**.
2. `GET /api/v1/health/ready` returns `200` with database and redis both up.
3. `GET /api/v1/omnitrader/health` returns `200` with `connected: true`.
4. An arbitrary `/api/v1/*` route returns `401` without a token.
5. Grafana is not on the default `hermes` password.
6. `HERMES_DEBUG` is `false` — confirm `/docs` behaviour matches your intent.
