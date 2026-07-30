"""Scenario Service — Facade Service Layer.

Provides high-level methods for API query handlers and integrates
ScenarioEngine, ScenarioRepository, and EventBus subscribers.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.scenarios.engine import ScenarioEngine
from app.scenarios.events import ScenarioEventHandler, ScenarioEventPublisher
from app.scenarios.repository import ScenarioRepository
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioListResponse,
    ScenarioResponse,
)

logger = logging.getLogger(__name__)


class ScenarioService:
    """Facade service for Scenario Intelligence Engine query access and integration."""

    def __init__(
        self,
        engine: ScenarioEngine | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        self.engine = engine or ScenarioEngine()
        self.event_bus = event_bus

        if self.event_bus:
            self.publisher = ScenarioEventPublisher(self.event_bus)
            self.handler = ScenarioEventHandler(self.engine, self.publisher)
            self._register_subscribers()

    def _register_subscribers(self) -> None:
        if not self.event_bus:
            return
        self.event_bus.subscribe(
            DomainEventType.EVIDENCE_UPDATED, self.handler.handle_evidence_updated
        )

    def evaluate_evidence(
        self, evidence_resp: EvidenceResponse
    ) -> ScenarioListResponse:
        """Process evidence response into market scenarios."""
        return self.engine.evaluate_evidence(evidence_resp)

    def get_all_scenarios(self, symbol: str, timeframe: str) -> list[ScenarioItem]:
        """Get all scenarios for symbol and timeframe."""
        return self.engine.manager.get_all_scenarios(symbol, timeframe)

    def get_active_scenarios(self, symbol: str, timeframe: str) -> list[ScenarioItem]:
        """Get active scenarios sorted by rank."""
        return self.engine.manager.get_active_scenarios(symbol, timeframe)

    def get_top_scenario(self, symbol: str, timeframe: str) -> ScenarioItem | None:
        """Get highest ranked scenario."""
        active = self.get_active_scenarios(symbol, timeframe)
        return active[0] if active else None

    def get_scenario_by_id(
        self, symbol: str, timeframe: str, scenario_id: str
    ) -> ScenarioResponse | None:
        """Get single scenario response with rank and conflict analysis."""
        return self.engine.get_single_scenario_response(symbol, timeframe, scenario_id)

    async def get_active_scenarios_async(
        self, symbol: str, timeframe: str, db_session: AsyncSession | None = None
    ) -> list[ScenarioItem]:
        """Get active scenarios from memory manager or database repository."""
        active = self.engine.manager.get_active_scenarios(symbol, timeframe)
        if active:
            return active

        if db_session:
            repo = ScenarioRepository(db_session)
            return await repo.get_active_scenarios(symbol, timeframe)

        return []
