"""Broker Service — orchestration facade for XM MT5 integration (Phase 21)."""

from __future__ import annotations

import logging
from typing import Any

from app.broker.adapters.mt5 import XMMT5Adapter
from app.broker.contracts.broker import (
    BrokerAccountInfo,
    BrokerConfig,
    BrokerHealth,
    BrokerMetrics,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerPosition,
    BrokerSymbol,
    BrokerTick,
)
from app.broker.events import BrokerEventPublisher

logger = logging.getLogger(__name__)

# Global service instance
_service: BrokerService | None = None


def get_broker_service() -> BrokerService:
    assert _service is not None, "BrokerService not initialized"
    return _service


def set_broker_service(svc: BrokerService) -> None:
    global _service
    _service = svc


class BrokerService:
    """Facade for MT5 XM broker operations."""

    def __init__(self, event_bus: Any) -> None:
        self._publisher = BrokerEventPublisher(event_bus)
        self.adapter = XMMT5Adapter(self._publisher)

    async def initialize(self) -> bool:
        """Load config and connect to broker."""
        try:
            self.adapter.load_config_from_env()
            logger.info("Broker config loaded (login hidden)")
            return True
        except ValueError as e:
            logger.error("Broker init failed: %s", e)
            raise

    async def connect(self) -> bool:
        return await self.adapter.connect()

    async def disconnect(self) -> bool:
        return await self.adapter.disconnect()

    async def get_account(self) -> BrokerAccountInfo | None:
        return await self.adapter.get_account()

    async def get_symbols(self) -> list[BrokerSymbol]:
        return await self.adapter.get_symbols()

    async def get_positions(self) -> list[BrokerPosition]:
        return await self.adapter.get_positions()

    async def get_tick(self, symbol: str) -> BrokerTick | None:
        return await self.adapter.get_tick(symbol)

    async def get_candles(self, symbol: str, timeframe: int = 15,
                          count: int = 100) -> list[dict]:
        return await self.adapter.get_candles(symbol, timeframe, count)

    async def place_order(self, request: BrokerOrderRequest) -> BrokerOrderResult:
        return await self.adapter.place_order(request)

    async def cancel_order(self, ticket: int) -> bool:
        return await self.adapter.cancel_order(ticket)

    async def modify_position(self, ticket: int, sl: float | None = None,
                              tp: float | None = None) -> bool:
        return await self.adapter.modify_position(ticket, sl, tp)

    def get_health(self) -> BrokerHealth:
        return self.adapter.get_health()

    def get_metrics(self) -> BrokerMetrics:
        return self.adapter.get_metrics()

    async def resync(self) -> dict:
        return await self.adapter.resync()
