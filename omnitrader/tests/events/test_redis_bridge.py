"""Tests for the Redis Streams event bridge (omnitrader.events.redis_bridge)."""

import time
from datetime import UTC, datetime

from omnitrader.core.types import EventType
from omnitrader.events.bus import EventBus
from omnitrader.events.redis_bridge import (
    OT_SOURCE,
    RedisEventBridge,
    decode_entry_to_envelope,
    encode_envelope,
)
from omnitrader.events.schemas import EventEnvelope


class FakeRedis:
    """In-memory stand-in for the sync-redis surface the bridge uses."""

    def __init__(self, *, fail=False):
        self.streams: dict[str, list[tuple[str, dict[str, str]]]] = {}
        self.fail = fail
        self._counter = 0

    def ping(self):
        if self.fail:
            raise ConnectionError("redis down")

    def xadd(self, stream, fields, *, entry_id="*", maxlen=None, approximate=True):
        self._counter += 1
        entry_id = f"{self._counter}-1"
        self.streams.setdefault(stream, []).append((entry_id, dict(fields)))
        return entry_id

    def xread(self, streams, *, count=100, block=2000):
        out = []
        for stream, last_id in streams.items():
            last_num = 0 if last_id in ("$", "0") else int(last_id.split("-")[0])
            pending = [
                (entry_id, fields)
                for entry_id, fields in self.streams.get(stream, [])
                if int(entry_id.split("-")[0]) > last_num
            ]
            if pending:
                out.append((stream, pending))
        return out


def _make_envelope(event_type=EventType.ORDER_FILLED, payload=None):
    return EventEnvelope(
        event_type=event_type, producer="test", payload=payload or {"order_id": "x1"}
    )


class TestEncodeDecode:
    def test_encode_envelope_fields(self):
        envelope = _make_envelope()
        fields = encode_envelope(envelope)
        assert fields["source"] == OT_SOURCE
        assert fields["type"] == EventType.ORDER_FILLED.value
        assert '"order_id"' in fields["payload"]

    def test_decode_creates_external_envelope(self):
        entry = {
            "id": "abc",
            "source": "hermesx",
            "type": "evidence.updated",
            "occurred_at": "2026-08-22T00:00:00+00:00",
            "payload": '{"score": 82}',
        }
        decoded = decode_entry_to_envelope(entry)
        assert decoded.event_type == EventType.EXTERNAL
        assert decoded.payload == {"score": 82}
        assert decoded.metadata["remote_type"] == "evidence.updated"
        assert decoded.producer == "bridge:hermesx"

    def test_decode_tolerates_bad_payload(self):
        entry = {
            "id": "x",
            "source": "hermesx",
            "type": "t",
            "occurred_at": "not-a-date",
            "payload": "{invalid",
        }
        decoded = decode_entry_to_envelope(entry)
        assert decoded.event_type == EventType.EXTERNAL
        assert decoded.occurred_at.tzinfo is not None


class TestBridgeLifecycle:
    def test_start_disabled_when_redis_unreachable(self):
        bus = EventBus()
        bridge = RedisEventBridge(bus, FakeRedis(fail=True))
        assert bridge.start() is False
        assert bridge.running is False

    def test_stop_is_idempotent(self):
        bus = EventBus()
        fake = FakeRedis()
        bridge = RedisEventBridge(bus, fake)
        bridge.start()
        bridge.stop()
        bridge.stop()
        assert bridge.running is False

    def test_local_events_are_mirrored_to_stream(self):
        bus = EventBus()
        fake = FakeRedis()
        bridge = RedisEventBridge(bus, fake)
        assert bridge.start() is True

        envelope = _make_envelope()
        bus.publish(envelope)

        deadline = time.time() + 2.0
        while time.time() < deadline and "omnitrader:events" not in fake.streams:
            time.sleep(0.01)

        entries = fake.streams.get("omnitrader:events", [])
        assert len(entries) == 1
        assert entries[0][1]["type"] == EventType.ORDER_FILLED.value

        bridge.stop()


class TestCrossSystemFlow:
    def test_remote_hermes_events_republished_locally(self):
        bus = EventBus()
        fake = FakeRedis()
        bridge = RedisEventBridge(bus, fake)
        bridge.start()

        received = []
        bus.subscribe_all(lambda e: received.append(e))

        # Simulate Hermes X publishing on its stream.
        fake.xadd(
            "hermesx:events",
            {
                "id": "evt-1",
                "source": "hermesx",
                "type": "DECISION_CREATED",
                "occurred_at": datetime.now(UTC).isoformat(),
                "payload": '{"decision_id": "d9"}',
            },
        )

        deadline = time.time() + 2.0
        while time.time() < deadline:
            matches = [e for e in received if e.event_type == EventType.EXTERNAL]
            if matches:
                break
            time.sleep(0.01)

        assert len(received) >= 1
        remote = next(e for e in received if e.event_type == EventType.EXTERNAL)
        assert remote.payload == {"decision_id": "d9"}
        assert remote.metadata["remote_type"] == "DECISION_CREATED"

        bridge.stop()

    def test_own_source_events_are_ignored(self):
        bus = EventBus()
        fake = FakeRedis()
        bridge = RedisEventBridge(bus, fake)
        bridge.start()

        received = []
        bus.subscribe_all(lambda e: received.append(e))

        # An echo of our own event appearing on the subscribe stream must be
        # skipped rather than republished.
        fake.xadd(
            "hermesx:events",
            {
                "id": "echo",
                "source": OT_SOURCE,
                "type": "ORDER_FILLED",
                "occurred_at": datetime.now(UTC).isoformat(),
                "payload": "{}",
            },
        )
        time.sleep(0.3)
        externals = [e for e in received if e.metadata.get("remote_type")]
        assert externals == []

        bridge.stop()
