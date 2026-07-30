"""Phase 13 Paper Trading Engine & Feature Flags REST API Endpoints.

Exposes endpoints for querying and managing simulated paper trades, positions, virtual accounts,
trade journals, performance metrics, and feature flags:
  - GET /paper/orders
  - GET /paper/positions
  - GET /paper/account
  - GET /paper/performance
  - GET /paper/journal
  - POST /paper/reset
  - GET /paper/flags
  - POST /paper/flags/{name}/toggle
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.paper import (
    FeatureFlag,
    FeatureFlagListResponse,
    PaperOrderListResponse,
    PaperPerformanceMetrics,
    PaperPositionListResponse,
    TradeJournalListResponse,
    VirtualAccount,
)
from app.paper.service import PaperTradingService

logger = logging.getLogger(__name__)

router = APIRouter()

_paper_service: PaperTradingService | None = None


def get_paper_service() -> PaperTradingService:
    """Dependency provider for PaperTradingService."""
    global _paper_service
    if _paper_service is None:
        from app.events.bus import event_bus
        _paper_service = PaperTradingService(event_bus=event_bus)
    return _paper_service


def set_paper_service(service: PaperTradingService) -> None:
    """Inject singleton PaperTradingService instance."""
    global _paper_service
    _paper_service = service


@router.get(
    "/orders",
    response_model=PaperOrderListResponse,
    tags=["paper"],
)
async def list_paper_orders(
    status: str | None = Query(None, description="Filter by order status (Pending, Filled, etc.)"),
    limit: int = Query(100, ge=1, le=1000),
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> PaperOrderListResponse:
    """List simulated paper trading orders."""
    service.set_session(db)
    orders = await service.list_orders(status=status, limit=limit)
    return PaperOrderListResponse(count=len(orders), orders=orders)


@router.get(
    "/positions",
    response_model=PaperPositionListResponse,
    tags=["paper"],
)
async def list_paper_positions(
    is_open: bool | None = Query(None, description="Filter by open/closed status"),
    limit: int = Query(100, ge=1, le=1000),
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> PaperPositionListResponse:
    """List paper trading open/closed positions."""
    service.set_session(db)
    positions = await service.list_positions(is_open=is_open, limit=limit)
    return PaperPositionListResponse(count=len(positions), positions=positions)


@router.get(
    "/account",
    response_model=VirtualAccount,
    tags=["paper"],
)
async def get_virtual_account_state(
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> VirtualAccount:
    """Get current virtual account balance, equity, margin level, and drawdown."""
    service.set_session(db)
    return await service.get_account_state()


@router.get(
    "/performance",
    response_model=PaperPerformanceMetrics,
    tags=["paper"],
)
async def get_paper_performance(
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> PaperPerformanceMetrics:
    """Get paper trading performance metrics (win rate, profit factor, Sharpe, etc.)."""
    service.set_session(db)
    return await service.get_performance()


@router.get(
    "/journal",
    response_model=TradeJournalListResponse,
    tags=["paper"],
)
async def list_trade_journal(
    limit: int = Query(100, ge=1, le=1000),
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> TradeJournalListResponse:
    """List trade journal log entries."""
    service.set_session(db)
    entries = await service.list_journal(limit=limit)
    return TradeJournalListResponse(count=len(entries), journal=entries)


@router.post(
    "/reset",
    response_model=VirtualAccount,
    tags=["paper"],
)
async def reset_paper_trading(
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> VirtualAccount:
    """Reset paper trading state, clear positions, and restore virtual account starting balance."""
    service.set_session(db)
    return await service.reset_paper_trading()


@router.get(
    "/flags",
    response_model=FeatureFlagListResponse,
    tags=["feature-flags"],
)
async def list_feature_flags(
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> FeatureFlagListResponse:
    """List all system feature flags."""
    service.set_session(db)
    flags = await service.list_feature_flags()
    return FeatureFlagListResponse(count=len(flags), flags=flags)


@router.post(
    "/flags/{flag_name}/toggle",
    response_model=FeatureFlag,
    tags=["feature-flags"],
)
async def toggle_feature_flag(
    flag_name: str,
    enabled: bool | None = Query(None, description="Explicit enable/disable state"),
    service: PaperTradingService = Depends(get_paper_service),
    db: AsyncSession = Depends(get_db),
) -> FeatureFlag:
    """Toggle or update feature flag status."""
    service.set_session(db)
    flag = await service.toggle_feature_flag(flag_name=flag_name, enabled=enabled)
    if not flag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Feature flag with name '{flag_name}' not found.",
        )
    return flag
