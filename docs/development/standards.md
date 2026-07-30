# Development Standards

## Python

- **Version**: Python 3.12+
- **Formatter**: Black (line length 88)
- **Linter**: Ruff (replaces flake8, isort, pyupgrade)
- **Type Checker**: MyPy (strict mode)
- **Testing**: pytest + pytest-asyncio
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
