# Infrastructure

## Services
- [[PostgreSQL 16]] - Primary database
- [[Redis 7]] - Caching, pub/sub
- [[Docker]] - Container orchestration

## Docker Compose
```bash
docker compose up -d              # All services
docker compose up -d postgres redis  # Just DB
```

## Pre-commit
```bash
pre-commit install                # One-time setup
pre-commit run --all-files        # Run manually
```

#infrastructure #docker #postgres #redis
