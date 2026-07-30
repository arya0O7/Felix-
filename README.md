# Hermes X

**Institutional-Grade AI Trading Operating System**

Hermes X is a modular, event-driven trading platform that integrates AI agents, real-time market data, technical indicators, and broker execution into a unified operating system for algorithmic trading.

---

## Architecture

Hermes X is built on a **clean architecture monolith** designed for future decomposition into microservices.

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│   React UI   │────▶│  FastAPI API  │────▶│   PostgreSQL     │
│   (Vite)     │     │  (async)      │     │   (asyncpg)      │
└──────────────┘     └──────┬───────┘     └──────────────────┘
                            │
                     ┌──────┴───────┐
                     │    Redis      │
                     │  (cache/pub)  │
                     └──────────────┘
```

**Key design decisions:**
- Async-first Python backend for high-concurrency market data handling
- Event bus architecture for loose coupling between trading modules
- API versioning for backward compatibility
- Type-safe configuration via Pydantic Settings
- Multi-stage Docker builds for production-ready images

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, TypeScript, Vite 5 |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0 (async) |
| **Database** | PostgreSQL 16, Redis 7 |
| **Infrastructure** | Docker, Docker Compose, Nginx |
| **Linting** | Ruff, Black, MyPy, ESLint, Prettier |
| **Testing** | pytest, pytest-asyncio, pytest-cov |
| **CI/CD** | GitHub Actions |

## Quick Start

### Docker (Recommended)

```bash
git clone https://github.com/arya0O7/Felix-.git
cd Felix-
cp .env.example .env
docker compose up -d
```

- **API**: http://localhost:8000
- **Frontend**: http://localhost
- **Swagger Docs**: http://localhost:8000/docs

### Local Development

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
docker compose up -d postgres redis
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
hermes-x/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/v1/             # Versioned API endpoints
│   │   ├── core/               # Config, DB, Redis, security
│   │   ├── events/             # Event bus infrastructure
│   │   ├── middleware/          # Custom middleware
│   │   ├── models/             # SQLAlchemy models
│   │   ├── repositories/       # Data access layer
│   │   ├── schemas/            # Pydantic schemas
│   │   └── services/           # Business logic
│   ├── tests/                  # Backend tests
│   ├── alembic/                # Database migrations
│   └── Dockerfile
├── frontend/                   # React (Vite) frontend
│   ├── src/
│   └── Dockerfile
├── docs/                       # Documentation
│   ├── architecture/
│   ├── api/
│   ├── development/
│   └── deployment/
├── .github/workflows/          # CI/CD pipelines
├── docker-compose.yml          # Development environment
├── docker-compose.prod.yml     # Production environment
└── .pre-commit-config.yaml     # Pre-commit hooks
```

## Development

### Linting & Formatting

```bash
# Backend
cd backend
ruff check .
ruff format .
black .

# Frontend
cd frontend
npm run lint
```

### Testing

```bash
# Backend
cd backend
pytest -v --cov=app

# Install pre-commit hooks
pre-commit install
```

## Roadmap

- [ ] Phase 0: Foundation (current)
- [ ] Phase 1: Market Data & Indicator Engine
- [ ] Phase 2: Trading Strategy Framework
- [ ] Phase 3: AI Agent Integration
- [ ] Phase 4: MT5 Bridge & Execution
- [ ] Phase 5: Dashboard & Monitoring
- [ ] Phase 6: Production Hardening

## License

MIT License — see [LICENSE](LICENSE) for details.
