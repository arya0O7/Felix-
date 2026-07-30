# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Hermes X is an institutional-grade AI trading operating system. Event-driven clean architecture monolith (Python/FastAPI backend + React/Vite frontend), designed for future microservice decomposition.

## Commands

### Backend (from `backend/`)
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

### Frontend (from `frontend/`)
```bash
npm run dev          # dev server (proxies /api to :8000)
npm run build        # production build
npm run lint         # ESLint
```

### Docker
```bash
docker compose up -d              # all services
docker compose up -d postgres redis  # just DB
```

### Pre-commit
```bash
pre-commit install                # one-time setup
pre-commit run --all-files        # run manually
```

## Architecture

**Clean architecture monolith** with strict layer isolation. Dependencies flow inward: API → Service → Repository → Database.

### Domain Modules

Each domain follows the same internal pattern: `engine.py` (detection logic) → `service.py` (orchestration) → `repository.py` (data access) → `events.py` (domain events).

| Module | Path | Purpose |
|--------|------|---------|
| **Market Data** | `app/market_data/` | Provider abstraction (MT5, Mock), candle ingestion, streaming, normalization |
| **Market Structure** | `app/market_structure/` | BOS/CHoCH detection, swing points, trend classification, confidence scoring |
| **Smart Money** | `app/smart_money/` | Order blocks, FVGs, liquidity pools, imbalances, premium/discount zones, breakers |
| **Market Context** | `app/market_context/` | Regime classification, volatility, session analysis, trend quality, participation |
| **Evidence** | `app/evidence/` | Evidence extraction, weighting, composite snapshots, registry of extractors |
| **Scenarios** | `app/scenarios/` | Scenario generation (breakout, reversal, pullback, etc.), ranking, conflict resolution |
| **Decision** | `app/decision/` | Decision pipeline, scoring, lifecycle management, policy engine, conflict resolution |
| **Risk Committee** | `app/risk/` | Multi-evaluator risk assessment (drawdown, volatility, correlation, portfolio, execution, liquidity, market, position) |
| **Replay** | `app/replay/` | Simulation controller, dataset management, snapshots, journaling |

### Cross-Cutting Concerns

- **Event Bus** (`app/events/bus.py`): In-process async pub/sub (asyncio queues). Each module's `events.py` defines domain-specific event publishers/handlers. Will migrate to Redis Streams for production scaling.
- **Shared Contracts** (`app/shared/contracts/`): Pydantic dataclasses shared between modules. Import from here, not from individual modules, when cross-module types are needed.
- **Core** (`app/core/`): Config (`HERMES_` env prefix via pydantic-settings), database (asyncpg/SQLAlchemy async), Redis, security, clock abstraction.
- **Middleware** (`app/middleware/`): Correlation ID, timing, exception handling — added in `main.py` (order matters: last added = first executed).
- **API Versioning**: URL-based `/api/v1/`. All routes registered in `app/api/v1/router.py`.

### Key Patterns

- **Async-first**: All I/O is async. `asyncio_mode = "auto"` in pytest config.
- **Facade pattern**: Each domain `Service` class is the single entry point for API endpoints. Endpoints call services, never individual components.
- **Dependency injection**: FastAPI DI system. Services are instantiated in `lifespan()` and passed to endpoints via setter functions (e.g., `set_market_data_service()`).
- **Provider abstraction**: Market data providers implement `BaseProvider` (`app/market_data/providers/base.py`). Register new providers in `main.py` lifespan.
- **Configuration**: All settings via `HERMES_`-prefixed env vars. `get_settings()` returns a cached singleton.

## Tech Stack

- **Python 3.12+**, FastAPI, SQLAlchemy 2.0 (async), asyncpg, Alembic
- **React 18**, TypeScript 5.5+, Vite 5
- **PostgreSQL 16**, Redis 7
- **Ruff** (lint) + **Black** (format) + **MyPy** (strict) for Python
- **ESLint** + **Prettier** for TypeScript
- **pytest** + pytest-asyncio + pytest-cov for testing

## Conventions

- Line length 88 (Black/Ruff).
- All functions and classes must have type hints.
- Pytest fixtures in `tests/conftest.py` are project-wide.
- Config env vars use `HERMES_` prefix (e.g., `HERMES_POSTGRES_HOST`).
- Domain event types defined in `app/shared/contracts/events.py`.
- Ruff selected rules: E, W, F, I, N, UP, B, A, C4, SIM, TCH, RUF.