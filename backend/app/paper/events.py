"""Paper Trading Domain Event Handlers.

Subscribes to strategy, risk, and market data events (STRATEGY_CREATED, TRADE_APPROVED, CANDLE_CLOSED)
and executes paper trades against live market data.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem
from app.paper.service import PaperTradingService

logger = logging.getLogger(__name__)


def register_paper_event_handlers(
    event_bus: EventBus, paper_service: PaperTradingService
) -> None:
    """Subscribe event handlers for paper trading execution."""

    async def _on_strategy_or_risk_approved(event: Event) -> None:
        try:
            payload = event.payload or {}
            strategy_id = payload.get("strategy_id")
            if not strategy_id:
                return

            strategy = StrategyItem(
                strategy_id=strategy_id,
                decision_id=payload.get("decision_id", "dec-paper"),
                symbol=payload.get("symbol", "EURUSD"),
                timeframe=payload.get("timeframe", "M15"),
                direction=payload.get("direction", "Bullish"),
                type=payload.get("type", "LimitEntry"),
                score=float(payload.get("score", 85.0)),
                entry=float(payload.get("entry", 1.1000)),
                stop_loss=float(payload.get("stop_loss", 1.0950)),
                take_profit=[float(tp) for tp in payload.get("take_profit", [1.1100])],
                position_sizing=PositionSizingConfig(),
                reason=f"Event triggered paper order for strategy {strategy_id}",
            )

            await paper_service.submit_strategy_order(strategy=strategy)
        except Exception as err:
            logger.exception("Failed to process event in paper trading handler: %s", err)

    async def _on_candle_closed(event: Event) -> None:
        try:
            payload = event.payload or {}
            symbol = payload.get("symbol", "EURUSD")
            close_price = float(payload.get("close", 1.1000))
            high_price = float(payload.get("high", close_price + 0.0005))
            low_price = float(payload.get("low", close_price - 0.0005))

            bid = close_price - 0.0001
            ask = close_price + 0.0001

            await paper_service.process_tick(symbol=symbol, current_bid=bid, current_ask=ask)
        except Exception as err:
            logger.exception("Failed to process CANDLE_CLOSED in paper trading handler: %s", err)

    event_bus.subscribe(DomainEventType.STRATEGY_CREATED, _on_strategy_or_risk_approved)
    event_bus.subscribe(DomainEventType.TRADE_APPROVED, _on_strategy_or_risk_approved)
    event_bus.subscribe(DomainEventType.NEW_CANDLE, _on_candle_closed)
