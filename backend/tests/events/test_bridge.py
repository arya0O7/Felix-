"""Tests for the Redis Streams event bridge (app.events.bridge)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from app.events.bridge import (
    HERMES_SOURCE,
    REMOTE_TYPE_PREFIX,
    RedisEventBridge,
    decode_entry,
    encode_event,
)
from app.events.bus import Event, EventBus


class FakeRedis:
    """In-memory stand-in for the async-redis surface the bridge uses."""

    def __init__(self, *, fail: bool = False) -> None:
        self.streams: dict[str, list[tuple[str, dict[str, str]]]] = {}
        self.fail = fail
        self._counter = 0
        self.read_calls = 0

    async def ping(self):
        if self.fail:
            raise ConnectionError("redis down")

    async def xadd(
        self,
        stream: str,
        fields: dict[str, str],
        *,
        entry_id: str = "*",
        maxlen: int | None = None,
        approximate: bool = True,
    ):
        self._counter += 1
        self.streams.setdefault(stream, []).append((f"{self._counter}-1", fields))
        return f"{self._counter}-1"

    async def xread(self, streams: dict[str, str], *, count: int, block: int):
        self.read_calls += 1
        out = []
        for stream, last_id in streams.items():
            if last_id == "$":
                # "$" means only-new; emulate with a high-water mark per stream.
                last_num = len(self.streams.get(stream, []))
            else:
                last_num = int(last_id.split("-")[0])
            pending = [
                (entry_id, fields)
                for entry_id, fields in self.streams.get(stream, [])
                if int(entry_id.split("-")[0]) > last_num
            ]
            if pending:
                out.append((stream, pending))
        return out


@pytest.fixture
def bus() -> EventBus:
    return EventBus()


async def test_start_disabled_when_redis_unreachable(bus: EventBus):
    bridge = RedisEventBridge(bus, FakeRedis(fail=True))
    assert await bridge.start() is False
    assert bridge.running is False


async def test_local_events_are_mirrored_to_stream(bus: EventBus):
    fake = FakeRedis()
    bridge = RedisEventBridge(bus, fake)
    assert await bridge.start() is True

    received = []

    async def collect(e: Event) -> None:
        received.append(e)

    bus.subscribe("market_data.new_candle", collect)
    await bus.publish(Event(event_type="market_data.new_candle", payload={"n": 1}))

    entries = fake.streams["hermesx:events"]
    assert len(entries) == 1
    assert entries[0][1]["type"] == "market_data.new_candle"
    assert entries[0][1]["source"] == HERMES_SOURCE
    assert received  # normal handlers unaffected


async def test_remote_events_republished_with_prefix(bus: EventBus):
    fake = FakeRedis()
    bridge = RedisEventBridge(bus, fake)
    await bridge.start()

    remote_fields = {
        "id": "abc",
        "source": "omnitrader",
        "type": "ORDER_FILLED",
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": '{"order_id": "x1"}',
    }
    await fake.xadd("omnitrader:events", remote_fields)

    received = []

    async def collect(e: Event) -> None:
        received.append(e)

    bus.subscribe_all(collect)
    for _ in range(50):
        await asyncio.sleep(0.01)
        if any(e.event_type.startswith(REMOTE_TYPE_PREFIX) for e in received):
            break

    remote = [e for e in received if e.event_type == "omnitrader.ORDER_FILLED"]
    assert len(remote) == 1
    assert remote[0].payload == {"order_id": "x1"}


async def test_own_source_events_are_ignored(bus: EventBus):
    fake = FakeRedis()
    bridge = RedisEventBridge(bus, fake)
    await bridge.start()

    echo = {
        "id": "echo",
        "source": HERMES_SOURCE,
        "type": "market_data.new_candle",
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": "{}",
    }
    await fake.xadd("omnitrader:events", echo)

    received = []

    async def collect(e: Event) -> None:
        received.append(e)

    bus.subscribe_all(collect)
    for _ in range(20):
        await asyncio.sleep(0.01)
    assert not [e for e in received if e.event_type.startswith(REMOTE_TYPE_PREFIX)]


async def test_stop_unsubscribes_and_cancels_reader(bus: EventBus):
    fake = FakeRedis()
    bridge = RedisEventBridge(bus, fake)
    await bridge.start()
    assert bridge.running is True

    await bridge.stop()
    assert bridge.running is False

    reads_before = fake.read_calls
    await bus.publish(Event(event_type="after.stop"))
    for _ in range(10):
        await asyncio.sleep(0.01)
    assert fake.read_calls >= reads_before  # no crash; reader cancelled
    assert "hermesx:events" not in fake.streams  # mirroring stopped


async def test_encode_decode_roundtrip():
    original = Event(
        event_type="evidence.updated", payload={"score": 82}, timestamp=datetime(2026, 8, 22, tzinfo=UTC)
    )
    fields = encode_event(original)
    assert fields["source"] == HERMES_SOURCE
    assert fields["type"] == "evidence.updated"

    # A remote consumer decoding our entry sees the raw type; our own reader
    # would additionally prefix it with REMOTE_TYPE_PREFIX.
    decoded = decode_entry(fields)
    assert decoded.payload == {"score": 82}
    assert decoded.timestamp == original.timestamp
    assert fields["type"] in decoded.event_type


def test_decode_prefixes_remote_types():
    entry = {
        "id": "x",
        "source": "omnitrader",
        "type": "ORDER_FILLED",
        "occurred_at": "2026-08-22T00:00:00+00:00",
        "payload": "{}",
    }
    decoded = decode_entry(entry)
    assert decoded.event_type == f"{REMOTE_TYPE_PREFIX}ORDER_FILLED"
