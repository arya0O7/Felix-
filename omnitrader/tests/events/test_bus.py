"""Tests for the event bus."""

import pytest

from omnitrader.core.types import EventType
from omnitrader.events.schemas import EventEnvelope
from omnitrader.events.bus import EventBus


def _make_event(event_type=EventType.ORDER_FILLED, **kwargs):
    return EventEnvelope(event_type=event_type, producer="test", **kwargs)


class TestEventBus:

    def test_publish_no_subscribers(self):
        bus = EventBus()
        errors = bus.publish(_make_event())
        assert errors == []
        assert bus.stats["total_published"] == 1

    def test_subscribe_and_receive(self):
        bus = EventBus()
        received = []
        bus.subscribe(EventType.ORDER_FILLED, lambda e: received.append(e))

        event = _make_event()
        bus.publish(event)

        assert len(received) == 1
        assert received[0].event_id == event.event_id

    def test_wildcard_handler(self):
        bus = EventBus()
        received = []
        bus.subscribe_all(lambda e: received.append(e))

        bus.publish(_make_event(EventType.ORDER_FILLED))
        bus.publish(_make_event(EventType.RISK_ALERT))

        assert len(received) == 2

    def test_handler_error_doesnt_stop_others(self):
        bus = EventBus()
        results = []

        def bad_handler(e):
            raise RuntimeError("boom")

        def good_handler(e):
            results.append("ok")

        bus.subscribe(EventType.ORDER_FILLED, bad_handler)
        bus.subscribe(EventType.ORDER_FILLED, good_handler)

        errors = bus.publish(_make_event())
        assert len(errors) == 1
        assert results == ["ok"]

    def test_unsubscribe(self):
        bus = EventBus()
        handler = lambda e: None
        bus.subscribe(EventType.ORDER_FILLED, handler)
        assert bus.unsubscribe(EventType.ORDER_FILLED, handler) is True
        assert bus.unsubscribe(EventType.ORDER_FILLED, handler) is False

    def test_history(self):
        bus = EventBus()
        for _ in range(5):
            bus.publish(_make_event())
        assert len(bus.get_history()) == 5
        assert len(bus.get_history(limit=3)) == 3

    def test_history_filtered(self):
        bus = EventBus()
        bus.publish(_make_event(EventType.ORDER_FILLED))
        bus.publish(_make_event(EventType.RISK_ALERT))
        bus.publish(_make_event(EventType.ORDER_FILLED))

        filled = bus.get_history(event_type=EventType.ORDER_FILLED)
        assert len(filled) == 2


class TestEventEnvelope:

    def test_chaining(self):
        event = _make_event().with_correlation("cid-1").cause("parent-id")
        assert event.correlation_id == "cid-1"
        assert event.causation_id == "parent-id"

    def test_defaults(self):
        event = _make_event()
        assert event.event_id  # auto-generated
        assert event.schema_version == 1
        assert event.occurred_at is not None
