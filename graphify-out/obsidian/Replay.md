# Replay

## Purpose
Simulation controller for backtesting and replaying historical market data.

## Components
- [[Simulation Controller]] - Run/pause/step through data
- [[Dataset Management]] - Load and manage historical data
- [[Snapshots]] - State capture at points in time
- [[Journaling]] - Trade logging and analysis

## Connections
- Uses [[Market Data]] for historical feeds
- Runs through all domain modules for simulation
- Generates [[Evidence]], [[Scenarios]], [[Decision]] in replay mode

## Files
- `backend/app/replay/engine.py`
- `backend/app/replay/service.py`

#replay #simulation #backtesting
