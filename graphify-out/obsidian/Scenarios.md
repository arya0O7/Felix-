# Scenarios

## Purpose
Generates, ranks, and resolves conflicting trading scenarios based on evidence.

## Components
- [[Scenario Generation]] - Breakout, reversal, pullback types
- [[Scenario Ranking]] - Priority scoring
- [[Conflict Resolution]] - Handle contradictory signals
- [[Scenario Types]] - Breakout, reversal, pullback, continuation

## Connections
- Uses [[Evidence]] as input
- Receives [[Market Context]] for regime
- Feeds into [[Decision]] pipeline

## Files
- `backend/app/scenarios/engine.py`
- `backend/app/scenarios/service.py`

#scenarios #trading-scenarios #ranking
