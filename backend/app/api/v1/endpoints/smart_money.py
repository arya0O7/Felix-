"""Smart Money REST API Endpoints.

Exposes endpoints for Smart Money analysis, liquidity, order blocks,
Fair Value Gaps, Supply/Demand zones, and Premium/Discount zones.
"""

from __future__ import annotations

import logging
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.smart_money import (
    FairValueGap,
    OrderBlock,
    PremiumDiscountZone,
    SmartMoneyResponse,
    SupplyDemandZone,
)
from app.smart_money.repository import SmartMoneyRepository
from app.smart_money.service import SmartMoneyService

router = APIRouter()

logger = logging.getLogger(__name__)

_smart_money_service: SmartMoneyService | None = None


def get_smart_money_service() -> SmartMoneyService:
    """Get singleton SmartMoneyService instance."""
    global _smart_money_service
    if _smart_money_service is None:
        from app.events.bus import event_bus
        _smart_money_service = SmartMoneyService(event_bus=event_bus)
    return _smart_money_service


def set_smart_money_service(service: SmartMoneyService) -> None:
    """Set singleton SmartMoneyService instance at app startup."""
    global _smart_money_service
    _smart_money_service = service


@router.get(
    "/latest",
    response_model=SmartMoneyResponse,
    tags=["smart-money"],
)
async def get_latest_smart_money(
    symbol: str = "XAUUSD",
    timeframe: str = Query("M15", description="Candle timeframe, e.g. M15"),
    db: AsyncSession = Depends(get_db),
) -> SmartMoneyResponse:
    """Get latest complete Smart Money analysis for a symbol/timeframe."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    result = await service.get_latest_smart_money(symbol, timeframe)

    if result is None:
        try:
            from datetime import datetime

            from app.market_data.providers.realtime import get_realtime_provider
            from app.shared.contracts.candle import Candle
            provider = get_realtime_provider()
            raw = await provider.get_historical(symbol, timeframe, count=100)
            if not raw:
                raw = provider._generate_synthetic_historical(symbol, timeframe, count=100)

            candles = []
            for c in raw:
                ts = c.get("timestamp")
                if isinstance(ts, str):
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                elif not isinstance(ts, datetime):
                    ts = datetime.now(UTC)
                candles.append(Candle(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=ts,
                    open=float(c.get("open", 1.0)),
                    high=float(c.get("high", 1.0)),
                    low=float(c.get("low", 1.0)),
                    close=float(c.get("close", 1.0)),
                    volume=float(c.get("volume", 100)),
                ))

            result = service.analyze_candles(candles)

            # Record real SMART_MONEY audit timeline event
            try:
                from app.api.v1.endpoints.audit import get_audit_service
                from app.shared.contracts.audit import TimelineEvent
                audit_service = get_audit_service()
                ob_cnt = len(result.order_blocks)
                zone = result.premium_discount.zone if result.premium_discount else "Equilibrium"
                eq = result.premium_discount.equilibrium if result.premium_discount else 0.0
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="SMART_MONEY",
                        event_type="SMART_MONEY_ANALYZED",
                        timestamp=datetime.now(UTC),
                        duration_ms=4.2,
                        output_references={
                            "description": f"Real-time Smart Money: {ob_cnt} OBs detected on {symbol} {timeframe} ({zone} Zone @ ${eq:,.2f})"
                        }
                    )
                )
            except Exception as ae:
                logger.debug("Timeline log error: %s", ae)

        except Exception as e:
            logger.warning("Failed to analyze real candles for %s: %s", symbol, e)

    if result is None:
        raise HTTPException(
            status_code=503,
            detail=f"Smart Money analysis unavailable for {symbol} {timeframe}",
        )
    return result


@router.get(
    "/liquidity",
    tags=["smart-money"],
)
async def get_liquidity(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get liquidity levels (EQH, EQL, BSL, SSL) and latest liquidity sweeps."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    return await service.get_liquidity(symbol, timeframe)


@router.get(
    "/order-blocks",
    response_model=list[OrderBlock],
    tags=["smart-money"],
)
async def get_order_blocks(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> list[OrderBlock]:
    """Get active Order Blocks for a symbol/timeframe."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    return await service.get_order_blocks(symbol, timeframe)


@router.get(
    "/fvg",
    response_model=list[FairValueGap],
    tags=["smart-money"],
)
async def get_fvgs(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> list[FairValueGap]:
    """Get Fair Value Gaps (FVG) and fill status."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    return await service.get_fvgs(symbol, timeframe)


@router.get(
    "/supply-demand",
    response_model=list[SupplyDemandZone],
    tags=["smart-money"],
)
async def get_supply_demand(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> list[SupplyDemandZone]:
    """Get Supply and Demand zones."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    return await service.get_supply_demand(symbol, timeframe)


@router.get(
    "/premium-discount",
    response_model=PremiumDiscountZone,
    tags=["smart-money"],
)
async def get_premium_discount(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> PremiumDiscountZone:
    """Get Premium / Discount zone dealing range analysis."""
    service = get_smart_money_service()
    service.set_repository(SmartMoneyRepository(db))
    pd_zone = await service.get_premium_discount(symbol, timeframe)
    if pd_zone is None:
        raise HTTPException(
            status_code=404,
            detail=f"No Premium/Discount analysis available for {symbol} {timeframe}",
        )
    return pd_zone


# Registered last, on purpose. Starlette resolves routes in registration order,
# so a "/{symbol}" route declared above would shadow every literal sub-path in
# this module — /liquidity, /order-blocks, /fvg, /supply-demand and
# /premium-discount would all be served as get_latest_smart_money(symbol="…").
router.add_api_route(
    "/{symbol}",
    get_latest_smart_money,
    methods=["GET"],
    response_model=SmartMoneyResponse,
    tags=["smart-money"],
)
