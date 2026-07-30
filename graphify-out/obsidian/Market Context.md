# Market Context

## Purpose
Classifies market regime, volatility, sessions, trend quality, and participation metrics.

## Components
- [[Regime Classification]] - Trend/Ranging/Volatile
- [[Volatility Analysis]] - ATR, realized vol
- [[Session Analysis]] - London/NY/Asian sessions
- [[Trend Quality]] - Strength and sustainability
- [[Participation]] - Volume and momentum

## Connections
- Uses [[Market Data]] for price/volume
- Receives [[Market Structure]] for trend context
- Provides [[Evidence]] for [[Scenarios]]

## Files
- `backend/app/market_context/engine.py`
- `backend/app/market_context/service.py`
- `backend/app/market_context/regime.py`
- `backend/app/market_context/volatility.py`

#market-context #regime #volatility
