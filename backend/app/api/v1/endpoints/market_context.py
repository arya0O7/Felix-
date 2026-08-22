"""Market Context REST API Endpoints.

Exposes endpoints for market context, history, regime, session, and volatility:
  - GET /market-context/latest
  - GET /market-context/history
  - GET /market-regime
  - GET /market-session
  - GET /market-volatility
"""

from __future__ import annotations

import logging
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.market_context.repository import MarketContextRepository
from app.market_context.service import MarketContextService
from app.shared.contracts.context import MarketContextResponse

logger = logging.getLogger(__name__)

router = APIRouter()

_market_context_service: MarketContextService | None = None


def get_market_context_service() -> MarketContextService:
    """Dependency provider for MarketContextService."""
    global _market_context_service
    if _market_context_service is None:
        _market_context_service = MarketContextService()
    return _market_context_service


def set_market_context_service(service: MarketContextService) -> None:
    """Inject a MarketContextService instance."""
    global _market_context_service
    _market_context_service = service


@router.get(
    "/latest",
    response_model=MarketContextResponse,
    tags=["market-context"],
)
async def get_latest_market_context(
    symbol: str = Query(..., description="Trading symbol (e.g. XAUUSD)"),
    timeframe: str = Query("M15", description="Candle timeframe"),
    service: MarketContextService = Depends(get_market_context_service),
    db: AsyncSession = Depends(get_db),
) -> MarketContextResponse:
    """Get latest Market Context response for a symbol and timeframe."""
    res = await service.get_latest_context(symbol, timeframe, db)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No market context available for {symbol} ({timeframe})",
        )
    return res


@router.get(
    "/history",
    tags=["market-context"],
)
async def get_market_context_history(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get historical market context snapshot records."""
    repo = MarketContextRepository(db)
    records = await repo.get_context_history(symbol, timeframe, limit)
    return [
        {
            "symbol": r.symbol,
            "timeframe": r.timeframe,
            "regime": r.regime,
            "confidence": r.confidence,
            "session": r.session,
            "volatility": r.volatility,
            "overall_score": r.overall_score,
            "timestamp": r.timestamp.isoformat(),
        }
        for r in records
    ]


@router.get(
    "/regime",
    tags=["market-context"],
)
async def get_market_regime(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: MarketContextService = Depends(get_market_context_service),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current market regime classification and evidence."""
    res = await service.get_latest_context(symbol, timeframe, db)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No market regime data available for {symbol}",
        )
    return res.regime_detail.model_dump(mode="json")


@router.get(
    "/session",
    tags=["market-context"],
)
async def get_market_session(
    symbol: str = Query("XAUUSD"),
    timeframe: str = Query("M15"),
    service: MarketContextService = Depends(get_market_context_service),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current trading session and expected liquidity profile."""
    res = await service.get_latest_context(symbol, timeframe, db)
    if res:
        return res.session_detail.model_dump(mode="json")
    from datetime import datetime

    from app.market_context.session import SessionAnalyzer

    analyzer = SessionAnalyzer()
    session = analyzer.analyze_session(datetime.now(UTC))
    return session.model_dump(mode="json")


@router.get(
    "/volatility",
    tags=["market-context"],
)
async def get_market_volatility(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: MarketContextService = Depends(get_market_context_service),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get volatility metrics, score, and expansion/contraction state."""
    res = await service.get_latest_context(symbol, timeframe, db)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No volatility metrics available for {symbol}",
        )
    return res.volatility_detail.model_dump(mode="json")
