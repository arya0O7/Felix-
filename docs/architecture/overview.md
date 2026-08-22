# Architecture Overview

## Two systems, one repository

This repository holds **two independent services** joined by a one-way HTTP bridge:

| System | Path | Port | Shape |
|--------|------|------|-------|
| **Hermes X** | `backend/` | 8000 | Clean-architecture monolith, async FastAPI, 30+ domain modules, 201 OpenAPI paths |
| **OmniTrader** | `omnitrader/` | 8100 | Multi-agent trading system, own FastAPI app, own event bus, APScheduler, MCP server |

Neither imports the other's Python package. Hermes X calls OmniTrader; OmniTrader never calls back. OmniTrader is an **optional peer** — if it is down, bridge routes return `503` and the rest of Hermes X is unaffected.

```
   :5173                                              :5174
┌──────────────────┐                          ┌──────────────────┐
│  Hermes X UI     │                          │  omnitrader-ui   │
│  React + Vite    │                          │  React + axios   │
└────────┬─────────┘                          └────────┬─────────┘
         │ /api/v1/*  (Bearer token,                   │ /api/*
         │  attached by src/lib/http.ts)               │
         ▼                                             │
┌───────────────────────────────────────────────┐      │
│           Hermes X — FastAPI  :8000           │      │
│                                               │      │
│  application/                                 │      │
│   ├── /api/v1/health/*   ← no token           │      │
│   ├── /api/v1/auth/token ← no token (403 in   │      │
│   │                         production)       │      │
│   ├── /api/v1/market/*   ← un-gated duplicate │      │
│   ├── /ws/market/{sym}   ← WebSocket          │      │
│   └── /api/v1/*  (api_v1_router)              │      │
│         Depends(get_current_principal)        │      │
│                     │                         │      │
│  ┌──────────────────▼──────────────────────┐  │      │
│  │  Endpoint layer — app/api/v1/endpoints/ │  │      │
│  │  31 modules, thin, no business logic    │  │      │
│  └──────────────────┬──────────────────────┘  │      │
│                     ▼                         │      │
│  ┌─────────────────────────────────────────┐  │      │
│  │  Service layer — <domain>/service.py    │  │      │
│  │  Facade. The only entry point a route   │  │      │
│  │  is allowed to touch.                   │  │      │
│  └──────┬──────────────┬──────────────┬────┘  │      │
│         ▼              ▼              ▼       │      │
│  ┌───────────┐  ┌────────────┐  ┌──────────┐  │      │
│  │ engine.py │  │ repository │  │ events.py│  │      │
│  │ detection │  │ data access│  │  publish │  │      │
│  └───────────┘  └─────┬──────┘  └────┬─────┘  │      │
│                       │              │        │      │
│  ┌────────────────────┼──────────────▼─────┐  │      │
│  │  Async event bus — app/events/bus.py    │  │      │
│  │  asyncio queues, frozen `Event`         │  │      │
│  └─────────────────────────────────────────┘  │      │
│                       │                       │      │
│  ┌────────────────────▼────────────────────┐  │      │
│  │  app/omnitrader/client.py  (httpx)      │  │      │
│  └────────────────────┬────────────────────┘  │      │
└───────────┬───────────┼───────────────────────┘      │
            │           │ HTTP bridge                  │
            ▼           │ 503 if peer down             │
┌────────────────────┐  │                              │
│    PostgreSQL      │  │                              ▼
│   (asyncpg) :5432  │  │        ┌──────────────────────────────┐
│   optional in dev  │  │        │   OmniTrader — FastAPI :8100 │
└────────────────────┘  └───────▶│                              │
┌────────────────────┐           │  core/orchestrator.py        │
│      Redis         │           │   ├── 11 agents (debate)     │
│  (cache/pubsub)    │           │   ├── decision/engine.py     │
│     :6379          │           │   ├── policy/engine.py       │
│  optional in dev   │           │   └── execution/paper_trader │
└────────────────────┘           │                              │
                                 │  Sync/threaded event bus     │
                                 │  memory/, data/, scheduler/  │
                                 └──────────────┬───────────────┘
                                                │ stdio
                                        ┌───────▼────────┐
                                        │   MCP server   │
                                        │ api/mcp.py     │
                                        └────────────────┘
```

## Hermes X layer responsibilities

Dependencies flow **inward only**: API → Service → Repository → Database. A layer never reaches past its neighbour.

### API layer (`app/api/v1/`)

- HTTP request/response handling, 31 endpoint modules
- Input validation via Pydantic schemas
- URL-based versioning (`/api/v1/`); all routes registered in `router.py`
- Router-level authentication via `Depends(get_current_principal)` on `api_v1_router`
- Endpoints are **thin** — they call a domain service and return. No business logic.

Three routers bypass `api_v1_router` and are mounted directly on `application`, so they need no token: `health`, `auth`, and `market_ws`. The `market_realtime` router is mounted twice — once gated, once not.

### Service layer (`app/<domain>/service.py`)

Each domain exposes exactly one `Service` class, and that class is the **only** thing an endpoint may touch. Services own transaction orchestration and event publishing. This is what keeps the module boundary real: to swap a domain's internals you only have to preserve its service signature.

