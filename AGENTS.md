# AGENTS.md

This file provides guidance to Codex (Codex.ai/code) when working with code in this repository.

## Project Overview

This repository contains **two independent trading systems** that run as separate processes and are joined by a one-way HTTP bridge:

| System | Path | Port | What it is |
|--------|------|------|------------|
| **Hermes X** | `backend/` | 8000 | Institutional-grade AI trading OS. Event-driven clean-architecture monolith (Python/FastAPI), 30+ domain modules, 201 OpenAPI paths. Designed for future microservice decomposition. |
| **OmniTrader** | `omnitrader/` | 8100 | Multi-agent trading system. Own FastAPI app, own event bus, APScheduler, paper trader, and an MCP server. 36 OpenAPI paths. |

Hermes X calls OmniTrader over HTTP via `backend/app/omnitrader/`. **OmniTrader never imports Hermes X and Hermes X never imports the `omnitrader` package** — the coupling is HTTP-only, and OmniTrader is an optional peer (Hermes X stays up without it, returning `503` from bridge routes).

There are two frontends: `frontend/` (Hermes X, port 5173) and `omnitrader-ui/` (OmniTrader, port 5174).

### Port map

| Service | Port | Notes |
|---------|------|-------|
| Hermes X API | 8000 | `/docs` for Swagger |
| OmniTrader API | 8100 | |
| Hermes X frontend | 5173 | Vite proxies `/api` → `127.0.0.1:8000` (`ws: true` for the market WebSocket) |
| omnitrader-ui | 5174 | axios `baseURL` → `http://localhost:8100`, override with `VITE_OMNITRADER_URL` |
| PostgreSQL | 5432 | optional in dev — see below |
| Redis | 6379 | optional in dev |

### Dependency sets

`requirements.txt` at the repo root is **OmniTrader's**. Hermes X uses `backend/requirements.txt` and `backend/requirements-dev.txt`. Do not conflate them.

## Commands

### Hermes X backend (from `backend/`)
```bash
# Dev server
uvicorn app.main:app --reload --port 8000

# Tests
pytest -v                                        # all tests
pytest -v --cov=app                             # with coverage
pytest tests/smart_money/test_fvg.py            # single file
pytest -k "test_detect"                         # by name

# Lint & format
ruff check .                                     # lint
ruff check . --fix                              # auto-fix
ruff format .                                   # format
black .                                         # format (alt)
black --check .                                 # check only
mypy app/ --ignore-missing-imports              # type check

# Database migrations (from backend/)
alembic upgrade head
alembic revision --autogenerate -m "description"
```

### OmniTrader backend (from repo root)
```bash
uvicorn omnitrader.api.server:app --reload --port 8100
pytest omnitrader/tests -v
```

Note: OmniTrader's package root is the repo root, so it must be launched from there, not from `omnitrader/`.

### Frontends
```bash
cd frontend && npm run dev          # Hermes X on :5173, proxies /api to :8000
cd omnitrader-ui && npm run dev     # OmniTrader UI on :5174
npm run build                       # production build
npm run lint                        # ESLint
```

### Docker
```bash
docker compose up -d                    # postgres, redis, backend, omnitrader, frontend
docker compose up -d postgres redis     # just the datastores
```

### Pre-commit
```bash
pre-commit install                # one-time setup
pre-commit run --all-files        # run manually
```

## Configuration and startup requirements

`Settings` (`backend/app/core/config.py`) declares `jwt_secret`, `postgres_user`, `postgres_password`, `postgres_db` with **no defaults**, and `validate_security()` rejects a `jwt_secret` shorter than 32 chars or any password in `{hermes-development-secret-change-me, hermes_secret, change_me_in_production}`. Without those four vars the app raises `ValidationError` at import — `database.py` calls `get_settings()` at module scope, so this fires before anything else.

`.env` is resolved **relative to the current working directory**. uvicorn runs from `backend/`, so the vars must be in `backend/.env`, not the repo root. See `.env.example` for the full required set.

