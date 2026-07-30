"""WebSocket endpoint for live market data streaming."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.broker.service import get_broker_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/market/{symbol}")
async def market_stream(websocket: WebSocket, symbol: str) -> None:
    """Stream live tick data for a symbol via WebSocket."""
    await websocket.accept()
    logger.info("Client connected for %s stream", symbol)

    try:
        svc = get_broker_service()
        while True:
            try:
                tick = await svc.get_tick(symbol)
                if tick:
                    data = tick.model_dump() if hasattr(tick, "model_dump") else {
                        "symbol": symbol, "bid": tick.bid, "ask": tick.ask,
                        "last": tick.last, "volume": tick.volume,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    await websocket.send_text(json.dumps(data))
            except Exception as e:
                logger.debug("Tick fetch error: %s", e)
                await websocket.send_text(json.dumps({
                    "symbol": symbol, "error": "tick unavailable",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }))
            await asyncio.sleep(0.5)  # 500ms tick rate
    except WebSocketDisconnect:
        logger.info("Client disconnected from %s stream", symbol)
    except Exception as e:
        logger.warning("Stream error for %s: %s", symbol, e)
        await websocket.close()
