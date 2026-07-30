"""Strategy Engine Core.

Orchestrates strategy generation across all 8 planners, objective evaluation,
ranking, top strategy selection, lifecycle tracking, and domain event publishing.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.strategy import StrategyItem, StrategyLifecycleStatus
from app.strategy.evaluator import StrategyEvaluator
from app.strategy.lifecycle import StrategyLifecycleManager
from app.strategy.planners import (
    BaseStrategyPlanner,
    ConfirmationEntryPlanner,
    LimitEntryPlanner,
    MarketEntryPlanner,
    ScaleInPlanner,
    ScaleOutPlanner,
    StopEntryPlanner,
    TimeBasedEntryPlanner,
    VolatilityBasedEntryPlanner,
)

logger = logging.getLogger(__name__)


class StrategyEngine:
    """Central engine generating, scoring, ranking, and managing execution strategies."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.evaluator = StrategyEvaluator()
        self.lifecycle_manager = StrategyLifecycleManager()

        self.planners: list[BaseStrategyPlanner] = [
            LimitEntryPlanner(),
            ConfirmationEntryPlanner(),
            ScaleOutPlanner(),
            ScaleInPlanner(),
            MarketEntryPlanner(),
            StopEntryPlanner(),
            VolatilityBasedEntryPlanner(),
            TimeBasedEntryPlanner(),
        ]

        self._active_strategies: dict[str, StrategyItem] = {}

    def generate_strategies(
        self,
        candidate: TradeCandidate,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
        current_price: float | None = None,
    ) -> list[StrategyItem]:
        """Generate, evaluate, and rank execution strategies for a trade candidate."""
        price = current_price or candidate.entry_zone_price if hasattr(candidate, "entry_zone_price") else None
        if price is None and candidate.invalidation_price and candidate.target_price:
            price = round((candidate.invalidation_price + candidate.target_price) / 2.0, 5)
        if price is None:
            price = 100.0  # Fallback default price for prototype evaluation

        candidate_plans: list[StrategyItem] = []

        # 1. Generate candidate strategy plans from all planners
        for planner in self.planners:
            try:
                plan = planner.plan(
                    candidate=candidate,
                    market_context=market_context,
                    scenarios=scenarios,
                    evidence=evidence,
                    current_price=price,
                )
                if plan:
                    # 2. Score each plan with StrategyEvaluator
                    evaluated_plan = self.evaluator.evaluate_strategy(
                        strategy=plan,
                        market_context=market_context,
                        scenarios=scenarios,
                        evidence=evidence,
                    )
                    candidate_plans.append(evaluated_plan)
            except Exception as e:
                logger.warning("Error running strategy planner %s: %s", planner.planner_name, e)

        if not candidate_plans:
            logger.warning("No strategy plans generated for candidate %s", candidate.candidate_id)
            return []

        # 3. Rank strategies by total score descending
        candidate_plans.sort(key=lambda s: s.score, reverse=True)

        # 4. Activate top-ranked strategy
        top_strategy = candidate_plans[0]
        activated_top = self.lifecycle_manager.transition(
            top_strategy,
            StrategyLifecycleStatus.ACTIVE,
            reason="Selected as top-ranked strategy plan.",
        )
        candidate_plans[0] = activated_top

        # Store in active cache
        self._active_strategies[activated_top.strategy_id] = activated_top

        # 5. Publish STRATEGY_CREATED event
        if self.event_bus:
            event = Event(
                event_type=DomainEventType.STRATEGY_CREATED,
                payload={
                    "strategy_id": activated_top.strategy_id,
                    "candidate_id": activated_top.candidate_id,
                    "symbol": activated_top.symbol,
                    "timeframe": activated_top.timeframe,
                    "type": str(activated_top.type),
                    "score": activated_top.score,
                    "entry": activated_top.entry,
                    "stop_loss": activated_top.stop_loss,
                    "take_profit": activated_top.take_profit,
                },
            )
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.event_bus.publish(event))
            except RuntimeError:
                pass

        logger.info(
            "Generated and ranked %d strategies for %s (Top: %s, Score: %.1f)",
            len(candidate_plans),
            candidate.symbol,
            activated_top.type,
            activated_top.score,
        )

        return candidate_plans

    def get_active_strategy(self, strategy_id: str) -> StrategyItem | None:
        """Fetch active strategy from in-memory cache."""
        return self._active_strategies.get(strategy_id)

    def list_active_strategies(self) -> list[StrategyItem]:
        """List all currently active strategies."""
        return list(self._active_strategies.values())

    def update_strategy_status(
        self, strategy_id: str, new_status: StrategyLifecycleStatus | str, reason: str | None = None
    ) -> StrategyItem | None:
        """Update lifecycle status of an active strategy."""
        strategy = self._active_strategies.get(strategy_id)
        if not strategy:
            return None

        updated = self.lifecycle_manager.transition(strategy, new_status, reason)
        self._active_strategies[strategy_id] = updated

        if self.event_bus:
            event_type = DomainEventType.STRATEGY_UPDATED
            if str(new_status) == StrategyLifecycleStatus.CANCELLED:
                event_type = DomainEventType.STRATEGY_CANCELLED
            elif str(new_status) == StrategyLifecycleStatus.COMPLETED:
                event_type = DomainEventType.STRATEGY_COMPLETED

            event = Event(
                event_type=event_type,
                payload={
                    "strategy_id": strategy_id,
                    "symbol": updated.symbol,
                    "status": str(new_status),
                    "reason": reason,
                },
            )
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.event_bus.publish(event))
            except RuntimeError:
                pass

        return updated
