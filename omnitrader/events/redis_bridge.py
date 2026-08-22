"""Redis Streams event bridge — the OmniTrader side of the cross-system bus.

Mirrors OmniTrader's in-process threaded event bus with Hermes X over Redis
Streams. This module imports nothing from Hermes X (``backend/``); both sides
independently implement the same wire contract:

* Streams: ``omnitrader:events`` (publish) and ``hermesx:events`` (subscribe).
* Each entry carries: id, source, type, occurred_at, payload (JSON).
* Entries whose ``source`` equals this system's own are ignored (loop guard).

Remote Hermes X events are republished locally as ``EventType.EXTERNAL``
envelopes with the original type preserved under ``metadata["remote_type"]``.

The reader runs on a daemon thread; a blocking ``XREAD`` parks server-side so
there is no polling cost. When Redis is unreachable the bridge logs a warning
and stays inert. Enable by setting ``redis_url`` in OmniTraderConfig.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from omnitrader.core.types import EventType
from omnitrader.events.schemas import EventEnvelope

if TYPE_CHECKING:
    from omnitrader.events.bus import EventBus

log = logging.getLogger(__name__)

OT_SOURCE = "omnitrader"
HERMES_SOURCE = "hermesx"

PUBLISH_STREAM = "omnitrader:events"
SUBSCRIBE_STREAM = "hermesx:events"


def encode_envelope(envelope: EventEnvelope) -> dict[str, str]:
    """Serialize a local :class:`EventEnvelope` into XADD fields."""
    event_type = (
        envelope.event_type.value
        if hasattr(envelope.event_type, "value")
        else str(envelope.event_type)
    )
    return {
        "id": envelope.event_id,
        "source": OT_SOURCE,
        "type": event_type,
        "occurred_at": envelope.occurred_at.isoformat(),
        "payload": json.dumps(envelope.payload, default=str),
    }


def decode_entry_to_envelope(fields: dict[str, str]) -> EventEnvelope:
    """Build an EXTERNAL :class:`EventEnvelope` from remote XADD fields."""
    try:
        occurred_at = datetime.fromisoformat(fields["occurred_at"])
    except (KeyError, ValueError):
        occurred_at = datetime.now(UTC)
    try:
        payload = json.loads(fields.get("payload", "{}"))
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {"value": payload}

    return EventEnvelope(
        event_id=uuid4().hex[:12],
        event_type=EventType.EXTERNAL,
        occurred_at=occurred_at,
        producer=f"bridge:{fields.get('source', 'unknown')}",
        correlation_id=fields.get("id", ""),
        payload=payload,
        metadata={"remote_type": fields.get("type", "unknown")},
    )


class RedisEventBridge:
    """Publishes local envelopes to Redis and mirrors Hermes X events back."""

    def __init__(
        self,
        bus: EventBus,
        redis_client: Any,
        *,
        publish_stream: str = PUBLISH_STREAM,
        subscribe_stream: str = SUBSCRIBE_STREAM,
    ) -> None:
        self._bus = bus
        self._redis = redis_client
        self._publish_stream = publish_stream
        self._subscribe_stream = subscribe_stream
        self._last_id = "0"
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._running = False

    # --- lifecycle ---------------------------------------------------------

    def start(self) -> bool:
        """Start mirroring. Returns False when Redis is unreachable."""
        try:
            self._redis.ping()
        except Exception as exc:
            log.warning("Event bridge disabled — Redis unavailable: %s", exc)
            return False

        self._bus.subscribe_all(self._on_local_event)
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._read_loop, name="ot-event-bridge", daemon=True
        )
        self._thread.start()
        self._running = True
        log.info(
            "Event bridge started: publish=%s subscribe=%s",
            self._publish_stream,
            self._subscribe_stream,
        )
        return True

    def stop(self, timeout: float = 2.0) -> None:
        """Stop mirroring and join the reader thread."""
        self._running = False
        self._bus.unsubscribe_all(self._on_local_event)
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None
        log.info("Event bridge stopped")

    @property
    def running(self) -> bool:
        return self._running

    # --- internals ---------------------------------------------------------

    def _on_local_event(self, envelope: EventEnvelope) -> None:
        """Wildcard handler: forward every local envelope to our stream."""
        if not self._running:
            return
        try:
            self._redis.xadd(
                self._publish_stream,
                encode_envelope(envelope),
                maxlen=10_000,
                approximate=True,
            )
        except Exception:
            log.exception("Failed to mirror event %s", envelope.event_id)

    def _decode_fields(self, raw: dict[Any, Any]) -> dict[str, str]:
        return {
            (k.decode() if isinstance(k, bytes) else k): (
                v.decode() if isinstance(v, bytes) else v
            )
            for k, v in raw.items()
        }

    def _read_loop(self) -> None:
        """Consume the remote stream and republish onto the local bus."""
        while not self._stop_event.is_set():
            try:
                response = self._redis.xread(
                    {self._subscribe_stream: self._last_id},
                    count=100,
                    block=2000,
                )
            except Exception as exc:
                if not self._stop_event.is_set():
                    log.warning("Event bridge read failed, retrying: %s", exc)
                    self._stop_event.wait(2.0)
                continue

            for _stream, messages in response or []:
                for entry_id, raw_fields in messages:
                    self._last_id = (
                        entry_id.decode() if isinstance(entry_id, bytes) else entry_id
                    )
                    fields = self._decode_fields(raw_fields)
                    if fields.get("source") == OT_SOURCE:
                        continue  # loop guard
                    self._bus.publish(decode_entry_to_envelope(fields))
