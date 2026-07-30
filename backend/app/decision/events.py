"""Decision Event Publisher & Handlers.

Consumes:
  - SCENARIO_UPDATED (scenario.updated)
  - EVIDENCE_UPDATED (evidence.updated)
  - MARKET_CONTEXT_UPDATED (market_context.updated)

Publishes:
  - DECISION_CREATED
  - DECISION_UPDATED
  - DECISION_WITHDRAWN
  - TRADE_CANDIDATE_CREATED
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import DecisionItem, DecisionState, TradeCandidate
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import ScenarioListResponse

if TYPE_CHECKING:
    from app.decision.engine import DecisionEngine

logger = logging.getLogger(__name__)


class DecisionEventPublisher:
    """Publishes Decision domain events."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_decision_created(self, decision: DecisionItem) -> None:
        """Publish DECISION_CREATED event."""
        event = Event(
            event_type=DomainEventType.DECISION_CREATED,
            payload=decision.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published DECISION_CREATED: %s [%s] (Score: %.1f)",
            decision.symbol,
            decision.status,
            decision.opportunity_score,
        )

    async def publish_decision_updated(self, decision: DecisionItem) -> None:
        """Publish DECISION_UPDATED event."""
        event = Event(
            event_type=DomainEventType.DECISION_UPDATED,
            payload=decision.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published DECISION_UPDATED: %s [%s]",
            decision.decision_id,
            decision.status,
        )

    async def publish_decision_withdrawn(self, decision: DecisionItem) -> None:
        """Publish DECISION_WITHDRAWN event."""
        event = Event(
            event_type=DomainEventType.DECISION_WITHDRAWN,
            payload=decision.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published DECISION_WITHDRAWN: %s (%s)",
            decision.decision_id,
            decision.symbol,
        )

    async def publish_trade_candidate_created(
        self, candidate: TradeCandidate
    ) -> None:
        """Publish TRADE_CANDIDATE_CREATED event."""
        event = Event(
            event_type=DomainEventType.TRADE_CANDIDATE_CREATED,
            payload=candidate.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published TRADE_CANDIDATE_CREATED: %s %s [%s] Scenario: '%s'",
            candidate.symbol,
            candidate.timeframe,
            candidate.direction,
            candidate.scenario_title,
        )


class DecisionEventHandler:
    """Consumes scenario, evidence, and context update events."""

    def __init__(
        self,
        engine: DecisionEngine,
        publisher: DecisionEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher
        self._last_evidence: dict[tuple[str, str], EvidenceResponse] = {}
        self._last_context: dict[tuple[str, str], MarketContextResponse] = {}

    async def handle_scenario_updated(self, event: Event) -> DecisionItem | None:
        """Process SCENARIO_UPDATED event."""
        try:
            sc_resp = ScenarioListResponse.model_validate(event.payload)
            scope = (sc_resp.symbol, sc_resp.timeframe)
            ev_resp = self._last_evidence.get(scope)
            ctx_resp = self._last_context.get(scope)

            decision = self.engine.evaluate_facts(
                symbol=sc_resp.symbol,
                timeframe=sc_resp.timeframe,
                scenarios_resp=sc_resp,
                evidence_resp=ev_resp,
                context_resp=ctx_resp,
            )

            await self.publisher.publish_decision_created(decision)
            if (
                decision.status == DecisionState.TRADE_CANDIDATE
                and decision.trade_candidate
            ):
                await self.publisher.publish_trade_candidate_created(
                    decision.trade_candidate
                )

            return decision
        except Exception as e:
            logger.error("Failed to process scenario update in decision handler: %s", e)
            return None

    async def handle_evidence_updated(self, event: Event) -> None:
        """Cache EVIDENCE_UPDATED event payload for pipeline evaluations."""
        try:
            ev_resp = EvidenceResponse.model_validate(event.payload)
            self._last_evidence[(ev_resp.symbol, ev_resp.timeframe)] = ev_resp
        except Exception as e:
            logger.error("Failed to process evidence update in decision handler: %s", e)

    async def handle_market_context_updated(self, event: Event) -> None:
        """Cache MARKET_CONTEXT_UPDATED event payload for pipeline evaluations."""
        try:
            ctx_resp = MarketContextResponse.model_validate(event.payload)
            self._last_context[(ctx_resp.symbol, ctx_resp.timeframe)] = ctx_resp
        except Exception as e:
            logger.error("Failed to process context update in decision handler: %s", e)
