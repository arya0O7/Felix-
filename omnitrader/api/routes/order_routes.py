"""
Order API routes — submit, list, and manage paper orders.

Paper mode only. Live mode requires additional authorization.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction, OrderType
from omnitrader.events.bus import get_event_bus
from omnitrader.events.schemas import EventEnvelope
from omnitrader.schemas.models import PaperOrder, PaperOrderStatus
from omnitrader.core.types import EventType

log = get_logger(__name__, component="api.orders")

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("/")
def list_orders(
    limit: int = Query(50, le=200),
    status: Optional[str] = None,
    ticker: Optional[str] = None,
) -> Dict[str, Any]:
    """List orders, optionally filtered by status or ticker."""
    from omnitrader.execution.paper_trader import PaperTrader

    try:
        trader = PaperTrader()
        all_orders = trader.get_trade_history()

        if status:
            all_orders = [o for o in all_orders if o.get("status", "").upper() == status.upper()]
        if ticker:
            all_orders = [o for o in all_orders if o.get("ticker", "").upper() == ticker.upper()]

        return {
            "total": len(all_orders),
            "orders": all_orders[-limit:],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/")
def submit_order(order_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Submit a paper order.

    Required fields:
      - ticker: str
      - direction: BUY | SELL
      - quantity: int
      - price: float (optional, default = market)
      - order_type: MARKET | LIMIT (optional, default = MARKET)

    Returns the created PaperOrder.
    """
    from omnitrader.execution.paper_trader import PaperTrader
    from omnitrader.core.orchestrator import Orchestrator
    from omnitrader.schemas.models import TradeDecision

    ticker = order_data.get("ticker", "").upper()
    direction = Direction(order_data.get("direction", "BUY").upper())
    quantity = int(order_data.get("quantity", 0))
    price = float(order_data.get("price", 0.0))

    if not ticker or quantity <= 0:
        raise HTTPException(status_code=400, detail="Invalid ticker or quantity")

    if direction == Direction.HOLD:
        raise HTTPException(status_code=400, detail="Cannot place HOLD order")

    try:
        trader = PaperTrader()
        orchestrator = Orchestrator(portfolio=trader.portfolio)

        # Get current price
        snapshot = orchestrator.data_hub.get_snapshot(ticker)
        current_price = price if price > 0 else snapshot.current_price

        decision = TradeDecision(
            ticker=ticker,
            direction=direction,
            confidence=1.0,
            quantity=quantity,
            entry_price=current_price,
            order_type=OrderType(order_data.get("order_type", "MARKET").upper()),
        )

        order = trader.execute(decision, current_price)

        if not order:
            raise HTTPException(status_code=400, detail="Order execution failed")

        # Emit event
        bus = get_event_bus()
        bus.publish(
            EventEnvelope(
                event_type=EventType.ORDER_SUBMITTED,
                producer="api.orders",
                payload=order.model_dump(mode="json"),
                aggregate_id=ticker,
            )
        )

        return {
            "status": "submitted",
            "order": order.model_dump(mode="json"),
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
