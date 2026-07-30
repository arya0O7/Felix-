"""Market Structure REST API Endpoints.

Exposes market structure analysis, historical structure snapshots, and trend summaries.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.market_structure.repository import MarketStructureRepository
from app.market_structure.service import MarketStructureService
from app.shared.contracts.structure import (
    StructureAnalysis,
)

router = APIRouter()
trend_router = APIRouter()

_market_structure_service: MarketStructureService | None = None


def get_market_structure_service() -> MarketStructureService:
    """Get singleton MarketStructureService instance."""
    if _market_structure_service is None:
        raise RuntimeError("MarketStructureService not initialized")
    return _market_structure_service


def set_market_structure_service(service: MarketStructureService) -> None:
    """Set singleton MarketStructureService instance at app startup."""
    global _market_structure_service  # noqa: PLW0603
    _market_structure_service = service


@router.get(
    "/latest",
    response_model=StructureAnalysis,
    tags=["market-structure"],
)
async def get_latest_structure(
    symbol: str = Query(..., description="Trading symbol, e.g. XAUUSD"),
    timeframe: str = Query(..., description="Candle timeframe, e.g. M15"),
    db: AsyncSession = Depends(get_db),
) -> StructureAnalysis:
    """Get the latest market structure analysis snapshot for a symbol and timeframe."""
    service = get_market_structure_service()
    service.set_repository(MarketStructureRepository(db))
    structure = await service.get_latest_structure(symbol, timeframe)
    if structure is None:
        raise HTTPException(
            status_code=404,
            detail=f"No structure analysis found for {symbol} {timeframe}",
        )
    return structure


@router.get(
    "/history",
    response_model=list[StructureAnalysis],
    tags=["market-structure"],
)
async def get_structure_history(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    limit: int = Query(100, ge=1, le=1000, description="Max history snapshots"),
    db: AsyncSession = Depends(get_db),
) -> list[StructureAnalysis]:
    """Get historical market structure snapshots."""
    service = get_market_structure_service()
    service.set_repository(MarketStructureRepository(db))
    return await service.get_structure_history(symbol, timeframe, limit=limit)


@router.get(
    "/{symbol}",
    tags=["market-structure"],
)
async def get_symbol_structure(
    symbol: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get multi-timeframe market structure analysis for a symbol."""
    service = get_market_structure_service()
    service.set_repository(MarketStructureRepository(db))
    structure = await service.get_symbol_structure(symbol)
    if structure is None:
        raise HTTPException(
            status_code=404,
            detail=f"No multi-timeframe structure data available for symbol '{symbol}'",
        )
    return structure.model_dump(mode="json")


@router.get(
    "/trend/{symbol}",
    tags=["market-structure"],
)
async def get_symbol_trend(
    symbol: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get summary structural trend state across timeframes for a symbol."""
    service = get_market_structure_service()
    service.set_repository(MarketStructureRepository(db))
    return await service.get_symbol_trend(symbol)
