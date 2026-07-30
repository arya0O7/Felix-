"""Strategy Service — Facade for Phase 10 Strategy Engine.

Unifies StrategyEngine, StrategyRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.strategy import StrategyItem, StrategyLifecycleStatus
from app.strategy.engine import StrategyEngine
from app.strategy.repository import StrategyRepository

logger = logging.getLogger(__name__)


class StrategyService:
    """Service facade managing execution strategy lifecycle and persistence."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = StrategyEngine(event_bus=event_bus)
        self.repository = StrategyRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def generate_strategies_for_candidate(
        self,
        candidate: TradeCandidate,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
        current_price: float | None = None,
    ) -> list[StrategyItem]:
        """Generate, rank, and store strategies for a trade candidate."""
        plans = self.engine.generate_strategies(
            candidate=candidate,
            market_context=market_context,
            scenarios=scenarios,
            evidence=evidence,
            current_price=current_price,
        )

        for plan in plans:
            await self.repository.save_strategy(plan)
            await self.repository.record_lifecycle_event(
                strategy_id=plan.strategy_id,
                status_from=None,
                status_to=str(plan.status),
                reason=plan.reason,
            )

        return plans

    async def get_strategy(self, strategy_id: str) -> StrategyItem | None:
        """Fetch strategy by ID."""
        strategy = self.engine.get_active_strategy(strategy_id)
        if strategy:
            return strategy
        return await self.repository.get_strategy(strategy_id)

    async def list_strategies(
        self,
        symbol: str | None = None,
        timeframe: str | None = None,
        status: str | None = None,
        strategy_type: str | None = None,
        limit: int = 100,
    ) -> list[StrategyItem]:
        """List strategies with filtering."""
        return await self.repository.list_strategies(
            symbol=symbol,
            timeframe=timeframe,
            status=status,
            strategy_type=strategy_type,
            limit=limit,
        )

    async def list_active_strategies(self) -> list[StrategyItem]:
        """List active/pending strategies."""
        memory_active = self.engine.list_active_strategies()
        if memory_active:
            return memory_active
        return await self.repository.list_strategies(status=StrategyLifecycleStatus.ACTIVE)

    async def update_strategy_status(
        self, strategy_id: str, new_status: StrategyLifecycleStatus | str, reason: str | None = None
    ) -> StrategyItem | None:
        """Update strategy status."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        old_status = str(strategy.status)
        updated = self.engine.update_strategy_status(strategy_id, new_status, reason)
        if not updated:
            # Fallback if not in engine memory
            updated = self.engine.lifecycle_manager.transition(strategy, new_status, reason)

        await self.repository.save_strategy(updated)
        await self.repository.record_lifecycle_event(
            strategy_id=strategy_id,
            status_from=old_status,
            status_to=str(new_status),
            reason=reason,
        )

        return updated
