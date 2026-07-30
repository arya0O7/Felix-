# Hermes X - Trading OS

## Architecture
- [[Market Data]] - Provider abstraction, candle ingestion, streaming
- [[Market Structure]] - BOS/CHoCH detection, swing points, trend
- [[Smart Money]] - Order blocks, FVGs, liquidity pools
- [[Market Context]] - Regime classification, volatility, sessions
- [[Evidence]] - Evidence extraction, weighting, composites
- [[Scenarios]] - Scenario generation, ranking, conflicts
- [[Decision]] - Decision pipeline, scoring, policy engine
- [[Risk Committee]] - Multi-evaluator risk assessment
- [[Replay]] - Simulation controller, journaling

## Core Systems
- [[Event Bus]] - In-process async pub/sub
- [[Shared Contracts]] - Pydantic dataclasses
- [[Core]] - Config, database, Redis, security
- [[Middleware]] - Correlation, timing, exceptions
- [[API]] - Versioned REST endpoints

## Tech Stack
- [[Python Backend]] - FastAPI, SQLAlchemy async, Alembic
- [[React Frontend]] - TypeScript, Vite
- [[Infrastructure]] - PostgreSQL, Redis, Docker
