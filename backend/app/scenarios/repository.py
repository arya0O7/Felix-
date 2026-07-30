"""Scenario Repository — Persistence & Query Layer.

Handles database storage and retrieval of scenarios, lifecycle timeline logs,
and conflict resolutions.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scenario import (
    ScenarioConflictModel,
    ScenarioModel,
    ScenarioTimelineModel,
)
from app.shared.contracts.scenario import ScenarioConflict, ScenarioItem

logger = logging.getLogger(__name__)


class ScenarioRepository:
    """Async database repository for Scenario data."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_scenarios(self, scenarios: list[ScenarioItem]) -> int:
        """Persist or update scenario models."""
        count = 0
        for sc in scenarios:
            stmt = select(ScenarioModel).where(ScenarioModel.id == sc.id)
            res = await self.session.execute(stmt)
            existing = res.scalar_one_or_none()

            if existing:
                existing.status = sc.status
                existing.probability = sc.probability
                existing.confidence = sc.confidence
                existing.supporting_evidence = sc.supporting_evidence
            else:
                model = ScenarioModel(
                    id=sc.id,
                    symbol=sc.symbol,
                    timeframe=sc.timeframe,
                    title=sc.title,
                    type=sc.type,
                    status=sc.status,
                    probability=sc.probability,
                    confidence=sc.confidence,
                    expected_move_percent=sc.expected_move_percent,
                    expected_duration=sc.expected_duration,
                    trigger_conditions=sc.trigger_conditions,
                    invalidation_conditions=sc.invalidation_conditions,
                    supporting_evidence=sc.supporting_evidence,
                    risk_level=sc.risk_level,
                    timestamp=sc.timestamp,
                )
                self.session.add(model)
            count += 1

        await self.session.commit()
        return count

    async def save_timeline_entry(
        self,
        scenario_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        new_status: str,
        new_probability: float,
        reason: str,
        old_status: str | None = None,
        old_probability: float | None = None,
        timestamp=None,
    ) -> None:
        """Persist scenario timeline entry."""
        model = ScenarioTimelineModel(
            scenario_id=scenario_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            old_probability=old_probability,
            new_probability=new_probability,
            reason=reason,
            timestamp=timestamp,
        )
        self.session.add(model)
        await self.session.commit()

    async def save_conflict(self, conflict: ScenarioConflict) -> None:
        """Persist conflict resolution model."""
        model = ScenarioConflictModel(
            symbol=conflict.symbol,
            timeframe=conflict.timeframe,
            preferred_scenario_id=conflict.preferred_scenario_id,
            competing_scenario_id=conflict.competing_scenario_id,
            conflict_type=conflict.conflict_type,
            preference_rationale=conflict.preference_rationale,
            timestamp=conflict.timestamp,
        )
        self.session.add(model)
        await self.session.commit()

    async def get_active_scenarios(
        self, symbol: str, timeframe: str
    ) -> list[ScenarioItem]:
        """Fetch active scenario items."""
        stmt = (
            select(ScenarioModel)
            .where(
                ScenarioModel.symbol == symbol,
                ScenarioModel.timeframe == timeframe,
                ScenarioModel.status.in_(["Active", "Created"]),
            )
            .order_by(ScenarioModel.probability.desc())
        )
        res = await self.session.execute(stmt)
        rows = res.scalars().all()
        return [
            ScenarioItem(
                id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                title=r.title,
                type=r.type,
                status=r.status,
                probability=r.probability,
                confidence=r.confidence,
                expected_move_percent=r.expected_move_percent,
                expected_duration=r.expected_duration,
                trigger_conditions=r.trigger_conditions,
                invalidation_conditions=r.invalidation_conditions,
                supporting_evidence=r.supporting_evidence,
                risk_level=r.risk_level,
                timestamp=r.timestamp,
            )
            for r in rows
        ]

    async def get_scenario_by_id(self, scenario_id: str) -> ScenarioItem | None:
        """Fetch single scenario by ID."""
        stmt = select(ScenarioModel).where(ScenarioModel.id == scenario_id)
        res = await self.session.execute(stmt)
        r = res.scalar_one_or_none()
        if not r:
            return None
        return ScenarioItem(
            id=r.id,
            symbol=r.symbol,
            timeframe=r.timeframe,
            title=r.title,
            type=r.type,
            status=r.status,
            probability=r.probability,
            confidence=r.confidence,
            expected_move_percent=r.expected_move_percent,
            expected_duration=r.expected_duration,
            trigger_conditions=r.trigger_conditions,
            invalidation_conditions=r.invalidation_conditions,
            supporting_evidence=r.supporting_evidence,
            risk_level=r.risk_level,
            timestamp=r.timestamp,
        )

    async def get_timeline_history(
        self, symbol: str, timeframe: str, limit: int = 50
    ) -> list[dict]:
        """Fetch timeline entries history."""
        stmt = (
            select(ScenarioTimelineModel)
            .where(
                ScenarioTimelineModel.symbol == symbol,
                ScenarioTimelineModel.timeframe == timeframe,
            )
            .order_by(ScenarioTimelineModel.timestamp.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        rows = res.scalars().all()
        return [
            {
                "id": r.id,
                "scenario_id": r.scenario_id,
                "symbol": r.symbol,
                "timeframe": r.timeframe,
                "event_type": r.event_type,
                "old_status": r.old_status,
                "new_status": r.new_status,
                "old_probability": r.old_probability,
                "new_probability": r.new_probability,
                "reason": r.reason,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            }
            for r in rows
        ]
