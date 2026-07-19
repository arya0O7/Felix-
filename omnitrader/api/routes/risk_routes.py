"""
Risk simulation and portfolio optimization API routes.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction
from omnitrader.risk.simulator import RiskSimulator
from omnitrader.risk.optimizer import PortfolioOptimizer
from omnitrader.schemas.models import PortfolioState, TradeDecision

log = get_logger(__name__, component="risk_routes")

router = APIRouter(prefix="/api/risk", tags=["risk"])

# Shared instances (injected from server.py)
_portfolio: Optional[PortfolioState] = None


def init_risk_routes(portfolio: PortfolioState):
    global _portfolio
    _portfolio = portfolio


# ---------------------------------------------------------------------------
# Request / Response Models
# ---------------------------------------------------------------------------

class SimulateRequest(BaseModel):
    ticker: str
    direction: Direction = Direction.BUY
    quantity: int = 0
    current_price: float = 0.0
    historical_returns: List[float] = Field(default_factory=list)
    volatility: Optional[float] = None
    n_simulations: int = 10_000
    horizon_days: int = 20


class StressTestRequest(BaseModel):
    scenarios: Optional[List[Dict[str, Any]]] = None


class SizePositionRequest(BaseModel):
    ticker: str
    direction: Direction = Direction.BUY
    current_price: float = 0.0
    win_rate: float = 0.55
    avg_win: float = 0.03
    avg_loss: float = 0.02
    atr: Optional[float] = None


class RiskParityRequest(BaseModel):
    assets: List[Dict[str, Any]]  # [{"ticker": "AAPL", "volatility": 0.25}, ...]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/simulate")
def simulate_risk(request: SimulateRequest) -> Dict[str, Any]:
    """Run Monte Carlo simulation for a proposed trade."""
    if _portfolio is None:
        raise HTTPException(status_code=503, detail="Portfolio not initialized")

    try:
        simulator = RiskSimulator(
            n_simulations=request.n_simulations,
            horizon_days=request.horizon_days,
        )

        decision = TradeDecision(
            ticker=request.ticker,
            direction=request.direction,
            quantity=request.quantity,
        )

        metrics = simulator.simulate(
            portfolio=_portfolio,
            decision=decision,
            historical_returns=request.historical_returns or None,
            volatility=request.volatility,
            current_price=request.current_price,
        )

        return {"simulation": metrics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stress-test")
def stress_test(request: StressTestRequest) -> Dict[str, Any]:
    """Run stress scenarios against the portfolio."""
    if _portfolio is None:
        raise HTTPException(status_code=503, detail="Portfolio not initialized")

    try:
        simulator = RiskSimulator()
        results = simulator.stress_test(_portfolio, scenarios=request.scenarios)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/size")
def size_position(request: SizePositionRequest) -> Dict[str, Any]:
    """Calculate optimal position size using Kelly criterion."""
    if _portfolio is None:
        raise HTTPException(status_code=503, detail="Portfolio not initialized")

    try:
        optimizer = PortfolioOptimizer()
        decision = TradeDecision(
            ticker=request.ticker,
            direction=request.direction,
            confidence=0.5,
        )

        sizing = optimizer.size_position(
            portfolio=_portfolio,
            decision=decision,
            current_price=request.current_price,
            win_rate=request.win_rate,
            avg_win=request.avg_win,
            avg_loss=request.avg_loss,
            atr=request.atr,
        )

        return {"sizing": sizing}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/risk-parity")
def risk_parity_weights(request: RiskParityRequest) -> Dict[str, Any]:
    """Calculate risk-parity weights for a set of assets."""
    try:
        optimizer = PortfolioOptimizer()
        weights = optimizer.risk_parity_weights(request.assets)
        return {"weights": weights}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
