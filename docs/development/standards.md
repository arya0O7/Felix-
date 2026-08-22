# Development Standards

## Python

- **Version**: Python 3.12+ (`requires-python = ">=3.12"`). Not 3.10 — the codebase uses `datetime.UTC` (3.11+).
- **Formatter**: Black (line length 88)
- **Linter**: Ruff (replaces flake8, isort, pyupgrade). Selected rules: `E, W, F, I, N, UP, B, A, C4, SIM, TCH, RUF`
- **Type Checker**: MyPy (strict mode)
- **Testing**: pytest + pytest-asyncio, `asyncio_mode = "auto"`
- **Style**: All functions and classes must have type hints

## TypeScript / React

- **Version**: TypeScript 5.5+, React 18
- **Build Tool**: Vite 5
- **Linter**: ESLint
- **Formatter**: Prettier

## Git Workflow

- Branch naming: `feature/`, `fix/`, `chore/`
- All PRs require passing CI (lint + tests)
- Squash merge into `main`
- Conventional commits preferred

## Code Principles

1. **Single Responsibility**: Each module does one thing well.
2. **Explicit is Better**: Type hints, named parameters, clear error messages.
3. **Fail Fast**: Validate inputs early, raise meaningful errors.
4. **Test Everything**: If it can break, it needs a test.
5. **No Secrets in Code**: All secrets via environment variables.

## Repository conventions

These are enforced by review, not by a linter — they're what keeps the module boundaries real.

### Backend

- **Endpoints stay thin.** A route calls one domain `Service` method and returns. No business logic, no direct repository or engine access.
- **Cross-module types come from `app/shared/contracts/`**, never from a sibling domain module. Domain event types go in `app/shared/contracts/events.py`.
- **Domain internals follow the four-file shape**: `engine.py` (pure logic, no I/O) → `service.py` (facade) → `repository.py` (data access) → `events.py` (publishers).
- **Services are constructed in `lifespan()`** in `main.py` and injected via `set_<name>_service()`. Don't instantiate a service inside an endpoint.
- **Config goes through `Settings`**, `HERMES_`-prefixed, accessed via the cached `get_settings()`. Don't read `os.environ` directly — pydantic-settings loads `.env` into `Settings`, not into the process environment, so `os.environ` won't see it.
- **New routes go on `api_v1_router`** so they inherit authentication. Mounting on `application` bypasses the token check — only do it deliberately, and say why in a comment.
- **A catch-all `/{param}` route is registered last, never declared first.** Starlette resolves routes in registration order, so `@router.get("/{symbol}")` above a literal `/liquidity` makes `/liquidity` permanently unreachable — it is served as `symbol="liquidity"`. Seventeen routes across `smart_money`, `decisions`, `evidence`, `market_data`, `research_lab` and `workflows` were dead this way. Where the handler must stay near the top of the file, drop the decorator and register it at module end with `router.add_api_route("/{symbol}", handler, methods=["GET"], ...)`. Watch stacked decorators especially: the **outermost** decorator registers last in Python, but a `/{param}` anywhere in the stack still precedes every route declared below it.
- **External calls translate their errors.** Never let an upstream failure surface as a bare `500`; map unreachable to `503` and unexpected upstream responses to `502`, as `app/omnitrader/client.py` does.

### Frontend

- **All `/api/v1/*` calls go through `frontend/src/lib/http.ts`** — `fetchJson<T>()` for JSON, `authFetch()` when you need the raw `Response`. Don't call `fetch` directly and don't add another private `fetchJson`; there used to be five copies of it.
- Keep each `src/api/*.ts` module's `BASE` constant and typed exports colocated with its calls.

### Repository-wide

- `requirements.txt` at the repo root is **OmniTrader's**. Hermes X uses `backend/requirements.txt` and `backend/requirements-dev.txt`.
- `graphify-out/` is generated. Regenerate it with `/graphify`; don't hand-edit.
- `CLAUDE.md` and `AGENTS.md` are kept byte-identical apart from the title and the first line. Change both.
