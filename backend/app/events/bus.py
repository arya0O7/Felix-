"""Event-driven architecture foundation.

This module defines the base event bus and event types that will power
inter-service communication in later phases.

Architectural decision: We adopt an in-process event bus initially (using
asyncio queues). This will be swapped for Redis Pub/Sub or a message broker
(e.g., RabbitMQ, Kafka) when scaling to multiple service instances. The
EventBus interface is designed to be broker-agnostic so the transition is
seamless.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from app.core import clock

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Event:
    """Base event class for all domain events.

    All events carry metadata that enables tracing, replay, and auditing.
    """

    event_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=clock.now)
    event_type: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """In-process async event bus using asyncio queues.

    This is a placeholder implementation. In production, this will be replaced
    with a broker-backed implementation (Redis Streams, RabbitMQ, etc.) while
    maintaining the same publish/subscribe interface.

    Usage:
        bus = EventBus()
        bus.subscribe("order.created", handler_fn)
        await bus.publish(Event(event_type="order.created", payload={...}))
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list] = {}
        self._wildcard_handlers: list = []

    def subscribe(self, event_type: str, handler: Any) -> None:
        """Register a handler for a specific event type."""
        self._subscribers.setdefault(event_type, []).append(handler)

    def subscribe_all(self, handler: Any) -> None:
        """Register a handler that receives every event regardless of type."""
        self._wildcard_handlers.append(handler)

    def unsubscribe_all(self, handler: Any) -> bool:
        """Remove a wildcard handler. Returns True if it was registered."""
        try:
            self._wildcard_handlers.remove(handler)
            return True
        except ValueError:
            return False

    async def publish(self, event: Event) -> None:
        """Publish an event to all registered handlers."""
        handlers = self._subscribers.get(event.event_type, [])
        for handler in handlers:
            await handler(event)
        for handler in self._wildcard_handlers:
            try:
                await handler(event)
            except Exception:
                # Wildcard handlers (e.g. bridges) must never break publishers.
                logger.exception("Wildcard handler failed on %s", event.event_type)


# Global event bus instance — will be replaced with dependency injection later
event_bus = EventBus()
