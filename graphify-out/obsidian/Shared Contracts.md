# Shared Contracts

## Purpose
Pydantic dataclasses shared between modules. Import from here for cross-module types.

## Components
- [[Event Types]] - Domain event definitions
- [[Data Models]] - Shared data structures
- [[Enums]] - Common enumerations

## Connections
- Used by all modules for type safety
- Imported by [[Event Bus]], [[Evidence]], [[Decision]]

## Files
- `backend/app/shared/contracts/events.py`
- `backend/app/shared/contracts/`

#shared-contracts #types #pydantic