Caveat: pydantic-settings loads `.env` into `Settings`, **not** into `os.environ`. Code that reads `os.environ` directly (e.g. the MT5 broker config) does not see `.env` values. The broker degrades gracefully — `MetaTrader5` is a Windows-only package, so on macOS/Linux broker init logs a warning and the app continues.

Postgres and Redis are optional in dev: `get_db` (`backend/app/core/database.py`) catches connection failure and yields `None`, and repositories fall back to in-memory state.

## Authentication

`api_v1_router` carries a router-level `dependencies=[Depends(get_current_principal)]`, and `get_current_principal` (`backend/app/core/security.py`) raises `RuntimeError("Authentication cannot be disabled")` if you try to turn auth off. **Every `/api/v1/*` request needs a bearer token.** Individual routes additionally gate on `require_permissions(...)`.

For development, `POST /api/v1/auth/token` (`backend/app/api/v1/endpoints/auth.py`) mints a JWT via `create_access_token()` with all permissions by default. It returns **403 when `HERMES_ENVIRONMENT` is `production` or `prod`** — `docker-compose.prod.yml` sets that, which is what disables the endpoint in production.

That router is registered **directly on `application`**, next to `health_router` — not on `api_v1_router`, which would require a token to get a token:

```python
application.include_router(auth_router, prefix=f"{settings.api_v1_prefix}/auth")
```

The frontend never calls `fetch` directly for `/api/v1/*`. Everything goes through `frontend/src/lib/http.ts`, which resolves a bearer token in this order: cached access token → stored real session (rotates the refresh token via `/auth/refresh`) → dev token mint (`/auth/token`, refused in production). It attaches `Authorization: Bearer`, and retries once on 401 with a fresh token. `login()` / `logout()` / `getCurrentUser()` manage real sessions; use `fetchJson<T>()` for JSON, `authFetch()` when you need the raw `Response`.

Exception: `/api/v1/market/ws/*` is registered on `application` outside `api_v1_router` and is not auth-gated, so `realtime.ts` builds its raw WebSocket URL without a token.

## Architecture

**Clean architecture monolith** with strict layer isolation. Dependencies flow inward: API → Service → Repository → Database.

Most domains follow the same internal pattern: `engine.py` (detection/analysis logic) → `service.py` (orchestration facade) → `repository.py` (data access) → `events.py` (domain events).

### Hermes X domain modules

**Market & data**

| Module | Purpose |
|--------|---------|
| `app/market_data/` | Provider abstraction (MT5, Mock, realtime), candle ingestion, streaming, normalization |
| `app/market_intelligence/` | External connectors (news, economic data), normalizer, validation |
| `app/ml/kronos/` | Kronos foundation-model price forecasting (PyTorch weights fetched on demand) |

**Analysis**

| Module | Purpose |
|--------|---------|
| `app/market_structure/` | BOS/CHoCH detection, swing points, trend classification, confidence scoring |
| `app/smart_money/` | Order blocks, FVGs, liquidity pools, imbalances, premium/discount zones, breakers |
| `app/market_context/` | Regime classification, volatility, session analysis, trend quality, participation |
| `app/evidence/` | Evidence extraction, weighting, composite snapshots, registry of extractors |
| `app/scenarios/` | Scenario generation (breakout, reversal, pullback, …), ranking, conflict resolution |
| `app/strategy/` | Strategy definition, evaluator, lifecycle, planners |

**Decision & risk**

| Module | Purpose |
|--------|---------|
| `app/decision/` | Decision pipeline, scoring, lifecycle, policy engine, conflict resolution, timeline |
| `app/risk/` | Multi-evaluator risk committee (drawdown, volatility, correlation, portfolio, execution, liquidity, market, position) |
| `app/digital_twin/` | Shadow execution modes, failure analyzer, latency/fill metrics |

**Execution**

| Module | Purpose |
|--------|---------|
| `app/broker/` | XM MetaTrader 5 adapters, connection manager, broker contracts |
| `app/execution/` | Order manager, position reconciler, execution safety, metrics |
| `app/paper/` | Virtual account, fill simulator, journal, performance, feature flags |
| `app/replay/` | Simulation controller, dataset management, snapshots, journaling |

**Research & backtesting**

