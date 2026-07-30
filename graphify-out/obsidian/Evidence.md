# Evidence

## Purpose
Extracts, weights, and composes evidence from multiple domain modules for decision making.

## Components
- [[Evidence Extraction]] - Pull from domain modules
- [[Evidence Weighting]] - Confidence scoring
- [[Composite Snapshots]] - Combined evidence states
- [[Extractor Registry]] - Plugin system for evidence sources

## Connections
- Receives from [[Market Data]], [[Market Structure]], [[Smart Money]], [[Market Context]]
- Feeds into [[Decision]] for scoring
- Used by [[Scenarios]] for validation

## Files
- `backend/app/evidence/engine.py`
- `backend/app/evidence/service.py`
- `backend/app/evidence/extractors/`

#evidence #composition #decision-support
