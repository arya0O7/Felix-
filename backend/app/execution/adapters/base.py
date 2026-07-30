"""Base Broker Adapter Abstract Interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.shared.contracts.execution import (
    BrokerAccountStatus,
    ExecutionOrder,
    ExecutionPosition,
)


class BaseBrokerAdapter(ABC):
    """Abstract interface for all Hermes X broker adapters."""

    @abstractmethod
    async def connect(self) -> bool:
        """Connect to the broker."""
        pass

    @abstractmethod
    async def disconnect(self) -> bool:
        """Disconnect from the broker."""
        pass

    @abstractmethod
    async def place_order(self, order: ExecutionOrder) -> tuple[ExecutionOrder, bool]:
        """Place a broker order."""
        pass

    @abstractmethod
    async def modify_order(
        self, order_id: str, stop_loss: float | None = None, take_profit: float | None = None
    ) -> bool:
        """Modify an active broker order."""
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending broker order."""
        pass

    @abstractmethod
    async def get_positions(self) -> list[ExecutionPosition]:
        """Get live open positions from broker."""
        pass

    @abstractmethod
    async def get_account_status(self) -> BrokerAccountStatus:
        """Get live account status from broker."""
        pass
