"""
Event handler registry — subscribe to event types and dispatch.

Handlers are plain callables that receive an EventEnvelope. The registry
keeps track of who subscribes to which topics and dispatches events to
all matching handlers.
"""

from __future__ import annotations

import logging
from typing import Callable, Dict, List, Optional, Set

from omnitrader.core.types import EventType
from omnitrader.events.schemas import EventEnvelope

log = logging.getLogger(__name__)


# Type alias for handler functions
EventHandler = Callable[[EventEnvelope], None]


class HandlerRegistry:
    """
    Manages event handler subscriptions and dispatch.

    Usage:
        registry = HandlerRegistry()
        registry.subscribe(EventType.ORDER_FILLED, my_handler)
        registry.dispatch(event)
    """

    def __init__(self) -> None:
        self._handlers: Dict[EventType, List[EventHandler]] = {}
        self._wildcard_handlers: List[EventHandler] = []

    def subscribe(
        self,
        event_type: EventType,
        handler: EventHandler,
    ) -> None:
        """Register a handler for a specific event type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        log.debug(f"Handler {handler.__name__} subscribed to {event_type.value}")

    def subscribe_all(self, handler: EventHandler) -> None:
        """Register a handler for ALL event types (wildcard)."""
        self._wildcard_handlers.append(handler)
        log.debug(f"Handler {handler.__name__} subscribed to ALL events")

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> bool:
        """Remove a handler from a specific event type. Returns True if found."""
        handlers = self._handlers.get(event_type, [])
        try:
            handlers.remove(handler)
            return True
        except ValueError:
            return False

    def dispatch(self, event: EventEnvelope) -> List[Exception]:
        """
        Dispatch an event to all matching handlers.

        Returns a list of exceptions that occurred during dispatch.
        Handlers are called in registration order; a failing handler
        does not prevent subsequent handlers from running.
        """
        errors: List[Exception] = []
        handlers = self._handlers.get(event.event_type, []) + self._wildcard_handlers

        for handler in handlers:
            try:
                handler(event)
            except Exception as exc:
                log.error(
                    f"Handler {handler.__name__} failed on {event.event_type.value}: {exc}"
                )
                errors.append(exc)

        return errors

    def handler_count(self, event_type: Optional[EventType] = None) -> int:
        """Count registered handlers, optionally for a specific event type."""
        if event_type is not None:
            return len(self._handlers.get(event_type, []))
        return sum(len(h) for h in self._handlers.values()) + len(self._wildcard_handlers)

    def clear(self) -> None:
        """Remove all subscriptions."""
        self._handlers.clear()
        self._wildcard_handlers.clear()


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_default_registry: Optional[HandlerRegistry] = None


def get_handler_registry() -> HandlerRegistry:
    """Get or create the module-level handler registry."""
    global _default_registry
    if _default_registry is None:
        _default_registry = HandlerRegistry()
    return _default_registry