| Module | Purpose |
|--------|---------|
| `app/backtest/` | Pine Script parser + execution engine |
| `app/backtest_engine/` | Event-driven backtester: clock, data, execution, metrics, portfolio, strategy, validation |
| `app/research/` | Experiment manager, parameter lab, benchmarks, promotion workflow, knowledge base, AI assistant |
| `app/research_lab/` | Quant research lab engine and models |

**AI**

| Module | Purpose |
|--------|---------|
| `app/ai/` | Multi-provider LLM gateway, prompts, memory, conversations, planner, permissions, cache, observability |
| `app/agents/` | Nine analyst agents (market, risk, portfolio, execution, audit, research, knowledge, operations) + orchestrator + registry |
| `app/copilot/` | Copilot chat engine, contracts, tool implementations |
| `app/knowledge_graph/` | Graph engine, query engine, semantic search, causal analysis, analytics |

**Operations**

| Module | Purpose |
|--------|---------|
| `app/audit/` | Diff engine, story generator, timeline manager, trace generator, version tracker |
| `app/mission_control/` | Dashboard, alerts, health, config manager, reporting, users |
| `app/workflows/` | Automation workflow engine, models, templates |

**Bridge**

| Module | Purpose |
|--------|---------|
| `app/omnitrader/` | `OmniTraderClient` — httpx wrapper around the OmniTrader REST API. Imports nothing from the `omnitrader` package. |

Note: `app/repositories/`, `app/services/` and `app/schemas/` are scaffolding from the original layout and are nearly empty — real repositories and services live inside each domain module.

### OmniTrader modules

| Module | Purpose |
|--------|---------|
| `omnitrader/core/` | Orchestrator (`_AGENT_MAP` registers all 11 agents), config, types, logging, exceptions |
| `omnitrader/agents/` | Technical, fundamental, sentiment, risk, bull, bear, macro, hermes + `plugins/` (options, crypto, volatility) |
| `omnitrader/api/` | `server.py` (FastAPI app), `routes/`, `mcp.py` (MCP server) |
| `omnitrader/decision/` | Decision engine — resolves the agent debate into BUY/SELL/HOLD |
| `omnitrader/policy/` | Policy engine + policy definitions that validate a decision before execution |
| `omnitrader/execution/` | `paper_trader.py` — paper order fills |
| `omnitrader/memory/` | Trade, execution, failure, regime, conversation memory + vector store |
| `omnitrader/events/` | Sync/threaded event bus, handlers, outbox, schemas |
| `omnitrader/data/` | Market data hub, providers, fallback chains, cache, quality checks, OpenBB adapter |
| `omnitrader/scheduler/` | APScheduler wiring, job store, jobs |
| `omnitrader/risk/` | Position sizing optimizer, Monte Carlo simulator |
| `omnitrader/signals/`, `strategies/`, `indicators/`, `regime/`, `calendar/`, `delivery/`, `tracing/`, `validation/`, `registry/`, `ui/` | Signal generation, breakout/momentum strategies, technical indicators, regime controller, market calendar, notification channels, OpenTelemetry, market checks, agent registry, Rich terminal dashboard |

### Cross-cutting concerns

- **Event Bus** (`app/events/bus.py`): in-process **async** pub/sub (asyncio queues), `Event` frozen dataclass. Each module's `events.py` defines domain publishers/handlers. Will migrate to Redis Streams for production scaling.
- **OmniTrader's bus** (`omnitrader/events/bus.py`) is a **separate, incompatible** sync/threaded bus (`EventEnvelope` pydantic model, `threading.Lock`, 1000-event history ring, wildcard handlers). The two buses are not connected — see *Known gaps*.
- **Shared Contracts** (`app/shared/contracts/`): Pydantic dataclasses shared between modules. Import cross-module types from here, not from individual modules.
- **Core** (`app/core/`): config (`HERMES_` env prefix via pydantic-settings), database (asyncpg/SQLAlchemy async), Redis, security, clock abstraction.
- **Middleware** (`app/middleware/`): correlation ID, timing, exception handling — added in `main.py` (order matters: last added = first executed).
- **API versioning**: URL-based `/api/v1/`. All routes registered in `app/api/v1/router.py`, except `health`, `auth` and `market_ws` which are mounted directly on `application`.

