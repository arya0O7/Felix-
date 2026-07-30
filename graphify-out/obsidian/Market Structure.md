# Market Structure

## Purpose
Detects market structure patterns: Break of Structure (BOS), Change of Character (CHoCH), swing points, trend classification.

## Components
- [[BOS Detection]] - Break of Structure
- [[CHoCH Detection]] - Change of Character
- [[Swing Points]] - Highs and lows identification
- [[Trend Classification]] - Bullish/Bearish/Sideways
- [[Confidence Scoring]] - Pattern reliability

## Connections
- Uses [[Market Data]] for price input
- Feeds into [[Smart Money]] for institutional patterns
- Provides context for [[Scenarios]]

## Files
- `backend/app/market_structure/engine.py`
- `backend/app/market_structure/service.py`

#market-structure #patterns #trend
