"""
Delivery router — fan-out notifications to configured channels.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from omnitrader.delivery.channels import ConsoleChannel, DeliveryChannel
from omnitrader.events.schemas import EventEnvelope

log = logging.getLogger(__name__)


class DeliveryRouter:
    """Routes notifications to multiple channels based on severity."""

    def __init__(self) -> None:
        self._channels: List[DeliveryChannel] = []
        self.add_channel(ConsoleChannel())

    def add_channel(self, channel: DeliveryChannel) -> None:
        self._channels.append(channel)

    def remove_channel(self, name: str) -> bool:
        before = len(self._channels)
        self._channels = [c for c in self._channels if c.name != name]
        return len(self._channels) < before

    def notify(
        self,
        title: str,
        body: str,
        severity: str = "info",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, bool]:
        results: Dict[str, bool] = {}
        for channel in self._channels:
            if channel.should_deliver(severity):
                try:
                    results[channel.name] = channel.notify(title, body, severity, metadata)
                except Exception as exc:
                    log.error(f"Channel {channel.name} failed: {exc}")
                    results[channel.name] = False
        return results

    def notify_event(self, event: EventEnvelope) -> Dict[str, bool]:
        title_map = {
            "ORDER_SUBMITTED": ("Order Submitted", "info"),
            "ORDER_FILLED": ("Order Filled", "info"),
            "ORDER_REJECTED": ("Order Rejected", "warning"),
            "RISK_ALERT": ("Risk Alert", "critical"),
            "SIGNAL_GENERATED": ("Signal Generated", "info"),
            "DECISION_MADE": ("Decision Made", "info"),
            "SYSTEM_HEARTBEAT": ("System Heartbeat", "debug"),
        }
        title, severity = title_map.get(event.event_type.value, (event.event_type.value, "info"))
        body_parts = [f"{k}: {event.payload[k]}" for k in ("ticker", "direction", "confidence", "reason", "error") if k in event.payload]
        body = "\n".join(body_parts) if body_parts else str(event.payload)[:200]
        return self.notify(title, body, severity, metadata={"event_id": event.event_id, "event_type": event.event_type.value})

    @property
    def channel_names(self) -> List[str]:
        return [c.name for c in self._channels]

    @property
    def stats(self) -> Dict[str, Any]:
        return {
            "channels": self.channel_names,
            "enabled": [c.name for c in self._channels if c.enabled],
            "disabled": [c.name for c in self._channels if not c.enabled],
        }


_default_router: Optional[DeliveryRouter] = None


def get_delivery_router() -> DeliveryRouter:
    global _default_router
    if _default_router is None:
        _default_router = DeliveryRouter()
    return _default_router
