"""Phase 10 Strategy Engine REST API Endpoints.

Exposes endpoints for querying and managing execution strategies:
  - GET /strategies
  - GET /strategies/active
  - GET /strategies/history
  - GET /strategies/{id}
  - POST /strategies/{id}/cancel
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.strategy import (
    StrategyItem,
    StrategyLifecycleStatus,
    StrategyListResponse,
    StrategyResponse,
)
from app.strategy.service import StrategyService

logger = logging.getLogger(__name__)

router = APIRouter()

_strategy_service: StrategyService | None = None


def get_strategy_service() -> StrategyService:
    """Dependency provider for StrategyService."""
    global _strategy_service
    if _strategy_service is None:
        from app.events.bus import event_bus
        _strategy_service = StrategyService(event_bus=event_bus)
    return _strategy_service


def set_strategy_service(service: StrategyService) -> None:
    """Inject singleton StrategyService instance."""
    global _strategy_service
    _strategy_service = service


@router.get(
    "",
    response_model=StrategyListResponse,
    tags=["strategies"],
)
async def list_strategies(
    symbol: str | None = Query(None, description="Filter by trading symbol"),
    timeframe: str | None = Query(None, description="Filter by timeframe"),
    status: str | None = Query(None, description="Filter by lifecycle status"),
    strategy_type: str | None = Query(None, description="Filter by strategy type"),
    limit: int = Query(100, ge=1, le=1000),
    service: StrategyService = Depends(get_strategy_service),
    db: AsyncSession = Depends(get_db),
) -> StrategyListResponse:
    """List execution strategies with optional filtering."""
    service.set_session(db)
    items = await service.list_strategies(
        symbol=symbol,
        timeframe=timeframe,
        status=status,
        strategy_type=strategy_type,
        limit=limit,
    )
    return StrategyListResponse(count=len(items), strategies=items)


@router.get(
    "/active",
    response_model=StrategyListResponse,
    tags=["strategies"],
)
async def get_active_strategies(
    service: StrategyService = Depends(get_strategy_service),
    db: AsyncSession = Depends(get_db),
) -> StrategyListResponse:
    """Get currently active or pending execution strategies."""
    service.set_session(db)
    items = await service.list_active_strategies()
    return StrategyListResponse(count=len(items), strategies=items)


@router.get(
    "/history",
    response_model=StrategyListResponse,
    tags=["strategies"],
)
async def get_strategy_history(
    limit: int = Query(100, ge=1, le=1000),
    service: StrategyService = Depends(get_strategy_service),
    db: AsyncSession = Depends(get_db),
) -> StrategyListResponse:
    """Get historical completed, cancelled, or expired strategies."""
    service.set_session(db)
    all_strategies = await service.list_strategies(limit=limit)
    history = [
        s for s in all_strategies
        if str(s.status) in (
            StrategyLifecycleStatus.COMPLETED,
            StrategyLifecycleStatus.CANCELLED,
            StrategyLifecycleStatus.EXPIRED,
        )
    ]
    return StrategyListResponse(count=len(history), strategies=history)


@router.get(
    "/{strategy_id}",
    response_model=StrategyResponse,
    tags=["strategies"],
)
async def get_strategy_by_id(
    strategy_id: str,
    service: StrategyService = Depends(get_strategy_service),
    db: AsyncSession = Depends(get_db),
) -> StrategyResponse:
    """Get detailed plan for a specific strategy by ID."""
    service.set_session(db)
    item = await service.get_strategy(strategy_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy with ID '{strategy_id}' not found.",
        )
    return StrategyResponse(strategy=item)


@router.post(
    "/{strategy_id}/cancel",
    response_model=StrategyResponse,
    tags=["strategies"],
)
async def cancel_strategy(
    strategy_id: str,
    reason: str = Query("Manual API cancellation", description="Cancellation reason"),
    service: StrategyService = Depends(get_strategy_service),
    db: AsyncSession = Depends(get_db),
) -> StrategyResponse:
    """Manually cancel an active or planned strategy."""
    service.set_session(db)
    updated = await service.update_strategy_status(
        strategy_id=strategy_id,
        new_status=StrategyLifecycleStatus.CANCELLED,
        reason=reason,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy with ID '{strategy_id}' not found.",
        )
    return StrategyResponse(strategy=updated)