### Key patterns

- **Async-first**: all I/O is async. `asyncio_mode = "auto"` in pytest config.
- **Facade pattern**: each domain `Service` class is the single entry point for API endpoints. Endpoints call services, never individual components.
- **Dependency injection**: FastAPI DI. Services are instantiated in `lifespan()` and handed to endpoint modules via setter functions (`set_market_data_service()`, `set_omnitrader_client()`, …).
- **Provider abstraction**: market data providers implement `BaseProvider` (`app/market_data/providers/base.py`). Register new providers in `main.py` lifespan.
- **Configuration**: all settings via `HERMES_`-prefixed env vars. `get_settings()` returns a cached singleton.
- **Bridge error translation**: `OmniTraderUnavailableError` → `503`, `OmniTraderUpstreamError` → the upstream 4xx or `502`. Never a bare `500`. `GET /api/v1/omnitrader/health` always returns `200` with a `connected` boolean so dashboards can poll it.

## Tech Stack

- **Python 3.12+** (`backend/pyproject.toml`: `requires-python = ">=3.12"`; the checked-in `backend/.venv` is 3.14). 3.10 does **not** work — `app/` uses `datetime.UTC`, added in 3.11. FastAPI, SQLAlchemy 2.0 (async), asyncpg, Alembic
- **React 18**, TypeScript 5.5+, Vite 5
- **PostgreSQL 16**, Redis 7
- **Ruff** (lint) + **Black** (format) + **MyPy** (strict) for Python
- **ESLint** + **Prettier** for TypeScript
- **pytest** + pytest-asyncio + pytest-cov for testing
- **MCP**: `.mcp.json` registers the `omnitrader` server, which shells out to `omnitrader/api/mcp.py` and talks to `OMNITRADER_API_URL`

## Conventions

- Line length 88 (Black/Ruff).
- All functions and classes must have type hints.
- Pytest fixtures in `tests/conftest.py` are project-wide.
- Config env vars use `HERMES_` prefix (e.g. `HERMES_POSTGRES_HOST`).
- Domain event types defined in `app/shared/contracts/events.py`.
- Ruff selected rules: E, W, F, I, N, UP, B, A, C4, SIM, TCH, RUF.
- New frontend API calls go through `frontend/src/lib/http.ts`; don't add another private `fetchJson`.

## Known gaps

- **Shared event bus (opt-in).** Hermes X's async bus and OmniTrader's threaded bus remain separate in-process buses, but they can now mirror events to each other over Redis Streams: `app/events/bridge.py` + `omnitrader/events/redis_bridge.py` implement the same wire contract (`hermesx:events` / `omnitrader:events`, source-tagged with a loop guard). Enable with `HERMES_EVENTS_BRIDGE_ENABLED=true`; OmniTrader's side activates when its `redis_url` is set. Disabled by default — without Redis everything stays in-process.
- **Authentication.** Real user accounts now exist: `POST /api/v1/auth/register|login|refresh|logout` and `GET /api/v1/auth/me` (`app/auth/service.py`, bcrypt passwords, SHA-256-hashed rotating refresh sessions, role→permission RBAC in `app/core/security.py`). The first registered user bootstraps as admin; afterwards registration requires `manage:users`. `POST /api/v1/auth/token` remains a dev affordance with a production guard. Note: auth needs a reachable DB or it falls back to in-memory state (dev only).
- **Migrations**: `001_initial_schema` (hand-written), `002_align_models` (creates the 25 model tables 001 missed), `003_auth_users` (credentials + refresh sessions), `004_drop_legacy_tables` (drops the 12 legacy tables from 001 that no model maps to; downgrade recreates them verbatim).
- **CI**: `.github/workflows/ci.yml` runs backend lint + tests (with Postgres/Redis services), OmniTrader tests, and frontend lint + build on every push/PR. MyPy is configured but not yet green enough to gate CI.
- **`graphify-out/`** is a generated Obsidian vault. Regenerate it with `/graphify`; don't hand-edit.
- The git remote is still `arya0O7/Felix-.git` even though the project was renamed to Hermes X.
