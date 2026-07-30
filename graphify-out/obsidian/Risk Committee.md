# Risk Committee

## Purpose
Multi-evaluator risk assessment system with specialized evaluators for different risk dimensions.

## Evaluators
- [[Drawdown Evaluator]] - Portfolio drawdown limits
- [[Volatility Evaluator]] - Vol-based position sizing
- [[Correlation Evaluator]] - Cross-asset correlation
- [[Portfolio Evaluator]] - Portfolio-level risk
- [[Execution Evaluator]] - Slippage and fill risk
- [[Liquidity Evaluator]] - Market depth analysis
- [[Market Evaluator]] - Macro market conditions
- [[Position Evaluator]] - Individual position risk

## Connections
- Receives [[Market Data]] and [[Market Context]]
- Feeds into [[Decision]] for risk-adjusted sizing
- Uses [[Evidence]] for risk scoring

## Files
- `backend/app/risk/engine.py`
- `backend/app/risk/service.py`
- `backend/app/risk/evaluators/`

#risk #committee #evaluation
