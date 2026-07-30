# Middleware

## Purpose
Cross-cutting concerns: correlation ID, timing, exception handling.

## Components
- [[Correlation ID]] - Request tracing
- [[Timing Middleware]] - Performance measurement
- [[Exception Handler]] - Error normalization

## Connections
- Added in [[API]] main.py (order matters)
- Uses [[Core]] for configuration

## Files
- `backend/app/middleware/correlation.py`
- `backend/app/middleware/timing.py`
- `backend/app/middleware/exceptions.py`

#middleware #cross-cutting #observability
