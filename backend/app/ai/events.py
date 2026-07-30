"""AI Platform Event Integration — publishes and subscribes to Hermes X events."""

from __future__ import annotations

import logging
from typing import Any

from app.events.bus import Event, EventBus

logger = logging.getLogger(__name__)


class AIEventType:
    QUERY_PROCESSED = "ai.query_processed"
    TOOL_INVOKED = "ai.tool_invoked"
    RESPONSE_GENERATED = "ai.response_generated"
    MEMORY_UPDATED = "ai.memory_updated"
    ERROR = "ai.error"


class AIEventPublisher:
    """Publishes AI platform events to the Hermes X event bus."""

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus

    async def publish_query_processed(self, query: str, tool: str,
                                      latency_ms: float, conversation_id: str = "") -> None:
        await self._bus.publish(Event(
            event_type=AIEventType.QUERY_PROCESSED,
            payload={"query": query[:200], "tool": tool,
                     "latency_ms": latency_ms, "conversation_id": conversation_id},
        ))

    async def publish_tool_invoked(self, tool_name: str, status: str,
                                   duration_ms: float) -> None:
        await self._bus.publish(Event(
            event_type=AIEventType.TOOL_INVOKED,
            payload={"tool": tool_name, "status": status, "duration_ms": duration_ms},
        ))


def register_ai_event_handlers(event_bus: EventBus) -> None:
    """Subscribe AI platform to relevant domain events."""
    logger.info("AI event handlers registered")
