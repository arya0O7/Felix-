"""Execution Domain Event Handlers.

Subscribes to EXECUTION_PLAN_APPROVED events and routes execution plans through the Execution Engine.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.execution.service import ExecutionService
from app.shared.contracts.events import DomainEventType

logger = logging.getLogger(__name__)


def register_execution_event_handlers(
    event_bus: EventBus, execution_service: ExecutionService
) -> None:
    """Subscribe event handlers for broker execution."""

    async def _on_execution_plan_approved(event: Event) -> None:
        try:
            payload = event.payload or {}
            strategy_id = payload.get("strategy_id", "strat-exec-1")
            decision_id = payload.get("decision_id", "dec-exec-1")
            symbol = payload.get("symbol", "EURUSD")
            side = payload.get("side", "Long")
            order_type = payload.get("order_type", "Market")
            requested_price = float(payload.get("requested_price", 1.1000))
            quantity_lots = float(payload.get("quantity_lots", 1.0))
            stop_loss = float(payload["stop_loss"]) if payload.get("stop_loss") else None
            take_profit = float(payload["take_profit"]) if payload.get("take_profit") else None
            idempotency_key = payload.get("idempotency_key")

            await execution_service.execute_plan(
                strategy_id=strategy_id,
                decision_id=decision_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                requested_price=requested_price,
                quantity_lots=quantity_lots,
                stop_loss=stop_loss,
                take_profit=take_profit,
                idempotency_key=idempotency_key,
            )
        except Exception as err:
            logger.exception("Failed to execute plan in event handler: %s", err)

    event_bus.subscribe(DomainEventType.EXECUTION_PLAN_APPROVED, _on_execution_plan_approved)
