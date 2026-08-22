"""
Event bus — in-memory pub/sub with topic routing.

This is the development/default implementation. For production, swap
the backend to Redis Streams by implementing the same publish/subscribe
interface with a Redis client.

Architecture contract (section 17.3):
  - Events are ordered per aggregate, not globally.
  - Consumers acknowledge only after durable processing.
  - Handlers must be idempotent and tolerate duplicate delivery.
"""

from __future__ import annotations

import logging
import threading
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from omnitrader.core.types import EventType
from omnitrader.events.schemas import EventEnvelope

log = logging.getLogger(__name__)

# Type alias
EventHandler = Callable[[EventEnvelope], None]


class EventBus:
    """
    In-memory event bus with topic-based routing.

    Thread-safe for concurrent publish/subscribe from worker threads.
    For production, replace the internal _subscribers dict with Redis
    Streams consumer groups — the public API stays identical.

    Usage:
        bus = EventBus()
        bus.subscribe(EventType.ORDER_FILLED, my_handler)
        bus.publish(EventEnvelope(
            event_type=EventType.ORDER_FILLED,
            payload={"order_id": "abc123", "fill_price": 175.50},
        ))
    """

    def __init__(self) -> None:
        self._subscribers: Dict[EventType, List[EventHandler]] = defaultdict(list)
        self._wildcard_handlers: List[EventHandler] = []
        self._history: List[EventEnvelope] = []
        self._max_history = 1000
        self._lock = threading.Lock()
        self._published_count = 0

    def publish(self, event: EventEnvelope) -> List[Exception]:
        """
        Publish an event to all subscribers of its type.

        Returns a list of handler exceptions (empty on success).
        Events are stored in a bounded history ring for debugging.
        """
        with self._lock:
            self._published_count += 1
            # Keep bounded history
            if len(self._history) >= self._max_history:
                self._history = self._history[-self._max_history // 2:]
            self._history.append(event)

        handlers = list(self._subscribers.get(event.event_type, []))
        handlers.extend(self._wildcard_handlers)

        errors: List[Exception] = []
        for handler in handlers:
            try:
                handler(event)
            except Exception as exc:
                log.error(
                    f"Handler {getattr(handler, '__name__', '?')} failed "
                    f"on {event.event_type.value}: {exc}"
                )
                errors.append(exc)

        if not handlers:
            log.debug(f"No handlers for {event.event_type.value}, event stored in history")

        return errors

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Subscribe a handler to a specific event type."""
        self._subscribers[event_type].append(handler)
        log.debug(f"Subscribed {getattr(handler, '__name__', '?')} to {event_type.value}")

    def subscribe_all(self, handler: EventHandler) -> None:
        """Subscribe a handler to ALL event types."""
        self._wildcard_handlers.append(handler)

    def unsubscribe_all(self, handler: EventHandler) -> bool:
        """Remove a wildcard handler. Returns True if found."""
        try:
            self._wildcard_handlers.remove(handler)
            return True
        except ValueError:
            return False

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> bool:
        """Remove a handler. Returns True if found."""
        try:
            self._subscribers[event_type].remove(handler)
            return True
        except ValueError:
            return False

    def get_history(
        self,
        event_type: Optional[EventType] = None,
        limit: int = 50,
    ) -> List[EventEnvelope]:
        """Get recent events, optionally filtered by type."""
        events = self._history
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]

    @property
    def stats(self) -> Dict[str, Any]:
        return {
            "total_published": self._published_count,
            "history_size": len(self._history),
            "subscriber_counts": {
                et.value: len(handlers)
                for et, handlers in self._subscribers.items()
            },
            "wildcard_handlers": len(self._wildcard_handlers),
        }

    def clear_history(self) -> None:
        with self._lock:
            self._history.clear()


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_default_bus: Optional[EventBus] = None
_bus_lock = threading.Lock()


def get_event_bus() -> EventBus:
    """Get or create the module-level event bus singleton."""
    global _default_bus
    if _default_bus is None:
        with _bus_lock:
            if _default_bus is None:
                _default_bus = EventBus()
    return _default_bus


def reset_event_bus() -> None:
    """Reset the singleton — for testing only."""
    global _default_bus
    with _bus_lock:
        _default_bus = None
