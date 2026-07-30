"""Real-time market data API — live prices from free providers."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

logger = logging.getLogger(__name__)
router = APIRouter()

# Try to import realtime provider
try:
    from app.market_data.providers.realtime import get_realtime_provider
    HAS_REALTIME = True
except ImportError:
    HAS_REALTIME = False


@router.get("/quote/{symbol}")
async def get_quote(symbol: str) -> dict:
    """Get latest quote from free data provider (Twelve Data / Yahoo Finance)."""
    if not HAS_REALTIME:
        return {"error": "Real-time provider not available"}
    provider = get_realtime_provider()
    quote = await provider.get_quote(symbol)
    if not quote:
        return {"symbol": symbol, "error": "No data available"}

    try:
        from app.api.v1.endpoints.audit import get_audit_service
        from app.shared.contracts.audit import TimelineEvent
        from datetime import datetime, timezone
        import time

        # Throttle market tick logging to at most once per 20 seconds per symbol to keep timeline balanced
        now_ts = time.time()
        last_log_key = f"_last_tick_log_{symbol}"
        last_logged = getattr(get_quote, last_log_key, 0)
        if now_ts - last_logged > 20:
            setattr(get_quote, last_log_key, now_ts)
            audit_service = get_audit_service()
            price = quote.get("price") or quote.get("bid") or quote.get("ask") or "N/A"
            change = quote.get("change_percent") or 0.0
            await audit_service.repository.record_timeline_event(
                TimelineEvent(
                    engine="MARKET",
                    event_type="TICK_INGESTED",
                    timestamp=datetime.now(timezone.utc),
                    duration_ms=1.5,
                    output_references={
                        "description": f"{symbol} Tick ${price} ({change:+.2f}%)"
                    }
                )
            )
    except Exception as e:
        logger.debug("Failed to record timeline tick: %s", e)

    return quote


@router.get("/history/{symbol}")
async def get_history(
    symbol: str,
    timeframe: str = Query("15min", description="1min, 5min, 15min, 1h, 1d"),
    count: int = Query(200, ge=1, le=500),
) -> list[dict]:
    """Get historical candles from free data provider."""
    if not HAS_REALTIME:
        return []
    provider = get_realtime_provider()
    return await provider.get_historical(symbol, timeframe, count)


@router.websocket("/ws/live/{symbol}")
async def live_stream(websocket: WebSocket, symbol: str) -> None:
    """WebSocket: stream real-time ticks for a symbol."""
    await websocket.accept()
    logger.info("Live stream connected for %s", symbol)

    if not HAS_REALTIME:
        await websocket.send_text(json.dumps({"error": "Provider unavailable"}))
        await websocket.close()
        return

    provider = get_realtime_provider()
    try:
        while True:
            quote = await provider.get_quote(symbol)
            if quote:
                await websocket.send_text(json.dumps(quote))
            else:
                await websocket.send_text(json.dumps({
                    "symbol": symbol,
                    "error": "No data",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        logger.info("Live stream disconnected for %s", symbol)
    except Exception as e:
        logger.warning("Live stream error: %s", e)


@router.get("/symbols")
async def list_symbols() -> list[dict]:
    """List available symbols from the provider."""
    symbols = [
        {"symbol": "EUR/USD", "name": "Euro / US Dollar", "category": "forex_major"},
        {"symbol": "GBP/USD", "name": "British Pound / US Dollar", "category": "forex_major"},
        {"symbol": "USD/JPY", "name": "US Dollar / Japanese Yen", "category": "forex_major"},
        {"symbol": "AUD/USD", "name": "Australian Dollar / US Dollar", "category": "forex_major"},
        {"symbol": "USD/CAD", "name": "US Dollar / Canadian Dollar", "category": "forex_major"},
        {"symbol": "NZD/USD", "name": "New Zealand Dollar / US Dollar", "category": "forex_major"},
        {"symbol": "EUR/GBP", "name": "Euro / British Pound", "category": "forex_cross"},
        {"symbol": "XAU/USD", "name": "Gold / US Dollar", "category": "commodity"},
        {"symbol": "BTC/USD", "name": "Bitcoin / US Dollar", "category": "crypto"},
    ]
    return symbols
