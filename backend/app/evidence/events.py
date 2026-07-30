"""Evidence Event Publisher & Handlers.

Consumes:
  - STRUCTURE_UPDATED (structure.updated)
  - SMART_MONEY_UPDATED (smart_money.updated)
  - MARKET_CONTEXT_UPDATED (market_context.updated)

Publishes:
  - EVIDENCE_UPDATED
  - EVIDENCE_CREATED
  - EVIDENCE_EXPIRED
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceItem, EvidenceResponse
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

if TYPE_CHECKING:
    from app.evidence.engine import EvidenceEngine

logger = logging.getLogger(__name__)


class EvidenceEventPublisher:
    """Publishes Evidence domain events."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_evidence_updated(self, response: EvidenceResponse) -> None:
        """Publish EVIDENCE_UPDATED event."""
        event = Event(
            event_type=DomainEventType.EVIDENCE_UPDATED,
            payload=response.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published EVIDENCE_UPDATED: %s %s bull=%d bear=%d",
            response.symbol,
            response.timeframe,
            response.composite.bullish_score,
            response.composite.bearish_score,
        )

    async def publish_evidence_created(self, item: EvidenceItem) -> None:
        """Publish EVIDENCE_CREATED event."""
        event = Event(
            event_type=DomainEventType.EVIDENCE_CREATED,
            payload=item.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published EVIDENCE_CREATED: %s (%s - %s)",
            item.name,
            item.category,
            item.direction,
        )

    async def publish_evidence_expired(self, item: EvidenceItem) -> None:
        """Publish EVIDENCE_EXPIRED event."""
        event = Event(
            event_type=DomainEventType.EVIDENCE_EXPIRED,
            payload=item.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published EVIDENCE_EXPIRED: %s (%s)",
            item.name,
            item.id,
        )


class EvidenceEventHandler:
    """Consumes STRUCTURE_UPDATED, SMART_MONEY_UPDATED, and CONTEXT events."""

    def __init__(
        self,
        engine: EvidenceEngine,
        publisher: EvidenceEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher

    async def handle_structure_updated(self, event: Event) -> EvidenceResponse | None:
        """Process STRUCTURE_UPDATED event."""
        try:
            analysis = StructureAnalysis.model_validate(event.payload)
            created_items = self.engine.process_structure(analysis)
            for item in created_items:
                await self.publisher.publish_evidence_created(item)

            res = self.engine.generate_response(analysis.symbol, analysis.timeframe)
            await self.publisher.publish_evidence_updated(res)
            return res
        except Exception as e:
            logger.error("Failed to process structure update in handler: %s", e)
            return None

    async def handle_smart_money_updated(self, event: Event) -> EvidenceResponse | None:
        """Process SMART_MONEY_UPDATED event."""
        try:
            sm = SmartMoneyResponse.model_validate(event.payload)
            created_items = self.engine.process_smart_money(sm)
            for item in created_items:
                await self.publisher.publish_evidence_created(item)

            res = self.engine.generate_response(sm.symbol, sm.timeframe)
            await self.publisher.publish_evidence_updated(res)
            return res
        except Exception as e:
            logger.error("Failed to process smart money update in handler: %s", e)
            return None

    async def handle_market_context_updated(
        self, event: Event
    ) -> EvidenceResponse | None:
        """Process MARKET_CONTEXT_UPDATED event."""
        try:
            ctx = MarketContextResponse.model_validate(event.payload)
            created_items = self.engine.process_context(ctx)
            for item in created_items:
                await self.publisher.publish_evidence_created(item)

            res = self.engine.generate_response(ctx.symbol, ctx.timeframe)
            await self.publisher.publish_evidence_updated(res)
            return res
        except Exception as e:
            logger.error("Failed to process context update in handler: %s", e)
            return None
