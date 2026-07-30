# Decision

## Purpose
Decision pipeline with scoring, lifecycle management, policy engine, and conflict resolution.

## Components
- [[Decision Pipeline]] - Sequential processing
- [[Scoring Engine]] - Multi-factor scoring
- [[Lifecycle Management]] - State transitions
- [[Policy Engine]] - Rules and constraints
- [[Conflict Resolution]] - Handle competing decisions

## Connections
- Uses [[Evidence]] and [[Scenarios]] as input
- Receives [[Risk Committee]] assessment
- Outputs trading signals

## Files
- `backend/app/decision/engine.py`
- `backend/app/decision/service.py`
- `backend/app/decision/scoring.py`
- `backend/app/decision/policy.py`

#decision #pipeline #scoring
