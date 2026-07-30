# Market Data

## Purpose
Provider abstraction for market data ingestion. Supports MT5 and Mock providers.

## Components
- [[Base Provider]] - Abstract interface
- [[MT5 Provider]] - MetaTrader 5 integration
- [[Mock Provider]] - Testing/simulation
- [[Candle Ingestion]] - OHLCV data processing
- [[Streaming]] - Real-time data feeds

## Connections
- Used by [[Market Structure]] for price analysis
- Feeds into [[Smart Money]] for institutional patterns
- Connects to [[Market Context]] for regime detection

## Files
- `backend/app/market_data/providers/`
- `backend/app/market_data/engine.py`
- `backend/app/market_data/service.py`

#market-data #providers #ingestion
