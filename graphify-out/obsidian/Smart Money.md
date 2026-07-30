# Smart Money

## Purpose
Detects institutional trading patterns: order blocks, fair value gaps, liquidity pools, imbalances.

## Components
- [[Order Blocks]] - Institutional supply/demand zones
- [[Fair Value Gaps]] - Price imbalances
- [[Liquidity Pools]] - Stop loss clusters
- [[Imbalances]] - Price efficiency gaps
- [[Premium Discount Zones]] - Fair value areas
- [[Breakers]] - Failed order blocks

## Connections
- Uses [[Market Data]] for price analysis
- Receives [[Market Structure]] for context
- Provides [[Evidence]] for decision making

## Files
- `backend/app/smart_money/engine.py`
- `backend/app/smart_money/service.py`
- `backend/app/smart_money/order_blocks.py`
- `backend/app/smart_money/fvg.py`

#smart-money #institutional #patterns
