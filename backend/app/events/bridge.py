"""Redis Streams event bridge — connects the two trading systems' buses.

Hermes X runs an in-process **async** bus (``app.events.bus.EventBus``) while
OmniTrader runs a separate in-process **threaded** bus
(``omnitrader.events.bus.EventBus``, not importable from here). This module
mirrors events between the two over Redis Streams without introducing any
code-level coupling: both sides speak the same wire contract documented below.

Wire contract
-------------
* Stream names default to ``hermesx:events`` and ``omnitrader:events``.
* Each event is an XADD entry with the fields::

      id           uuid4 hex of the source event
      source       "hermesx" | "omnitrader"
      type         source-system event type string
      occurred_at  ISO-8601 UTC timestamp
      payload      JSON object

* Consumers **ignore entries whose ``source`` equals their own** — that is the
  loop guard preventing echo between the mirroring directions.

The bridge degrades gracefully: when Redis is unreachable at startup it logs a
warning and stays inert; when the connection drops mid-flight the reader task
retries with backoff. Both directions are optional — enable via
``HERMES_EVENTS_BRIDGE_ENABLED=true``.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from app.core.tasks import spawn_background_task
from app.events.bus import Event, EventBus

logger = logging.getLogger(__name__)

HERMES_SOURCE = "hermesx"
OMNITRADER_SOURCE = "omnitrader"

#: Prefix applied to remote event types when republished on the local bus.
REMOTE_TYPE_PREFIX = "omnitrader."


class BridgeRedis(Protocol):
    """Minimal async-redis surface the bridge depends on (eases testing)."""

    async def xadd(
        self,
        stream: str,
        fields: dict[str, str],
        *,
        id: str = "*",  # noqa: A002 — matches redis-py's XADD signature
        maxlen: int | None = None,
        approximate: bool = True,
    ) -> Any: ...

    async def xread(
        self, streams: dict[str, str], *, count: int, block: int
    ) -> list: ...

    async def ping(self) -> Any: ...


def encode_event(event: Event) -> dict[str, str]:
    """Serialize a local :class:`Event` into XADD fields."""
    return {
        "id": str(event.event_id),
        "source": HERMES_SOURCE,
        "type": event.event_type,
        "occurred_at": event.timestamp.isoformat(),
        "payload": json.dumps(event.payload, default=str),
    }


def decode_entry(fields: dict[str, str]) -> Event:
    """Rebuild an :class:`Event` from XADD fields."""
    try:
        occurred = datetime.fromisoformat(fields["occurred_at"])
    except (KeyError, ValueError):
        occurred = datetime.now(UTC)
    try:
        payload = json.loads(fields.get("payload", "{}"))
    except json.JSONDecodeError:
        payload = {}
    return Event(
        event_id=uuid4(),
        timestamp=occurred,
        event_type=f"{REMOTE_TYPE_PREFIX}{fields.get('type', 'unknown')}",
        payload=payload if isinstance(payload, dict) else {"value": payload},
    )


class RedisEventBridge:
    """Mirrors local domain events to Redis Streams and vice versa."""

    def __init__(
        self,
        bus: EventBus,
        redis_client: BridgeRedis,
        *,
        publish_stream: str = "hermesx:events",
        subscribe_stream: str = "omnitrader:events",
        read_block_ms: int = 5000,
    ) -> None:
        self._bus = bus
        self._redis = redis_client
        self._publish_stream = publish_stream
        self._subscribe_stream = subscribe_stream
        self._read_block_ms = read_block_ms
        self._reader_task: asyncio.Task[Any] | None = None
        self._last_id = "$"
        self._running = False

    # --- lifecycle ---------------------------------------------------------

    async def start(self) -> bool:
        """Start mirroring. Returns False when Redis is unreachable."""
        try:
            await self._redis.ping()
        except Exception as exc:
            logger.warning("Event bridge disabled — Redis unavailable: %s", exc)
            return False

        self._bus.subscribe_all(self._on_local_event)
        # Read from the beginning of the trimmed stream so events published
        # while we were down are still seen; XADD caps growth via MAXLEN.
        self._last_id = "0"
        self._reader_task = spawn_background_task(self._read_loop())
        self._running = True
        logger.info(
            "Event bridge started: publish=%s subscribe=%s",
            self._publish_stream,
            self._subscribe_stream,
        )
        return True

    async def stop(self) -> None:
        """Stop mirroring and cancel the reader task."""
        self._running = False
        self._bus.unsubscribe_all(self._on_local_event)
        if self._reader_task is not None:
            self._reader_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._reader_task
            self._reader_task = None
        logger.info("Event bridge stopped")

    @property
    def running(self) -> bool:
        return self._running

    # --- internals ---------------------------------------------------------

    async def _on_local_event(self, event: Event) -> None:
        """Wildcard handler: forward every local event to our stream."""
        if not self._running:
            return
        try:
            await self._redis.xadd(
                self._publish_stream,
                encode_event(event),
                maxlen=10_000,
                approximate=True,
            )
        except Exception:
            logger.exception("Failed to mirror event %s", event.event_type)

    async def _read_loop(self) -> None:
        """Consume the remote stream and republish onto the local bus."""
        while self._running:
            try:
                entries = await self._redis.xread(
                    {self._subscribe_stream: self._last_id},
                    count=100,
                    block=self._read_block_ms,
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Event bridge read failed, retrying: %s", exc)
                await asyncio.sleep(2.0)
                continue

            for _stream, messages in entries or []:
                for entry_id, fields in messages:
                    self._last_id = entry_id if isinstance(entry_id, str) else entry_id.decode()
                    decoded = {
                        (k.decode() if isinstance(k, bytes) else k): (
                            v.decode() if isinstance(v, bytes) else v
                        )
                        for k, v in fields.items()
                    }
                    if decoded.get("source") == HERMES_SOURCE:
                        continue  # loop guard — never re-publish our own echoes
                    await self._bus.publish(decode_entry(decoded))

            if not entries:
                # A blocking XREAD parks server-side, but non-blocking backends
                # return immediately; yield so we never starve the loop.
                await asyncio.sleep(0.05)
