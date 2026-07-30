"""XM MT5 Broker Adapter REST API (Phase 21).

Endpoints expose broker status, account info, symbols, orders, positions,
health metrics, and manual resync. Credentials NEVER returned by any API.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.broker.contracts.broker import (
    BrokerAccountInfo,
    BrokerHealth,
    BrokerMetrics,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerPosition,
    BrokerSymbol,
)
from app.broker.service import BrokerService, get_broker_service
from app.core.security import require_permissions

router = APIRouter()

_broker_service: BrokerService | None = None


def set_broker_service(svc: BrokerService) -> None:
    global _broker_service
    _broker_service = svc


def _svc() -> BrokerService:
    svc = _broker_service or get_broker_service()
    return svc


@router.get("/status")
async def broker_status(
    svc: BrokerService = Depends(_svc),
) -> dict:
    """Get broker connection status (no credentials)."""
    health = svc.get_health()
    return {
        "state": health.state.value if hasattr(health.state, "value") else str(health.state),
        "uptime_seconds": health.uptime_seconds,
        "reconnect_count": health.reconnect_count,
        "symbols_available": health.symbols_available,
        "last_error": health.last_error,
    }


@router.get("/account")
async def broker_account(
    svc: BrokerService = Depends(_svc),
) -> BrokerAccountInfo | dict:
    """Get demo account info (password NEVER exposed)."""
    acct = await svc.get_account()
    if not acct:
        return {"error": "Not connected", "login": 0, "balance": 0, "equity": 0}
    return acct


@router.get("/symbols")
async def broker_symbols(
    svc: BrokerService = Depends(_svc),
) -> list[BrokerSymbol]:
    """Get available trading symbols."""
    return await svc.get_symbols()


@router.get("/positions")
async def broker_positions(
    svc: BrokerService = Depends(_svc),
) -> list[BrokerPosition]:
    """Get open positions from broker."""
    return await svc.get_positions()


@router.get("/metrics")
async def broker_metrics(
    svc: BrokerService = Depends(_svc),
) -> BrokerMetrics:
    """Get broker performance metrics."""
    return svc.get_metrics()


@router.get("/health")
async def broker_health(
    svc: BrokerService = Depends(_svc),
) -> BrokerHealth:
    """Get detailed broker health status."""
    return svc.get_health()


@router.post("/reconnect")
async def broker_reconnect(
    svc: BrokerService = Depends(_svc),
    _: object = Depends(require_permissions("manage:broker")),
) -> dict:
    """Force broker reconnection."""
    await svc.disconnect()
    success = await svc.connect()
    return {"status": "reconnected" if success else "failed"}


@router.post("/resync")
async def broker_resync(
    svc: BrokerService = Depends(_svc),
    _: object = Depends(require_permissions("manage:broker")),
) -> dict:
    """Full position, account, and symbol resync."""
    result = await svc.resync()
    return {"status": "ok", **result}


@router.get("/tick/{symbol}")
async def get_tick(
    symbol: str,
    svc: BrokerService = Depends(_svc),
) -> dict:
    """Get latest tick for a symbol from the broker."""
    tick = await svc.get_tick(symbol)
    if not tick:
        return {"symbol": symbol, "error": "No tick data"}
    return tick.model_dump() if hasattr(tick, "model_dump") else {
        "symbol": tick.symbol, "bid": tick.bid, "ask": tick.ask,
        "last": tick.last, "volume": tick.volume,
        "timestamp": tick.timestamp.isoformat(),
    }


@router.get("/candles/{symbol}")
async def get_candles(
    symbol: str,
    timeframe: int = Query(15, description="Timeframe in minutes (1,5,15,30,60,240,1440)"),
    count: int = Query(100, ge=1, le=500),
    svc: BrokerService = Depends(_svc),
) -> list[dict]:
    """Get historical candles from the broker."""
    return await svc.get_candles(symbol, timeframe, count)


@router.post("/orders")
async def place_order(
    request: BrokerOrderRequest,
    svc: BrokerService = Depends(_svc),
    _: object = Depends(require_permissions("execute:orders")),
) -> BrokerOrderResult:
    """Place a trade order via broker."""
    return await svc.place_order(request)


@router.delete("/orders/{ticket}")
async def cancel_order(
    ticket: int,
    svc: BrokerService = Depends(_svc),
    _: object = Depends(require_permissions("cancel:orders")),
) -> dict:
    """Cancel a pending order."""
    success = await svc.cancel_order(ticket)
    return {"ticket": ticket, "cancelled": success}
