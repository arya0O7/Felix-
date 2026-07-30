# Getting Started

## Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose
- Git

## Quick Start (Docker)

```bash
# Clone and start all services
git clone <repository-url>
cd hermes-x
cp .env.example .env
docker compose up -d

# Verify services
curl http://localhost:8000/api/v1/health/health
# Frontend available at http://localhost
```

## Local Development

### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements-dev.txt

# Start database services only
docker compose up -d postgres redis

# Run the API server
uvicorn app.main:app --reload --port 8000

# Run tests
pytest -v

# Run linter
ruff check .
black --check .
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev

# Build for production
npm run build
```

## Available Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health/health` | Liveness probe |
| GET | `/api/v1/health/ready` | Readiness probe |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc documentation |

## Pre-commit Hooks

```bash
# Install pre-commit hooks
pre-commit install

# Run against all files
pre-commit run --all-files
```
