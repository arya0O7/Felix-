# Architecture Overview

## System Architecture

Hermes X follows a **clean architecture** monolith pattern, designed to be decomposed into microservices as the system scales.

```
┌─────────────────────────────────────────────────────────┐
│                     Frontend (React)                     │
│                    Port: 5173 / 80                       │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP / WebSocket
                         ▼
┌─────────────────────────────────────────────────────────┐
│                  API Layer (FastAPI)                      │
│              Port: 8000 | /api/v1/*                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │ Routes   │  │Middleware│  │ WebSocket Manager    │  │
│  └────┬─────┘  └──────────┘  └──────────────────────┘  │
│       │                                                  │
│       ▼                                                  │
│  ┌──────────────────────────────────────────────────┐   │
│  │              Service Layer                       │   │
│  │  (Business Logic, Validation, Orchestration)     │   │
│  └──────────────────┬───────────────────────────────┘   │
│                     │                                    │
│                     ▼                                    │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ Repository  │  │  Event Bus   │  │   Services   │   │
│  │   Layer     │  │  (Pub/Sub)   │  │  (External)  │   │
│  └──────┬──────┘  └──────────────┘  └──────────────┘   │
└─────────┼────────────────────────────────────────────────┘
          │
          ▼
┌───────────────────┐  ┌───────────────────┐
│   PostgreSQL      │  │     Redis          │
│  (Primary Store)  │  │  (Cache/PubSub)    │
│   Port: 5432      │  │   Port: 6379       │
└───────────────────┘  └───────────────────┘
```

## Layer Responsibilities

### API Layer (`app/api/`)
- HTTP request/response handling
- Input validation via Pydantic schemas
- Route versioning (`/api/v1/`)
- Authentication middleware

### Service Layer (`app/services/`)
- Business logic and domain rules
- Transaction orchestration
- Event publishing

### Repository Layer (`app/repositories/`)
- Data access abstraction
- Query building
- Database session management

### Event Layer (`app/events/`)
- In-process event bus (Phase 0)
- Will evolve to Redis Streams / message broker
- Enables loose coupling between modules

### Core (`app/core/`)
- Configuration management
- Database/Redis connection factories
- Security utilities
- Shared dependencies

## Key Design Decisions

1. **Async-first**: All I/O is async to handle high concurrency from real-time market data streams.
2. **Dependency injection**: FastAPI's DI system keeps components loosely coupled and testable.
3. **Layer isolation**: Each layer only communicates through its public interface.
4. **Event-driven foundation**: The event bus is in place from Day 1, even though it isn't used yet.
5. **API versioning**: URL-based versioning allows simultaneous multi-version support.
