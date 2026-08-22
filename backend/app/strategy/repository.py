"""Strategy Repository.

Database persistence layer for strategy definitions and lifecycle audit events.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.strategy import StrategyLifecycleEventModel, StrategyModel
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyScoreBreakdown,
)

logger = logging.getLogger(__name__)


class StrategyRepository:
    """Async database repository for strategies."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_strategies: dict[str, StrategyItem] = {}
        self._memory_events: list[dict[str, Any]] = []

    async def save_strategy(self, strategy: StrategyItem) -> StrategyItem:
        """Persist or update a strategy object."""
        self._memory_strategies[strategy.strategy_id] = strategy

        if self.session:
            try:
                stmt = select(StrategyModel).where(StrategyModel.strategy_id == strategy.strategy_id)
                res = await self.session.execute(stmt)
                existing = res.scalar_one_or_none()

                breakdown_dict = (
                    strategy.score_breakdown.model_dump() if strategy.score_breakdown else None
                )

                if existing:
                    existing.status = str(strategy.status)
                    existing.score = strategy.score
                    existing.entry_price = strategy.entry
                    existing.stop_loss = strategy.stop_loss
                    existing.take_profit_json = strategy.take_profit
                    existing.position_sizing_json = strategy.position_sizing.model_dump()
                    existing.execution_rules_json = strategy.execution_rules
                    existing.score_breakdown_json = breakdown_dict
                    existing.reason = strategy.reason
                    existing.updated_at = clock.now()
                else:
                    db_model = StrategyModel(
                        strategy_id=strategy.strategy_id,
                        candidate_id=strategy.candidate_id,
                        decision_id=strategy.decision_id,
                        symbol=strategy.symbol,
                        timeframe=strategy.timeframe,
                        direction=strategy.direction,
                        strategy_type=str(strategy.type),
                        status=str(strategy.status),
                        score=strategy.score,
                        entry_price=strategy.entry,
                        stop_loss=strategy.stop_loss,
                        take_profit_json=strategy.take_profit,
                        position_sizing_json=strategy.position_sizing.model_dump(),
                        execution_rules_json=strategy.execution_rules,
                        score_breakdown_json=breakdown_dict,
                        reason=strategy.reason,
                        expected_duration_hours=strategy.expected_duration_hours,
                        created_at=strategy.created_at,
                        updated_at=strategy.updated_at,
                    )
                    self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to persist strategy in DB (memory fallback): %s", err)

        return strategy

    async def get_strategy(self, strategy_id: str) -> StrategyItem | None:
        """Fetch a strategy by ID."""
        if strategy_id in self._memory_strategies:
            return self._memory_strategies[strategy_id]

        if self.session:
            try:
                stmt = select(StrategyModel).where(StrategyModel.strategy_id == strategy_id)
                res = await self.session.execute(stmt)
                m = res.scalar_one_or_none()
                if m:
                    return self._model_to_contract(m)
            except Exception as err:
                logger.warning("Failed to fetch strategy from DB (memory fallback): %s", err)

        return None

    async def list_strategies(
        self,
        symbol: str | None = None,
        timeframe: str | None = None,
        status: str | None = None,
        strategy_type: str | None = None,
        limit: int = 100,
    ) -> list[StrategyItem]:
        """List strategies with optional filtering."""
        results = list(self._memory_strategies.values())

        status_str = status.value if hasattr(status, "value") else (str(status) if status else None)
        type_str = strategy_type.value if hasattr(strategy_type, "value") else (str(strategy_type) if strategy_type else None)

        if symbol:
            results = [s for s in results if s.symbol == symbol]
        if timeframe:
            results = [s for s in results if s.timeframe == timeframe]
        if status_str:
            results = [
                s for s in results
                if (s.status.value if hasattr(s.status, "value") else str(s.status)) == status_str
            ]
        if type_str:
            results = [
                s for s in results
                if (s.type.value if hasattr(s.type, "value") else str(s.type)) == type_str
            ]

        if self.session:
            try:
                stmt = select(StrategyModel)
                if symbol:
                    stmt = stmt.where(StrategyModel.symbol == symbol)
                if timeframe:
                    stmt = stmt.where(StrategyModel.timeframe == timeframe)
                if status_str:
                    stmt = stmt.where(StrategyModel.status == status_str)
                if type_str:
                    stmt = stmt.where(StrategyModel.strategy_type == type_str)
                    stmt = stmt.where(StrategyModel.strategy_type == strategy_type)

                stmt = stmt.order_by(StrategyModel.created_at.desc()).limit(limit)
                res = await self.session.execute(stmt)

                for m in res.scalars().all():
                    if m.strategy_id not in self._memory_strategies:
                        results.append(self._model_to_contract(m))
            except Exception as err:
                logger.warning("DB list_strategies query failed (memory fallback): %s", err)

        return results[:limit]

    async def record_lifecycle_event(
        self,
        strategy_id: str,
        status_from: str | None,
        status_to: str,
        reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Audit record for strategy state transition."""
        event_dict = {
            "event_id": str(uuid.uuid4()),
            "strategy_id": strategy_id,
            "status_from": status_from,
            "status_to": status_to,
            "reason": reason,
            "details": details or {},
            "timestamp": clock.now(),
        }
        self._memory_events.append(event_dict)

        if self.session:
            try:
                db_model = StrategyLifecycleEventModel(
                    event_id=event_dict["event_id"],
                    strategy_id=strategy_id,
                    status_from=status_from,
                    status_to=status_to,
                    reason=reason,
                    details_json=details or {},
                    timestamp=event_dict["timestamp"],
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to store strategy lifecycle event in DB: %s", err)

    @staticmethod
    def _model_to_contract(m: StrategyModel) -> StrategyItem:
        ps = PositionSizingConfig(**m.position_sizing_json) if m.position_sizing_json else PositionSizingConfig()
        breakdown = StrategyScoreBreakdown(**m.score_breakdown_json) if m.score_breakdown_json else None

        return StrategyItem(
            strategy_id=m.strategy_id,
            candidate_id=m.candidate_id,
            decision_id=m.decision_id,
            symbol=m.symbol,
            timeframe=m.timeframe,
            direction=m.direction,
            type=m.strategy_type,
            score=m.score,
            score_breakdown=breakdown,
            status=m.status,
            entry=m.entry_price,
            stop_loss=m.stop_loss,
            take_profit=m.take_profit_json or [],
            position_sizing=ps,
            expected_duration_hours=m.expected_duration_hours,
            execution_rules=m.execution_rules_json or [],
            reason=m.reason,
            created_at=m.created_at,
            updated_at=m.updated_at,
        )
