"""Paper Broker Adapter Implementation for Test Execution."""

from __future__ import annotations

import logging
import random
from typing import Any

from app.core import clock
from app.shared.contracts.execution import (
    BrokerAccountStatus,
    BrokerType,
    ExecutionOrder,
    ExecutionOrderStatus,
    ExecutionPosition,
)
from app.execution.adapters.base import BaseBrokerAdapter

logger = logging.getLogger(__name__)


class PaperBrokerAdapter(BaseBrokerAdapter):
    """Mock Paper Broker Adapter for offline test execution."""

    def __init__(self) -> None:
        self.is_connected = True
        self._positions: dict[str, ExecutionPosition] = {}

    async def connect(self) -> bool:
        self.is_connected = True
        return True

    async def disconnect(self) -> bool:
        self.is_connected = False
        return True

    async def place_order(self, order: ExecutionOrder) -> tuple[ExecutionOrder, bool]:
        ticket = random.randint(100000, 999999)
        data = order.model_dump()
        data["broker_ticket"] = ticket
        data["filled_price"] = order.requested_price
        data["status"] = ExecutionOrderStatus.FILLED
        updated = ExecutionOrder(**data)

        pos = ExecutionPosition(
            position_id=f"pos-paper-{ticket}",
            broker_ticket=ticket,
            broker_type=BrokerType.PAPER,
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            entry_price=order.requested_price,
            current_price=order.requested_price,
            quantity_lots=order.quantity_lots,
            is_open=True,
        )
        self._positions[pos.position_id] = pos
        return updated, True

    async def modify_order(
        self, order_id: str, stop_loss: float | None = None, take_profit: float | None = None
    ) -> bool:
        return True

    async def cancel_order(self, order_id: str) -> bool:
        return True

    async def get_positions(self) -> list[ExecutionPosition]:
        return list(self._positions.values())

    async def get_account_status(self) -> BrokerAccountStatus:
        return BrokerAccountStatus(
            broker_type=BrokerType.PAPER,
            connected=True,
            account_number="PAPER-MOCK-101",
            balance=100000.0,
            equity=100000.0,
        )
