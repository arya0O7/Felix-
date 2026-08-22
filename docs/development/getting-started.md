# Getting Started

This repository holds two services: **Hermes X** (`backend/`, port 8000) and **OmniTrader** (`omnitrader/`, port 8100), plus a frontend for each. They are separate processes joined by an HTTP bridge.

## Prerequisites

- Python 3.12+ (`backend/pyproject.toml` declares `requires-python = ">=3.12"`). 3.10 does **not** work — `backend/app/` uses `datetime.UTC`, which is 3.11+.
- Node.js 20+
- Git
- Docker & Docker Compose — **optional**, only for Postgres/Redis or the containerised path

Postgres and Redis are **not required** for local development: `get_db` catches connection failure and repositories fall back to in-memory state.

## Step 1 — Configuration (do this first)

The backend **will not start** without it. `Settings` declares `jwt_secret`, `postgres_user`, `postgres_password`, and `postgres_db` with no defaults, and `database.py` calls `get_settings()` at module import — so a missing var raises `ValidationError` before anything else runs.

```bash
cp .env.example backend/.env
```

`.env` resolves **relative to the working directory**, and uvicorn runs from `backend/`. The file must be at `backend/.env`, not the repo root.

Now edit `backend/.env`:

- `HERMES_JWT_SECRET` — at least **32 characters**, or `validate_security()` rejects it
- `HERMES_POSTGRES_PASSWORD` — anything except `hermes_secret`, `change_me_in_production`, or `hermes-development-secret-change-me`, all of which are explicitly rejected

Generate a secret:

```bash
python3 -c "import secrets; print(secrets.token_hex(24))"
```

Caveat worth knowing: pydantic-settings loads `.env` into `Settings`, **not** into `os.environ`. Code that reads `os.environ` directly — the MT5 broker config, for one — does not see these values. The broker degrades gracefully; `MetaTrader5` is Windows-only, so on macOS/Linux you'll see a warning at startup and the app continues.

## Step 2 — Hermes X backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Check `python --version` before creating the venv. On a 3.10 interpreter every `app.*` import fails with `ImportError: cannot import name 'UTC' from 'datetime'`.

Verify:

```bash
curl http://localhost:8000/api/v1/health
```

Expect `200`. If you want Postgres and Redis after all:

```bash
docker compose up -d postgres redis
```

## Step 3 — OmniTrader backend

Separate terminal. OmniTrader's package root is the **repo root**, so launch from there, not from `omnitrader/`. It has its own dependency set — `requirements.txt` at the repo root is OmniTrader's, not Hermes X's.

```bash
pip install -r requirements.txt
uvicorn omnitrader.api.server:app --reload --port 8100
```

Verify:

```bash
curl http://localhost:8100/health
```

Skipping this step is fine. Hermes X starts without it; bridge routes return `503` until OmniTrader is up.

## Step 4 — Frontends

One terminal each:

```bash
cd frontend && npm install && npm run dev          # :5173, proxies /api → :8000
cd omnitrader-ui && npm install && npm run dev     # :5174, axios → :8100
```

Override the OmniTrader UI target with `VITE_OMNITRADER_URL` if needed.

## Authentication

**Every `/api/v1/*` route requires a bearer token.** Auth cannot be disabled — `get_current_principal` raises `RuntimeError` if you try. Without a token you get `401` and the UI renders empty.

Mint a development token:

```bash
curl -s -X POST localhost:8000/api/v1/auth/token \
  -H 'content-type: application/json' \
  -d '{"subject":"dev","role":"admin"}'
```

Use it:

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/token -H 'content-type: application/json' -d '{}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -s -H "Authorization: Bearer $TOKEN" localhost:8000/api/v1/broker/status
```

This endpoint returns **403** when `HERMES_ENVIRONMENT` is `production` or `prod`, which `docker-compose.prod.yml` sets. It is a development affordance, not a user/session system.

The frontend handles this automatically — `frontend/src/lib/http.ts` fetches a token on first use, caches it in memory and `sessionStorage`, attaches the header, and retries once on 401 with a fresh token. Any new frontend API call should go through `fetchJson()` or `authFetch()` from that module rather than calling `fetch` directly.

## Port map

| Service | Port | URL |
|---------|------|-----|
| Hermes X API | 8000 | http://localhost:8000/docs |
| OmniTrader API | 8100 | http://localhost:8100/docs |
| Hermes X frontend | 5173 | http://localhost:5173 |
| omnitrader-ui | 5174 | http://localhost:5174 |
| PostgreSQL | 5432 | optional |
| Redis | 6379 | optional |

## Key endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/health` | none | Liveness probe |
| `GET` | `/api/v1/health/ready` | none | Readiness probe |
| `POST` | `/api/v1/auth/token` | none | Mint a dev token (403 in production) |
| `GET` | `/api/v1/omnitrader/health` | bearer | Bridge status — always 200, with a `connected` flag |
| `GET` | `/docs` | none | Swagger UI |
| `GET` | `/redoc` | none | ReDoc |

Full surface: [docs/api/endpoints.md](../api/endpoints.md) — 201 paths across 30 groups.

## Verifying the bridge

```bash
cd backend && python scripts/verify_bridge.py
```

Runs both apps in-process over `httpx.ASGITransport` — no sockets bound — and asserts the health routes respond, the auth round-trip works (401 without a token, 200 with one), and bridge routes degrade to `503` rather than `500` when OmniTrader is absent.

## Testing

```bash
cd backend && pytest -v                # Hermes X
cd backend && pytest -v --cov=app      # with coverage
pytest omnitrader/tests -v             # OmniTrader, from the repo root
```

## Linting

```bash
cd backend
ruff check .
black --check .
mypy app/ --ignore-missing-imports

cd ../frontend && npm run lint
```

## Pre-commit hooks

```bash
pre-commit install         # one-time
pre-commit run --all-files
```

## Docker

Optional. `docker compose` reads the **root** `.env`, not `backend/.env`:

```bash
cp .env.example .env
docker compose up -d
```

Brings up postgres, redis, backend (`:8000`), omnitrader (`:8100`), frontend (`:80`). `HERMES_POSTGRES_PASSWORD` is required — compose fails fast if it is unset rather than starting with a default.

## Troubleshooting

| Symptom | Cause |
|---------|-------|
| `ValidationError: N validation errors for Settings` at startup | Missing `HERMES_*` vars. The file must be `backend/.env`, not the repo root. |
| `jwt_secret` rejected | Shorter than 32 characters. |
| `postgres_password` rejected | One of the three blocked default values. |
| `401` on every UI panel | No bearer token. Check the network tab for the `Authorization` header; call `/api/v1/auth/token` by hand to confirm the endpoint works. |
| `403` on the token endpoint | `HERMES_ENVIRONMENT` is set to `production` or `prod`. |
| `503` from `/api/v1/omnitrader/*` | OmniTrader isn't running on `:8100`. Expected — start it or ignore it. |
| `Broker init failed: MT5_LOGIN missing` | The broker reads `os.environ`, which pydantic-settings doesn't populate. Harmless on macOS/Linux — `MetaTrader5` is Windows-only. |
| `MetaTrader5 package not installed` | Expected off Windows. The app continues. |
| Kronos weight download 403, yfinance 403 | Blocked outbound network. Both paths fall back. |
| Frontend can't reach the API | Check `frontend/vite.config.ts` proxies to `127.0.0.1:8000` with `ws: true`. |