Services are instantiated in `lifespan()` in `main.py` and injected into endpoint modules through setter functions (`set_market_data_service()`, `set_omnitrader_client()`, …).

### Domain internals

Most domains repeat the same four-file shape:

| File | Role |
|------|------|
| `engine.py` | Pure detection / analysis logic. No I/O, no DB. The part that's unit-testable in isolation. |
| `service.py` | Orchestration facade. Coordinates engine + repository + events. |
| `repository.py` | Data access. Falls back to in-memory state when Postgres is absent. |
| `events.py` | Domain event publishers and handlers. |

### Repository layer

Data access abstraction, query building, session management. `get_db` (`app/core/database.py`) catches connection failure and yields `None`, and repositories degrade to in-memory state — which is why the backend runs without Postgres in development.

### Event layer (`app/events/`)

In-process **async** pub/sub over asyncio queues, with a frozen `Event` dataclass. Domain event types live in `app/shared/contracts/events.py`. Enables loose coupling between modules and is used in anger — not scaffolding.

OmniTrader has its **own, incompatible** bus (`omnitrader/events/bus.py`): synchronous and thread-based, `EventEnvelope` pydantic model, `threading.Lock`, a 1000-event history ring, wildcard handlers, and an outbox. The two buses are **not connected** — see *Known gaps*.

### Shared contracts (`app/shared/contracts/`)

Pydantic dataclasses shared between modules. Cross-module types are imported from here, never from a sibling domain — that rule is what stops the modules from fusing into a ball of mud.

### Core (`app/core/`)

Configuration (`HERMES_` prefix via pydantic-settings), database and Redis connection factories, security utilities, clock abstraction, shared dependencies.

### Middleware (`app/middleware/`)

Correlation ID, request timing, exception handling. Added in `main.py`, where **order matters**: the last middleware added is the first executed.

### Bridge (`app/omnitrader/`)

`OmniTraderClient` wraps a single `httpx.AsyncClient`, created in `lifespan()` and closed on shutdown. Error translation is the point of the module:

| Failure | Raised | Surfaced as |
|---------|--------|-------------|
| Connection refused / DNS / timeout | `OmniTraderUnavailableError` | `503` with `service_url`, `reason`, `hint` |
| Upstream 4xx | `OmniTraderUpstreamError` | that same 4xx |
| Upstream 5xx or unexpected | `OmniTraderUpstreamError` | `502` |

Never a bare `500`. `GET /api/v1/omnitrader/health` is deliberately exempt: it always returns `200` with a `connected` boolean, so a dashboard can poll it without treating peer-down as an error.

## OmniTrader flow

A single ticker analysis walks the whole system:

```
POST /api/analyze/{ticker}
  → data/market_data.py         fetch candles (provider fallback chain)
  → indicators/technical.py     compute indicators
  → core/orchestrator.py        dispatch to agents in parallel
        technical, fundamental, sentiment, risk,
        bull, bear, macro, hermes, options, crypto, volatility
  → agents debate               bull/bear adversarial pass
  → decision/engine.py          resolve to BUY / SELL / HOLD + confidence
  → policy/engine.py            validate against active policy rules
  → execution/paper_trader.py   place the paper order if approved
  → memory/trade_memory.py      persist outcome + Hermes-style lesson
  → events/bus.py               publish, fan out to delivery/channels.py
```

`GET /api/analyze/{ticker}/preview` and `GET /api/preview/{ticker}` run the same pipeline up to the decision and stop short of execution.

## Key design decisions

1. **Async-first.** All I/O is async to handle concurrency from real-time market data streams. `asyncio_mode = "auto"` in pytest.
2. **Dependency injection.** FastAPI's DI keeps components loosely coupled and testable; services are constructed once in `lifespan`.
3. **Layer isolation.** Each layer communicates only through its public interface. Cross-module types come from `shared/contracts/`.
4. **Facade per domain.** One `Service` class per module is the single entry point — the seam along which the monolith can later be cut into services.
5. **Event-driven.** The bus decouples modules that would otherwise call each other directly.
6. **API versioning.** URL-based, allowing simultaneous multi-version support.
7. **HTTP-only coupling between the two systems.** No shared imports, no shared process, no shared database. The bridge can be pointed at a remote OmniTrader by changing one env var.
8. **Graceful degradation.** Missing Postgres, missing Redis, missing MT5 terminal, and missing OmniTrader are all survivable — the app starts and reports what's unavailable rather than refusing to boot.

## Known gaps

- **No shared event bus.** Only request/response crosses the bridge. Hermes X's async bus and OmniTrader's threaded bus stay separate in-process buses; both carry TODOs about migrating to Redis Streams. Cross-system *events* do not flow.
- **No real authentication.** `POST /api/v1/auth/token` is a development affordance with a production guard, not a user/session system.
- **Migrations lag the models.** Only `alembic/versions/001_initial_schema.py` exists for 20 model files.
- **`app/repositories/`, `app/services/`, `app/schemas/`** are near-empty scaffolding from the original layout. Real repositories and services live inside each domain module.
