"""Digital Twin Domain Event Handlers.

Subscribes to strategy events (STRATEGY_CREATED) and automatically runs Digital Twin stress testing.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem
from app.digital_twin.service import DigitalTwinService

logger = logging.getLogger(__name__)


def register_digital_twin_event_handlers(
    event_bus: EventBus, digital_twin_service: DigitalTwinService
) -> None:
    """Subscribe event handlers for Digital Twin triggers."""

    async def _on_strategy_created(event: Event) -> None:
        try:
            payload = event.payload or {}
            strategy_id = payload.get("strategy_id")
            if not strategy_id:
                return

            strategy = StrategyItem(
                strategy_id=strategy_id,
                symbol=payload.get("symbol", "EURUSD"),
                timeframe=payload.get("timeframe", "M15"),
                direction=payload.get("direction", "Bullish"),
                type=payload.get("type", "LimitEntry"),
                score=float(payload.get("score", 80.0)),
                entry=float(payload.get("entry", 1.1000)),
                stop_loss=float(payload.get("stop_loss", 1.0950)),
                take_profit=[float(tp) for tp in payload.get("take_profit", [1.1100])],
                position_sizing=PositionSizingConfig(),
                reason=f"Event triggered strategy twin test for {strategy_id}",
            )

            await digital_twin_service.run_twin_simulation_for_strategy(strategy=strategy)
        except Exception as err:
            logger.exception("Failed to process STRATEGY_CREATED event in Digital Twin handler: %s", err)

    event_bus.subscribe(DomainEventType.STRATEGY_CREATED, _on_strategy_created)
