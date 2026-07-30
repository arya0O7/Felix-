"""Event-driven architecture foundation.

This module defines the base event bus and event types that will power
inter-service communication in later phases.

Architectural decision: We adopt an in-process event bus initially (using
asyncio queues). This will be swapped for Redis Pub/Sub or a message broker
(e.g., RabbitMQ, Kafka) when scaling to multiple service instances. The
EventBus interface is designed to be broker-agnostic so the transition is
seamless.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4


from app.core import clock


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

    def subscribe(self, event_type: str, handler: Any) -> None:
        """Register a handler for a specific event type."""
        self._subscribers.setdefault(event_type, []).append(handler)

    async def publish(self, event: Event) -> None:
        """Publish an event to all registered handlers."""
        handlers = self._subscribers.get(event.event_type, [])
        for handler in handlers:
            await handler(event)


# Global event bus instance — will be replaced with dependency injection later
event_bus = EventBus()
