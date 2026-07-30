"""Market Intelligence Event Definitions."""

from __future__ import annotations

from typing import Any

from app.events.bus import Event, EventBus


class MarketIntelligenceEventType:
    ECONOMIC_EVENT_UPDATED = "intelligence.economic_event_updated"
    MARKET_HOLIDAY_UPDATED = "intelligence.market_holiday_updated"
    CENTRAL_BANK_EVENT = "intelligence.central_bank_event"
    VOLATILITY_INDEX_UPDATED = "intelligence.volatility_index_updated"
    MARKET_STATUS_CHANGED = "intelligence.market_status_changed"
    COT_REPORT_UPDATED = "intelligence.cot_report_updated"
    BOND_YIELD_UPDATED = "intelligence.bond_yield_updated"
    SOURCE_HEALTH_CHANGED = "intelligence.source_health_changed"


class MarketIntelligenceEventPublisher:
    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_economic_event(self, event_id: str, currency: str, name: str,
                                     impact: str, event_time: str) -> None:
        await self._event_bus.publish(Event(
            event_type=MarketIntelligenceEventType.ECONOMIC_EVENT_UPDATED,
            payload={"event_id": event_id, "currency": currency,
                     "event_name": name, "impact_level": impact,
                     "event_time": event_time},
        ))

    async def publish_market_status(self, exchange: str, symbol: str,
                                    is_open: bool, reason: str | None = None) -> None:
        await self._event_bus.publish(Event(
            event_type=MarketIntelligenceEventType.MARKET_STATUS_CHANGED,
            payload={"exchange": exchange, "symbol": symbol,
                     "is_open": is_open, "reason": reason},
        ))

    async def publish_volatility(self, symbol: str, value: float) -> None:
        await self._event_bus.publish(Event(
            event_type=MarketIntelligenceEventType.VOLATILITY_INDEX_UPDATED,
            payload={"symbol": symbol, "value": value},
        ))

    async def publish_source_health(self, source_id: str, status: str) -> None:
        await self._event_bus.publish(Event(
            event_type=MarketIntelligenceEventType.SOURCE_HEALTH_CHANGED,
            payload={"source_id": source_id, "status": status},
        ))
