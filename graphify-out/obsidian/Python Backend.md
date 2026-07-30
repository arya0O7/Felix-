# Python Backend

## Stack
- Python 3.12+
- FastAPI
- SQLAlchemy 2.0 (async)
- asyncpg
- Alembic

## Structure
```
backend/
├── app/
│   ├── api/          # REST endpoints
│   ├── core/         # Config, DB, Redis
│   ├── events/       # Event bus
│   ├── evidence/     # Evidence extraction
│   ├── market_data/  # Provider abstraction
│   ├── market_context/ # Regime, volatility
│   ├── market_structure/ # BOS, CHoCH
│   ├── middleware/    # Cross-cutting
│   ├── risk/         # Risk committee
│   ├── scenarios/    # Scenario generation
│   ├── shared/       # Contracts, types
│   ├── smart_money/  # Institutional patterns
│   └── decision/     # Decision pipeline
├── alembic/          # Migrations
└── tests/            # pytest
```

#python #backend #fastapi
