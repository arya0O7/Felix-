"""Broker event definitions and publisher (Phase 21)."""

from __future__ import annotations

from typing import Any

from app.events.bus import Event, EventBus


class BrokerEventType:
    CONNECTED = "broker.connected"
    DISCONNECTED = "broker.disconnected"
    RECONNECTED = "broker.reconnected"
    ACCOUNT_UPDATED = "broker.account_updated"
    SYMBOL_UPDATED = "broker.symbol_updated"
    ORDER_CREATED = "broker.order_created"
    ORDER_UPDATED = "broker.order_updated"
    ORDER_FILLED = "broker.order_filled"
    POSITION_UPDATED = "broker.position_updated"
    ERROR = "broker.error"
    TICK_RECEIVED = "broker.tick_received"
    NEW_CANDLE = "broker.new_candle"


class BrokerEventPublisher:
    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus

    async def publish_connected(self, login: int, server: str) -> None:
        await self._bus.publish(Event(
            event_type=BrokerEventType.CONNECTED,
            payload={"login": login, "server": server},
        ))

    async def publish_disconnected(self, reason: str | None = None) -> None:
        await self._bus.publish(Event(
            event_type=BrokerEventType.DISCONNECTED,
            payload={"reason": reason},
        ))

    async def publish_account_updated(self, account: dict[str, Any]) -> None:
        await self._bus.publish(Event(
            event_type=BrokerEventType.ACCOUNT_UPDATED,
            payload=account,
        ))

    async def publish_order_filled(self, order: dict[str, Any]) -> None:
        await self._bus.publish(Event(
            event_type=BrokerEventType.ORDER_FILLED,
            payload=order,
        ))

    async def publish_error(self, error: str, details: dict | None = None) -> None:
        await self._bus.publish(Event(
            event_type=BrokerEventType.ERROR,
            payload={"error": error, "details": details or {}},
        ))
