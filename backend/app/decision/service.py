"""Decision Service — Facade Service Layer.

Provides high-level facade methods for REST API query handlers and integrates
DecisionEngine, DecisionRepository, and EventBus subscribers.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.decision.engine import DecisionEngine
from app.decision.events import DecisionEventHandler, DecisionEventPublisher
from app.decision.repository import DecisionRepository
from app.events.bus import EventBus
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionPolicyConfig,
    TradeCandidate,
)
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import ScenarioListResponse
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class DecisionService:
    """Facade service for Decision Engine management and query access."""

    def __init__(
        self,
        engine: DecisionEngine | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        self.engine = engine or DecisionEngine()
        self.event_bus = event_bus

        if self.event_bus:
            self.publisher = DecisionEventPublisher(self.event_bus)
            self.handler = DecisionEventHandler(self.engine, self.publisher)
            self._register_subscribers()

    def _register_subscribers(self) -> None:
        if not self.event_bus:
            return
        self.event_bus.subscribe(
            DomainEventType.SCENARIO_UPDATED, self.handler.handle_scenario_updated
        )
        self.event_bus.subscribe(
            DomainEventType.EVIDENCE_UPDATED, self.handler.handle_evidence_updated
        )
        self.event_bus.subscribe(
            DomainEventType.MARKET_CONTEXT_UPDATED,
            self.handler.handle_market_context_updated,
        )

    def evaluate_facts(
        self,
        symbol: str,
        timeframe: str,
        scenarios_resp: ScenarioListResponse | None = None,
        evidence_resp: EvidenceResponse | None = None,
        context_resp: MarketContextResponse | None = None,
        structure: StructureAnalysis | None = None,
        smart_money: SmartMoneyResponse | None = None,
    ) -> DecisionItem:
        """Evaluate facts and generate decision."""
        return self.engine.evaluate_facts(
            symbol=symbol,
            timeframe=timeframe,
            scenarios_resp=scenarios_resp,
            evidence_resp=evidence_resp,
            context_resp=context_resp,
            structure=structure,
            smart_money=smart_money,
        )

    def set_policy_config(self, config: DecisionPolicyConfig) -> None:
        """Update decision policy configuration rules."""
        self.engine.set_policy_config(config)

    def get_latest_decision(self, symbol: str, timeframe: str) -> DecisionItem | None:
        """Get latest decision for symbol and timeframe."""
        return self.engine.get_latest_decision(symbol, timeframe)

    async def get_latest_decision_async(
        self, symbol: str, timeframe: str, db_session: AsyncSession | None = None
    ) -> DecisionItem | None:
        """Get latest decision from memory engine or database repository."""
        latest = self.engine.get_latest_decision(symbol, timeframe)
        if latest:
            return latest

        if db_session:
            repo = DecisionRepository(db_session)
            return await repo.get_latest_decision(symbol, timeframe)

        return None

    async def get_active_decisions_async(
        self, symbol: str, timeframe: str, db_session: AsyncSession | None = None
    ) -> list[DecisionItem]:
        """Get active decisions from memory engine or database repository."""
        active = self.engine.get_active_decisions(symbol, timeframe)
        if active:
            return active

        if db_session:
            repo = DecisionRepository(db_session)
            return await repo.get_active_decisions(symbol, timeframe)

        return []

    async def get_trade_candidates_async(
        self, symbol: str, timeframe: str, db_session: AsyncSession | None = None
    ) -> list[TradeCandidate]:
        """Get trade candidates from memory engine or database repository."""
        candidates = self.engine.get_trade_candidates(symbol, timeframe)
        if candidates:
            return candidates

        if db_session:
            repo = DecisionRepository(db_session)
            return await repo.get_trade_candidates(symbol, timeframe)

        return []
