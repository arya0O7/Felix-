"""Scenario REST API Endpoints.

Exposes endpoints for market scenarios:
  - GET /scenarios
  - GET /scenarios/active
  - GET /scenarios/top
  - GET /scenarios/history
  - GET /scenarios/{id}
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.scenarios.repository import ScenarioRepository
from app.scenarios.service import ScenarioService
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioListResponse,
    ScenarioResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

_scenario_service: ScenarioService | None = None


def get_scenario_service() -> ScenarioService:
    """Dependency provider for ScenarioService."""
    global _scenario_service
    if _scenario_service is None:
        _scenario_service = ScenarioService()
    return _scenario_service


def set_scenario_service(service: ScenarioService) -> None:
    """Inject a ScenarioService instance."""
    global _scenario_service
    _scenario_service = service


@router.get(
    "",
    response_model=ScenarioListResponse,
    tags=["scenarios"],
)
async def get_all_scenarios(
    symbol: str = Query(..., description="Trading symbol (e.g. XAUUSD)"),
    timeframe: str = Query("M15", description="Candle timeframe"),
    service: ScenarioService = Depends(get_scenario_service),
    db: AsyncSession = Depends(get_db),
) -> ScenarioListResponse:
    """Get list of all generated scenarios for symbol and timeframe."""
    active = await service.get_active_scenarios_async(symbol, timeframe, db)
    top = active[0] if active else None
    return ScenarioListResponse(
        symbol=symbol,
        timeframe=timeframe,
        total_count=len(active),
        top_scenario=top,
        scenarios=active,
    )


@router.get(
    "/active",
    response_model=list[ScenarioItem],
    tags=["scenarios"],
)
async def get_active_scenarios(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: ScenarioService = Depends(get_scenario_service),
    db: AsyncSession = Depends(get_db),
) -> list[ScenarioItem]:
    """Get active scenarios sorted by rank score."""
    return await service.get_active_scenarios_async(symbol, timeframe, db)


@router.get(
    "/top",
    response_model=ScenarioItem,
    tags=["scenarios"],
)
async def get_top_scenario(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: ScenarioService = Depends(get_scenario_service),
    db: AsyncSession = Depends(get_db),
) -> ScenarioItem:
    """Get top-ranked single scenario."""
    active = await service.get_active_scenarios_async(symbol, timeframe, db)
    if not active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active scenarios found for {symbol} {timeframe}",
        )
    return active[0]


@router.get(
    "/kronos/forecast/{symbol}",
    tags=["scenarios"],
)
async def get_kronos_forecast(
    symbol: str,
    timeframe: str = Query("M15", description="Candle timeframe"),
    horizon: int = Query(24, ge=1, le=100, description="Forecast horizon steps"),
) -> dict:
    """Get zero-shot Kronos Foundation Model K-line predictions and confidence bands."""
    from app.market_data.providers.realtime import get_realtime_provider
    from app.ml.kronos import get_kronos_service

    provider = get_realtime_provider()
    history = await provider.get_historical(symbol=symbol, timeframe=timeframe, count=50)

    kronos = get_kronos_service()
    forecast = kronos.predict_candles(symbol=symbol, timeframe=timeframe, candles=history, horizon=horizon)
    return forecast.model_dump()


@router.get(
    "/history",
    tags=["scenarios"],
)
async def get_scenarios_history(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get scenario lifecycle and probability timeline history."""
    repo = ScenarioRepository(db)
    return await repo.get_timeline_history(symbol, timeframe, limit)


@router.get(
    "/{scenario_id}",
    response_model=ScenarioResponse,
    tags=["scenarios"],
)
async def get_scenario_by_id(
    scenario_id: str,
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: ScenarioService = Depends(get_scenario_service),
    db: AsyncSession = Depends(get_db),
) -> ScenarioResponse:
    """Get scenario detail by ID including rank and conflict resolution."""
    res = service.get_scenario_by_id(symbol, timeframe, scenario_id)
    if not res:
        repo = ScenarioRepository(db)
        item = await repo.get_scenario_by_id(scenario_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scenario with ID {scenario_id} not found",
            )
        res = ScenarioResponse(
            scenario=item,
            rank=1,
            total_active=1,
            conflicts=[],
        )
    return res
