"""Strategy Domain Event Handlers.

Subscribes to decision and risk events (TRADE_APPROVED, TRADE_CANDIDATE_CREATED)
and triggers StrategyEngine generation.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.events import DomainEventType
from app.strategy.service import StrategyService

logger = logging.getLogger(__name__)


def register_strategy_event_handlers(
    event_bus: EventBus, strategy_service: StrategyService
) -> None:
    """Subscribe event handlers for strategy engine triggers."""

    async def _on_trade_candidate(event: Event) -> None:
        try:
            payload = event.payload or {}
            candidate_dict = payload.get("candidate") or payload
            if isinstance(candidate_dict, dict) and "symbol" in candidate_dict:
                tc = TradeCandidate(
                    candidate_id=candidate_dict.get("candidate_id") or candidate_dict.get("id", "c1"),
                    symbol=candidate_dict["symbol"],
                    timeframe=candidate_dict.get("timeframe", "M15"),
                    direction=candidate_dict.get("direction", "Bullish"),
                    scenario_title=candidate_dict.get("scenario_title", "Bullish Momentum"),
                    entry_zone=candidate_dict.get("entry_zone", "OrderBlock"),
                    invalidation_price=candidate_dict.get("invalidation_price"),
                    target_price=candidate_dict.get("target_price"),
                )

                await strategy_service.generate_strategies_for_candidate(candidate=tc)
        except Exception as err:
            logger.exception("Failed to process event in strategy handler: %s", err)

    event_bus.subscribe(DomainEventType.TRADE_CANDIDATE_CREATED, _on_trade_candidate)
    event_bus.subscribe(DomainEventType.TRADE_APPROVED, _on_trade_candidate)
