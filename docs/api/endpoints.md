# API Documentation

Generated from the live OpenAPI schema. Regenerate after adding routes:

```bash
cd backend && python -c "import json, app.main as m; print(json.dumps(m.create_app().openapi()))" > openapi.json
```

## Base URL

| Environment | URL |
|-------------|-----|
| Development | `http://localhost:8000/api/v1` |
| Production | configured via `HERMES_*` environment variables |

OmniTrader has its own API on `http://localhost:8100` — see [OmniTrader API](#omnitrader-api) below. Hermes X reaches it through the bridge routes rather than the browser calling it directly.

## Authentication

**Every `/api/v1/*` route requires a bearer token**, except `/api/v1/health/*`, `/api/v1/auth/*` and the WebSocket routes. `api_v1_router` carries a router-level `Depends(get_current_principal)`, and auth cannot be disabled — `get_current_principal` raises `RuntimeError` if you try.

Mint a development token:

```bash
curl -s -X POST localhost:8000/api/v1/auth/token \
  -H 'content-type: application/json' \
  -d '{"subject":"dev","role":"admin"}'
```

```json
{
  "access_token": "eyJhbGciOi…",
  "token_type": "bearer",
  "expires_in_minutes": 30,
  "subject": "dev",
  "role": "admin",
  "permissions": ["cancel:orders", "execute:orders", "…"]
}
```

Then send `Authorization: Bearer <access_token>`. Requests without a token get **401**; a token missing a route's `require_permissions(...)` scope gets **403**.

## Endpoint index (201 paths, 208 operations)

| Group | Prefix | Operations |
|-------|--------|-----------|
| [health](#health) | `/api/v1/health` | 8 |
| [auth](#auth) | `/api/v1/auth/token` | 1 |
| [OmniTrader Bridge](#omnitrader-bridge) | `/api/v1/omnitrader` | 7 |
| [Market Data](#market-data) | `/api/v1/market-data` | 13 |
| [Market Realtime Data](#market-realtime-data) | `/api/v1/market-realtime` | 3 |
| [Uncategorised](#uncategorised) | `/api/v1/market` | 3 |
| [Market Intelligence](#market-intelligence) | `/api/v1/intelligence` | 10 |
| [Market Structure](#market-structure) | `/api/v1/market-structure` | 4 |
| [Smart Money](#smart-money) | `/api/v1/smart-money` | 7 |
| [Market Context](#market-context) | `/api/v1/market-context` | 5 |
| [Evidence](#evidence) | `/api/v1/evidence` | 6 |
| [Scenarios](#scenarios) | `/api/v1/scenarios` | 6 |
| [Strategy Engine](#strategy-engine) | `/api/v1/strategies` | 5 |
| [Decisions](#decisions) | `/api/v1/decisions` | 6 |
| [Risk Committee](#risk-committee) | `/api/v1/risk` | 3 |
| [Digital Twin Engine](#digital-twin-engine) | `/api/v1/digital-twin` | 4 |
| [XM MT5 Broker](#xm-mt5-broker) | `/api/v1/broker` | 12 |
| [MT5 Execution Engine](#mt5-execution-engine) | `/api/v1/execution` | 6 |
| [Paper Trading Engine & Feature Flags](#paper-trading-engine-feature-flags) | `/api/v1/paper` | 8 |
| [Simulation & Replay](#simulation-replay) | `/api/v1/replay` | 14 |
| [Pine Script Backtesting Engine](#pine-script-backtesting-engine) | `/api/v1/backtest` | 2 |
| [Quant Research Laboratory](#quant-research-laboratory) | `/api/v1/research-lab` | 8 |
| [AI Research & Continuous Improvement Platform](#ai-research-continuous-improvement-platform) | `/api/v1/research` | 6 |
| [AI Platform](#ai-platform) | `/api/v1/ai` | 10 |
| [Multi-Agent Intelligence](#multi-agent-intelligence) | `/api/v1/agents` | 3 |
| [Hermes AI Copilot](#hermes-ai-copilot) | `/api/v1/copilot` | 4 |
| [Knowledge Graph](#knowledge-graph) | `/api/v1/graph` | 23 |
| [Explainability & Audit Engine](#explainability-audit-engine) | `/api/v1/audit` | 5 |
| [Mission Control & Operations Platform](#mission-control-operations-platform) | `/api/v1/system` | 10 |
| [Automation & Workflow Engine](#automation-workflow-engine) | `/api/v1/workflows` | 6 |

---

## health

Mounted directly on `application`, **outside** `api_v1_router` — no bearer token required. The duplicate paths come from the router being registered with both a prefix and its own internal paths.

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/health` | Health Check |
| `GET` | `/api/v1/health/` | Health Check |
| `GET` | `/api/v1/health/health` | Health Check |
| `GET` | `/api/v1/health/health/liveness` | Kubernetes Liveness |
| `GET` | `/api/v1/health/health/metrics` | Metrics Endpoint |
| `GET` | `/api/v1/health/health/readiness` | Kubernetes Readiness |
| `GET` | `/api/v1/health/ready` | Readiness Check |
| `GET` | `/api/v1/health/version` | Version Info |

## auth

Mounted directly on `application` so it is reachable without a token. Returns **403** when `HERMES_ENVIRONMENT` is `production` or `prod`.

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/auth/token` | Issue Development Token |

## OmniTrader Bridge

Proxies to the OmniTrader service at `HERMES_OMNITRADER_URL` (default `http://localhost:8100`). Returns **503** when OmniTrader is unreachable and **502** on an unexpected upstream failure — never a bare 500. `GET /health` is the exception: it always returns **200** with a `connected` boolean so dashboards can poll it safely.

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/omnitrader/analyze/{ticker}` | Omnitrader Analyze |
| `GET` | `/api/v1/omnitrader/dashboard` | Omnitrader Dashboard |
| `GET` | `/api/v1/omnitrader/health` | Omnitrader Health |
| `GET` | `/api/v1/omnitrader/journal` | Omnitrader Journal |
| `GET` | `/api/v1/omnitrader/policies` | Omnitrader Policies |
| `GET` | `/api/v1/omnitrader/portfolio` | Omnitrader Portfolio |
| `GET` | `/api/v1/omnitrader/preview/{ticker}` | Omnitrader Preview |

## Market Data

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/market-data/candles` | List Candles |
| `GET` | `/api/v1/market-data/candles/count` | Get Candle Count |
| `GET` | `/api/v1/market-data/candles/latest` | Get Latest Candle |
| `POST` | `/api/v1/market-data/download` | Download Candles |
| `GET` | `/api/v1/market-data/providers` | List Providers |
| `GET` | `/api/v1/market-data/providers/{provider_name}` | Get Provider Status |
| `POST` | `/api/v1/market-data/stream/start` | Start Stream |
| `POST` | `/api/v1/market-data/stream/stop` | Stop Stream |
| `POST` | `/api/v1/market-data/stream/subscribe` | Subscribe Stream |
| `POST` | `/api/v1/market-data/stream/unsubscribe` | Unsubscribe Stream |
| `GET` | `/api/v1/market-data/symbols` | List Symbols |
| `GET` | `/api/v1/market-data/symbols/search` | Search Symbols |
| `GET` | `/api/v1/market-data/symbols/{symbol_name}` | Get Symbol |

## Market Realtime Data

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/market-realtime/history/{symbol}` | Get History |
| `GET` | `/api/v1/market-realtime/quote/{symbol}` | Get Quote |
| `GET` | `/api/v1/market-realtime/symbols` | List Symbols |

## Uncategorised

The `market_realtime` router mounted a second time, directly on `application` at `/api/v1/market` — so these three are **not** auth-gated and carry no tag. They duplicate the `/api/v1/market-realtime/*` routes above. The un-gated mount exists because browser WebSockets can't send an `Authorization` header.

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/market/history/{symbol}` | Get History |
| `GET` | `/api/v1/market/quote/{symbol}` | Get Quote |
| `GET` | `/api/v1/market/symbols` | List Symbols |

## Market Intelligence

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/intelligence/calendar` | Get Calendar |
| `GET` | `/api/v1/intelligence/events` | List Events |
| `POST` | `/api/v1/intelligence/fetch-all` | Fetch All |
| `POST` | `/api/v1/intelligence/fetch/{source_id}` | Fetch Source |
| `GET` | `/api/v1/intelligence/health` | Get Health |
| `GET` | `/api/v1/intelligence/market-status` | Get Market Status |
| `GET` | `/api/v1/intelligence/sources` | List Sources |
| `POST` | `/api/v1/intelligence/sources/register` | Register Source |
| `GET` | `/api/v1/intelligence/stats` | Get Stats |
| `GET` | `/api/v1/intelligence/volatility` | Get Volatility |

## Market Structure

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/market-structure/history` | Get Structure History |
| `GET` | `/api/v1/market-structure/latest` | Get Latest Structure |
| `GET` | `/api/v1/market-structure/trend/{symbol}` | Get Symbol Trend |
| `GET` | `/api/v1/market-structure/{symbol}` | Get Symbol Structure |

## Smart Money

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/smart-money/fvg` | Get Fvgs |
| `GET` | `/api/v1/smart-money/latest` | Get Latest Smart Money |
| `GET` | `/api/v1/smart-money/liquidity` | Get Liquidity |
| `GET` | `/api/v1/smart-money/order-blocks` | Get Order Blocks |
| `GET` | `/api/v1/smart-money/premium-discount` | Get Premium Discount |
| `GET` | `/api/v1/smart-money/supply-demand` | Get Supply Demand |
| `GET` | `/api/v1/smart-money/{symbol}` | Get Latest Smart Money |

## Market Context

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/market-context/history` | Get Market Context History |
| `GET` | `/api/v1/market-context/latest` | Get Latest Market Context |
| `GET` | `/api/v1/market-context/regime` | Get Market Regime |
| `GET` | `/api/v1/market-context/session` | Get Market Session |
| `GET` | `/api/v1/market-context/volatility` | Get Market Volatility |

## Evidence

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/evidence/active` | Get Active Evidence |
| `GET` | `/api/v1/evidence/composite` | Get Composite Evidence |
| `GET` | `/api/v1/evidence/history` | Get Evidence History |
| `GET` | `/api/v1/evidence/latest` | Get Latest Evidence |
| `GET` | `/api/v1/evidence/snapshot/{symbol}` | Get Latest Evidence |
| `GET` | `/api/v1/evidence/{symbol}` | Get Latest Evidence |

## Scenarios

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/scenarios` | Get All Scenarios |
| `GET` | `/api/v1/scenarios/active` | Get Active Scenarios |
| `GET` | `/api/v1/scenarios/history` | Get Scenarios History |
| `GET` | `/api/v1/scenarios/kronos/forecast/{symbol}` | Get Kronos Forecast |
| `GET` | `/api/v1/scenarios/top` | Get Top Scenario |
| `GET` | `/api/v1/scenarios/{scenario_id}` | Get Scenario By Id |

## Strategy Engine

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/strategies` | List Strategies |
| `GET` | `/api/v1/strategies/active` | Get Active Strategies |
| `GET` | `/api/v1/strategies/history` | Get Strategy History |
| `GET` | `/api/v1/strategies/{strategy_id}` | Get Strategy By Id |
| `POST` | `/api/v1/strategies/{strategy_id}/cancel` | Cancel Strategy |

## Decisions

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/decisions/active` | Get Active Decisions |
| `GET` | `/api/v1/decisions/history` | Get Decisions History |
| `GET` | `/api/v1/decisions/latest` | Get Latest Decision |
| `GET` | `/api/v1/decisions/latest/{symbol}` | Get Latest Decision |
| `GET` | `/api/v1/decisions/trade-candidates` | Get Trade Candidates |
| `GET` | `/api/v1/decisions/{symbol}` | Get Latest Decision |

## Risk Committee

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/risk/latest` | Get Latest Approval |
| `GET` | `/api/v1/risk/policies` | Get Active Policies |
| `POST` | `/api/v1/risk/policies` | Update Active Policies |

## Digital Twin Engine

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/digital-twin/history` | List Twin Reports History |
| `GET` | `/api/v1/digital-twin/latest` | Get Latest Twin Report |
| `GET` | `/api/v1/digital-twin/report/{report_id}` | Get Twin Report By Id |
| `POST` | `/api/v1/digital-twin/run` | Run Twin Simulation |

## XM MT5 Broker

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/broker/account` | Broker Account |
| `GET` | `/api/v1/broker/candles/{symbol}` | Get Candles |
| `GET` | `/api/v1/broker/health` | Broker Health |
| `GET` | `/api/v1/broker/metrics` | Broker Metrics |
| `POST` | `/api/v1/broker/orders` | Place Order |
| `DELETE` | `/api/v1/broker/orders/{ticket}` | Cancel Order |
| `GET` | `/api/v1/broker/positions` | Broker Positions |
| `POST` | `/api/v1/broker/reconnect` | Broker Reconnect |
| `POST` | `/api/v1/broker/resync` | Broker Resync |
| `GET` | `/api/v1/broker/status` | Broker Status |
| `GET` | `/api/v1/broker/symbols` | Broker Symbols |
| `GET` | `/api/v1/broker/tick/{symbol}` | Get Tick |

## MT5 Execution Engine

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/execution/cancel/{order_id}` | Cancel Execution Order |
| `GET` | `/api/v1/execution/metrics` | Get Execution Metrics |
| `GET` | `/api/v1/execution/orders` | List Execution Orders |
| `GET` | `/api/v1/execution/positions` | List Execution Positions |
| `POST` | `/api/v1/execution/resync` | Resync Execution Positions |
| `GET` | `/api/v1/execution/status` | Get Execution Status |

## Paper Trading Engine & Feature Flags

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/paper/account` | Get Virtual Account State |
| `GET` | `/api/v1/paper/flags` | List Feature Flags |
| `POST` | `/api/v1/paper/flags/{flag_name}/toggle` | Toggle Feature Flag |
| `GET` | `/api/v1/paper/journal` | List Trade Journal |
| `GET` | `/api/v1/paper/orders` | List Paper Orders |
| `GET` | `/api/v1/paper/performance` | Get Paper Performance |
| `GET` | `/api/v1/paper/positions` | List Paper Positions |
| `POST` | `/api/v1/paper/reset` | Reset Paper Trading |

## Simulation & Replay

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/replay/datasets` | List Datasets |
| `POST` | `/api/v1/replay/datasets/import` | Import Dataset |
| `GET` | `/api/v1/replay/journal` | Get Replay Journal |
| `GET` | `/api/v1/replay/metrics` | Get Replay Metrics |
| `POST` | `/api/v1/replay/pause` | Pause Replay |
| `POST` | `/api/v1/replay/resume` | Resume Replay |
| `POST` | `/api/v1/replay/seek` | Seek Replay |
| `GET` | `/api/v1/replay/snapshots` | List Replay Snapshots |
| `POST` | `/api/v1/replay/snapshots` | Create Replay Snapshot |
| `POST` | `/api/v1/replay/speed` | Set Replay Speed |
| `POST` | `/api/v1/replay/start` | Start Replay |
| `GET` | `/api/v1/replay/status` | Get Replay Status |
| `POST` | `/api/v1/replay/step` | Step Replay |
| `POST` | `/api/v1/replay/stop` | Stop Replay |

## Pine Script Backtesting Engine

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/backtest/pine` | Run Pine Backtest |
| `GET` | `/api/v1/backtest/templates` | Get Pine Templates |

## Quant Research Laboratory

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/research-lab` | List Experiments |
| `POST` | `/api/v1/research-lab` | Create Experiment |
| `GET` | `/api/v1/research-lab/analytics` | Get Analytics |
| `GET` | `/api/v1/research-lab/compare` | Compare Strategies |
| `GET` | `/api/v1/research-lab/datasets` | List Datasets |
| `GET` | `/api/v1/research-lab/{exp_id}` | Get Experiment |
| `POST` | `/api/v1/research-lab/{exp_id}/run` | Run Experiment |
| `GET` | `/api/v1/research-lab/{exp_id}/runs` | Get Runs |

## AI Research & Continuous Improvement Platform

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/research/benchmarks` | Get Research Benchmarks |
| `GET` | `/api/v1/research/experiments` | List Research Experiments |
| `POST` | `/api/v1/research/experiments` | Create Research Experiment |
| `GET` | `/api/v1/research/knowledge` | Search Knowledge Base |
| `POST` | `/api/v1/research/promote` | Promote Experiment |
| `GET` | `/api/v1/research/reports` | Get Research Reports |

## AI Platform

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/ai/cache/clear` | Clear Cache |
| `GET` | `/api/v1/ai/config` | Get Config |
| `POST` | `/api/v1/ai/config/workflow` | Set Workflow Config |
| `POST` | `/api/v1/ai/generate` | Generate |
| `GET` | `/api/v1/ai/health` | Ai Health |
| `GET` | `/api/v1/ai/memory/context` | Get Memory Context |
| `GET` | `/api/v1/ai/metrics` | Ai Metrics |
| `GET` | `/api/v1/ai/permissions/{user_id}` | Get Permissions |
| `GET` | `/api/v1/ai/prompts` | List Prompts |
| `GET` | `/api/v1/ai/tools` | List Tools |

## Multi-Agent Intelligence

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/agents` | List Agents |
| `GET` | `/api/v1/agents/capabilities` | Agent Capabilities |
| `POST` | `/api/v1/agents/query` | Agent Query |

## Hermes AI Copilot

| Method | Path | Operation |
|--------|------|-----------|
| `POST` | `/api/v1/copilot/chat` | Chat |
| `GET` | `/api/v1/copilot/history` | Get History |
| `POST` | `/api/v1/copilot/search` | Search |
| `GET` | `/api/v1/copilot/tools` | Get Tools |

## Knowledge Graph

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/graph/analytics/decision-paths` | Analytics Decision Paths |
| `GET` | `/api/v1/graph/analytics/influential-evidence` | Analytics Influential Evidence |
| `GET` | `/api/v1/graph/analytics/overview` | Analytics Overview |
| `GET` | `/api/v1/graph/analytics/rejection-causes` | Analytics Rejection Causes |
| `GET` | `/api/v1/graph/analytics/temporal` | Analytics Temporal |
| `GET` | `/api/v1/graph/causal/chain/{node_id}` | Causal Chain |
| `GET` | `/api/v1/graph/causal/explain/{decision_id}` | Explain Decision |
| `GET` | `/api/v1/graph/causal/lineage/{position_id}` | Trade Lineage |
| `GET` | `/api/v1/graph/components` | Connected Components |
| `GET` | `/api/v1/graph/history/relationship/{rel_id}` | Relationship History |
| `GET` | `/api/v1/graph/node/{node_id}` | Get Node |
| `GET` | `/api/v1/graph/node/{node_id}/neighbors` | Get Node Neighbors |
| `GET` | `/api/v1/graph/node/{node_id}/relationships` | Get Node Relationships Endpoint |
| `GET` | `/api/v1/graph/nodes` | List Nodes |
| `POST` | `/api/v1/graph/nodes` | Create Node |
| `GET` | `/api/v1/graph/path` | Find Path |
| `POST` | `/api/v1/graph/query` | General Query |
| `GET` | `/api/v1/graph/relationship/{rel_id}` | Get Relationship |
| `POST` | `/api/v1/graph/relationships` | Create Relationship |
| `GET` | `/api/v1/graph/search` | Search Nodes Get |
| `POST` | `/api/v1/graph/search` | Search Nodes |
| `GET` | `/api/v1/graph/subgraph` | Get Subgraph |
| `GET` | `/api/v1/graph/timeline` | Timeline |

## Explainability & Audit Engine

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/audit/diff` | Compare Decisions Diff |
| `GET` | `/api/v1/audit/history` | List Audit Records History |
| `GET` | `/api/v1/audit/story/{decision_id}` | Get Trade Story By Decision Id |
| `GET` | `/api/v1/audit/timeline` | Get Audit Timeline |
| `GET` | `/api/v1/audit/{decision_id}` | Get Audit Record By Decision Id |

## Mission Control & Operations Platform

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/system/alerts` | List Alerts |
| `POST` | `/api/v1/system/alerts/{alert_id}/acknowledge` | Acknowledge Alert |
| `POST` | `/api/v1/system/configuration` | Update Configuration |
| `POST` | `/api/v1/system/configuration/rollback` | Rollback Configuration |
| `GET` | `/api/v1/system/dashboard` | Get Dashboard Overview |
| `GET` | `/api/v1/system/health` | Get System Health |
| `GET` | `/api/v1/system/metrics` | Get System Metrics |
| `GET` | `/api/v1/system/reports` | List Reports |
| `POST` | `/api/v1/system/reports/generate` | Generate Report |
| `GET` | `/api/v1/system/users` | List Users |

## Automation & Workflow Engine

| Method | Path | Operation |
|--------|------|-----------|
| `GET` | `/api/v1/workflows` | List Workflows |
| `POST` | `/api/v1/workflows` | Create Workflow |
| `GET` | `/api/v1/workflows/runs` | List Runs |
| `GET` | `/api/v1/workflows/templates` | List Templates |
| `GET` | `/api/v1/workflows/{wf_id}` | Get Workflow |
| `POST` | `/api/v1/workflows/{wf_id}/run` | Run Workflow |

## WebSocket routes

WebSocket endpoints do not appear in the OpenAPI schema, so they are listed by hand.

| Path | Auth | Declared in |
|------|------|-------------|
| `/api/v1/market/ws/live/{symbol}` | none | `market_realtime.py` — router mounted on `application`, outside `api_v1_router` |
| `/api/v1/market-realtime/ws/live/{symbol}` | bearer token | the same router, mounted a second time on `api_v1_router` |
| `/ws/market/{symbol}` | none | `market_ws.py` — mounted on `application` with no prefix |

`market_realtime.py`'s router is deliberately registered **twice**: once at `/api/v1/market-realtime` on `api_v1_router` (auth-gated, appears in OpenAPI) and once at `/api/v1/market` directly on `application` (un-gated, untagged). Browser WebSockets cannot set an `Authorization` header, which is why the un-gated `/api/v1/market` mount exists.

The frontend connects via `createLiveStream()` in `frontend/src/api/realtime.ts`, which targets the un-gated `/api/v1/market/ws/live/{symbol}` path. That file's HTTP calls use the same un-gated `/api/v1/market` prefix; `MarketRadar.tsx` uses the gated `/api/v1/market-realtime` prefix and goes through the authenticated wrapper.

## OmniTrader API

OmniTrader runs on `:8100` with its own schema. Hermes X exposes a curated subset through the bridge; the full surface is at `http://localhost:8100/docs`.

| Bridge route (`/api/v1/omnitrader/…`) | OmniTrader route (`:8100`) |
|---|---|
| `GET /health` | `GET /health` |
| `GET /portfolio` | `GET /api/portfolio` |
| `GET /journal` | `GET /api/journal` |
| `GET /policies` | `GET /api/policy` |
| `GET /dashboard` | `GET /api/dashboard/data` |
| `GET /preview/{ticker}` | `GET /api/preview/{ticker}` |
| `POST /analyze/{ticker}` | `POST /api/analyze/{ticker}` |

OmniTrader routes with no bridge equivalent — call `:8100` directly: `/api/signal/{ticker}`, `/api/backtest/`, `/api/orders/`, `/api/risk/{size,simulate,stress-test,risk-parity}`, `/api/screener/`, `/api/calendar/*`, `/api/validation/check`, `/api/v1/agents/*`.

## Error responses

All errors carry the correlation ID injected by `CorrelationIdMiddleware`:

```json
{
  "detail": "Error description",
  "correlation_id": "uuid-for-tracing"
}
```

| Status | Meaning |
|--------|---------|
| `401` | Missing, malformed, or expired bearer token |
| `403` | Token lacks the route's required permission — or the dev token endpoint was called in production |
| `422` | Pydantic request validation failed |
| `502` | Unexpected failure from an upstream service (OmniTrader, broker) |
| `503` | OmniTrader unreachable. Detail includes `service_url`, `reason` and a `hint`. |

Bridge `503` detail shape:

```json
{
  "detail": {
    "error": "OmniTrader is unavailable",
    "service_url": "http://localhost:8100",
    "reason": "All connection attempts failed",
    "hint": "Start OmniTrader with: uvicorn omnitrader.api.server:app --port 8100"
  }
}
```

## Interactive documentation

| System | Swagger | ReDoc |
|--------|---------|-------|
| Hermes X | [localhost:8000/docs](http://localhost:8000/docs) | [localhost:8000/redoc](http://localhost:8000/redoc) |
| OmniTrader | [localhost:8100/docs](http://localhost:8100/docs) | [localhost:8100/redoc](http://localhost:8100/redoc) |
