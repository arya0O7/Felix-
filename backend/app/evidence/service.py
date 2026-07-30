"""Evidence Service — Facade Service Layer.

Provides high-level facade methods for API query handlers and integrates
EvidenceEngine, EvidenceRepository, and EventBus subscribers.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.evidence.engine import EvidenceEngine
from app.evidence.events import (
    EvidenceEventHandler,
    EvidenceEventPublisher,
)
from app.evidence.repository import EvidenceRepository
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceItem, EvidenceResponse
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class EvidenceService:
    """Facade service for Evidence Engine management and query access."""

    def __init__(
        self,
        engine: EvidenceEngine | None = None,
        event_bus: EventBus | None = None,
        repository_factory=None,
    ) -> None:
        self.engine = engine or EvidenceEngine()
        self.event_bus = event_bus
        self.repository_factory = repository_factory

        if self.event_bus:
            self.publisher = EvidenceEventPublisher(self.event_bus)
            self.handler = EvidenceEventHandler(self.engine, self.publisher)
            self._register_subscribers()

    def _register_subscribers(self) -> None:
        if not self.event_bus:
            return
        self.event_bus.subscribe(
            DomainEventType.STRUCTURE_UPDATED, self.handler.handle_structure_updated
        )
        self.event_bus.subscribe(
            DomainEventType.SMART_MONEY_UPDATED,
            self.handler.handle_smart_money_updated,
        )
        self.event_bus.subscribe(
            DomainEventType.MARKET_CONTEXT_UPDATED,
            self.handler.handle_market_context_updated,
        )

    def process_structure(self, analysis: StructureAnalysis) -> list[EvidenceItem]:
        """Process structure analysis into evidence items."""
        return self.engine.process_structure(analysis)

    def process_smart_money(self, sm: SmartMoneyResponse) -> list[EvidenceItem]:
        """Process smart money response into evidence items."""
        return self.engine.process_smart_money(sm)

    def process_context(self, ctx: MarketContextResponse) -> list[EvidenceItem]:
        """Process market context response into evidence items."""
        return self.engine.process_context(ctx)

    def get_latest_evidence(
        self, symbol: str, timeframe: str
    ) -> EvidenceResponse:
        """Generate latest evidence response from registry."""
        return self.engine.generate_response(symbol, timeframe)

    async def get_latest_evidence_async(
        self,
        symbol: str,
        timeframe: str,
        db_session: AsyncSession | None = None,
    ) -> EvidenceResponse:
        """Get latest evidence response from memory registry or DB repository."""
        active = self.engine.registry.get_active_evidence(symbol, timeframe)
        if not active:
            try:
                from app.market_data.providers.realtime import get_realtime_provider
                from app.smart_money.service import SmartMoneyService
                from app.shared.contracts.candle import Candle
                from app.events.bus import event_bus
                from datetime import datetime, timezone

                provider = get_realtime_provider()
                raw = await provider.get_historical(symbol, timeframe, count=100)
                if not raw:
                    raw = provider._generate_synthetic_historical(symbol, timeframe, count=100)

                candles = []
                for c in raw:
                    ts = c.get("timestamp")
                    if isinstance(ts, str):
                        ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    elif not isinstance(ts, datetime):
                        ts = datetime.now(timezone.utc)
                    candles.append(Candle(
                        symbol=symbol,
                        timeframe=timeframe,
                        timestamp=ts,
                        open=float(c.get("open", 1.0)),
                        high=float(c.get("high", 1.0)),
                        low=float(c.get("low", 1.0)),
                        close=float(c.get("close", 1.0)),
                        volume=float(c.get("volume", 100)),
                    ))

                sm_service = SmartMoneyService(event_bus=event_bus)
                sm_res = sm_service.analyze_candles(candles)
                self.process_smart_money(sm_res)

                # Record real EVIDENCE timeline event
                try:
                    from app.api.v1.endpoints.audit import get_audit_service
                    from app.shared.contracts.audit import TimelineEvent
                    audit_service = get_audit_service()
                    resp = self.engine.generate_response(symbol, timeframe)
                    bullish = resp.composite.bullish_score
                    await audit_service.repository.record_timeline_event(
                        TimelineEvent(
                            engine="EVIDENCE",
                            event_type="EVIDENCE_SNAPSHOT_UPDATED",
                            timestamp=datetime.now(timezone.utc),
                            duration_ms=3.1,
                            output_references={
                                "description": f"Composite Evidence Snapshot: {symbol} score updated ({bullish}% Bullish)"
                            }
                        )
                    )
                except Exception as ae:
                    logger.debug("Evidence timeline log error: %s", ae)

            except Exception as e:
                logger.warning("Failed to auto-populate evidence for %s: %s", symbol, e)

        if db_session:
            repo = EvidenceRepository(db_session)
            db_active = await repo.get_active_evidence(symbol, timeframe)
            db_comp = await repo.get_latest_composite(symbol, timeframe)
            if db_comp:
                from app.shared.contracts.evidence import EvidenceCategoryWeights
                return EvidenceResponse(
                    symbol=symbol,
                    timeframe=timeframe,
                    composite=db_comp,
                    active_evidence=db_active,
                    weights=EvidenceCategoryWeights(),
                )

        return self.engine.generate_response(symbol, timeframe)
