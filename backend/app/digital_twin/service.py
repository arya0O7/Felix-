"""Digital Twin Service — Facade for Phase 11 Digital Twin Engine.

Unifies DigitalTwinEngine, DigitalTwinRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, TwinReport
from app.shared.contracts.strategy import StrategyItem
from app.digital_twin.engine import DigitalTwinEngine
from app.digital_twin.repository import DigitalTwinRepository

logger = logging.getLogger(__name__)


class DigitalTwinService:
    """Service facade for Digital Twin stress testing lifecycle and persistence."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = DigitalTwinEngine(event_bus=event_bus)
        self.repository = DigitalTwinRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def run_twin_simulation_for_strategy(
        self,
        strategy: StrategyItem,
        config: DigitalTwinRunConfig | None = None,
    ) -> TwinReport:
        """Execute twin simulation and store report."""
        report = self.engine.run_twin_simulation(strategy=strategy, config=config)
        await self.repository.save_report(report)
        return report

    async def get_report(self, report_id: str) -> TwinReport | None:
        """Fetch report by ID."""
        return await self.repository.get_report(report_id)

    async def get_latest_report(self, strategy_id: str | None = None) -> TwinReport | None:
        """Fetch latest twin report."""
        return await self.repository.get_latest_report(strategy_id=strategy_id)

    async def list_reports(
        self,
        strategy_id: str | None = None,
        recommendation: str | None = None,
        limit: int = 100,
    ) -> list[TwinReport]:
        """List historical twin reports."""
        return await self.repository.list_reports(
            strategy_id=strategy_id,
            recommendation=recommendation,
            limit=limit,
        )
