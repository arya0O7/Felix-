"""Research Domain Event Handlers.

Subscribes to system events (REPLAY_COMPLETED, PAPER_POSITION_CLOSED) to evaluate research experiments and trigger AI observations.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.research.service import ResearchService

logger = logging.getLogger(__name__)


def register_research_event_handlers(
    event_bus: EventBus, research_service: ResearchService
) -> None:
    """Subscribe event handlers for research evaluation."""

    async def _on_replay_or_paper_closed(event: Event) -> None:
        try:
            # Auto-trigger AI research observation when paper/replay results complete
            await research_service.generate_ai_observation()
        except Exception as err:
            logger.exception("Failed to process event in research handler: %s", err)

    event_bus.subscribe(DomainEventType.PAPER_POSITION_CLOSED, _on_replay_or_paper_closed)
