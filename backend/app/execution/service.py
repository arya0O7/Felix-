"""Execution Service — Facade for Phase 14 MT5 Execution Engine.

Unifies ExecutionEngine, ExecutionRepository, and EventBus.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.execution.adapters.base import BaseBrokerAdapter
from app.execution.engine import ExecutionEngine
from app.execution.repository import ExecutionRepository
from app.shared.contracts.execution import (
    BrokerAccountStatus,
    ExecutionMetrics,
    ExecutionOrder,
    ExecutionPosition,
    ResyncResponse,
)

logger = logging.getLogger(__name__)


class ExecutionService:
    """Service facade managing broker order execution and position synchronization."""

    def __init__(
        self,
        event_bus: EventBus,
        session_factory: Callable[[], AsyncSession] | None = None,
        adapter: BaseBrokerAdapter | None = None,
    ) -> None:
        self.event_bus = event_bus
        self._session_factory = session_factory
        self.engine = ExecutionEngine(event_bus=event_bus, adapter=adapter)
        self._repository_instance: ExecutionRepository | None = None

    @asynccontextmanager
    async def _repository(self) -> AsyncIterator[ExecutionRepository]:
        """Create a repository bound to one operation's database session."""
        if self._session_factory is None:
            # Graceful degradation: reuse a single session-less repository so
            # orders stay available in memory without a database (dev/test).
            if self._repository_instance is None:
                logger.info("ExecutionService running without a session factory; using in-memory repository")
                self._repository_instance = ExecutionRepository()
            yield self._repository_instance
            return
        async with self._session_factory() as session:
            yield ExecutionRepository(session=session)

    async def execute_plan(
        self,
        strategy_id: str,
        decision_id: str,
        symbol: str,
        side: str,
        order_type: str,
        requested_price: float,
        quantity_lots: float = 1.0,
        stop_loss: float | None = None,
        take_profit: float | None = None,
        idempotency_key: str | None = None,
    ) -> ExecutionOrder:
        """Execute approved execution plan."""
        order = await self.engine.execute_plan(
            strategy_id=strategy_id,
            decision_id=decision_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            requested_price=requested_price,
            quantity_lots=quantity_lots,
            stop_loss=stop_loss,
            take_profit=take_profit,
            idempotency_key=idempotency_key,
        )
        async with self._repository() as repository:
            await repository.save_order(order)
        return order

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel broker order."""
        return await self.engine.cancel_order(order_id)

    async def resync(self) -> ResyncResponse:
        """Resynchronize and reconcile positions with broker."""
        resync_res = await self.engine.resync_positions()
        async with self._repository() as repository:
            await repository.log_sync(resync_res)
        return resync_res

    async def get_status(self) -> BrokerAccountStatus:
        """Get live broker account status."""
        return await self.engine.get_account_status()

    async def get_metrics(self) -> ExecutionMetrics:
        """Get execution engine metrics."""
        return self.engine.get_metrics()

    async def list_orders(self, status: str | None = None, limit: int = 100) -> list[ExecutionOrder]:
        """List execution orders."""
        async with self._repository() as repository:
            return await repository.list_orders(status=status, limit=limit)

    async def list_positions(self, is_open: bool | None = None, limit: int = 100) -> list[ExecutionPosition]:
        """List active broker positions."""
        memory_positions = await self.engine.adapter.get_positions()
        if memory_positions:
            return memory_positions
        async with self._repository() as repository:
            return await repository.list_positions(is_open=is_open, limit=limit)
