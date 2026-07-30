"""Scenario Event Publisher & Handlers.

Consumes:
  - EVIDENCE_UPDATED (evidence.updated)

Publishes:
  - SCENARIO_CREATED
  - SCENARIO_UPDATED
  - SCENARIO_CONFIRMED
  - SCENARIO_INVALIDATED
  - SCENARIO_EXPIRED
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import ScenarioItem, ScenarioListResponse

if TYPE_CHECKING:
    from app.scenarios.engine import ScenarioEngine

logger = logging.getLogger(__name__)


class ScenarioEventPublisher:
    """Publishes Scenario domain events."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_scenario_created(self, scenario: ScenarioItem) -> None:
        """Publish SCENARIO_CREATED event."""
        event = Event(
            event_type=DomainEventType.SCENARIO_CREATED,
            payload=scenario.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published SCENARIO_CREATED: %s (%s - prob: %.2f)",
            scenario.title,
            scenario.id,
            scenario.probability,
        )

    async def publish_scenario_updated(self, scenario: ScenarioItem) -> None:
        """Publish SCENARIO_UPDATED event."""
        event = Event(
            event_type=DomainEventType.SCENARIO_UPDATED,
            payload=scenario.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published SCENARIO_UPDATED: %s (%s)",
            scenario.title,
            scenario.id,
        )

    async def publish_scenario_confirmed(self, scenario: ScenarioItem) -> None:
        """Publish SCENARIO_CONFIRMED event."""
        event = Event(
            event_type=DomainEventType.SCENARIO_CONFIRMED,
            payload=scenario.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published SCENARIO_CONFIRMED: %s (%s)",
            scenario.title,
            scenario.id,
        )

    async def publish_scenario_invalidated(self, scenario: ScenarioItem) -> None:
        """Publish SCENARIO_INVALIDATED event."""
        event = Event(
            event_type=DomainEventType.SCENARIO_INVALIDATED,
            payload=scenario.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published SCENARIO_INVALIDATED: %s (%s)",
            scenario.title,
            scenario.id,
        )


class ScenarioEventHandler:
    """Consumes EVIDENCE_UPDATED events to generate/update scenarios."""

    def __init__(
        self,
        engine: ScenarioEngine,
        publisher: ScenarioEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher

    async def handle_evidence_updated(
        self, event: Event
    ) -> ScenarioListResponse | None:
        """Process EVIDENCE_UPDATED event."""
        try:
            evidence_resp = EvidenceResponse.model_validate(event.payload)
            res = self.engine.evaluate_evidence(evidence_resp)

            for sc in res.scenarios:
                await self.publisher.publish_scenario_updated(sc)

            return res
        except Exception as e:
            logger.error("Failed to process evidence update in scenario handler: %s", e)
            return None
