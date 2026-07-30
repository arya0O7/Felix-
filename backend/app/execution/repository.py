"""Execution Repository for Phase 14 MT5 Execution Engine."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.execution import (
    BrokerResponseLogModel,
    ExecutionErrorLogModel,
    ExecutionOrderModel,
    ExecutionPositionModel,
    SyncHistoryModel,
)
from app.shared.contracts.execution import (
    ExecutionOrder,
    ExecutionPosition,
    ResyncResponse,
)

logger = logging.getLogger(__name__)


class ExecutionRepository:
    """Async database repository for broker execution orders, positions, and logs."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_orders: dict[str, ExecutionOrder] = {}
        self._memory_positions: dict[str, ExecutionPosition] = {}

    async def save_order(self, order: ExecutionOrder) -> ExecutionOrder:
        """Persist order."""
        self._memory_orders[order.order_id] = order

        if self.session:
            try:
                bt_str = order.broker_type.value if hasattr(order.broker_type, "value") else str(order.broker_type)
                st_str = order.status.value if hasattr(order.status, "value") else str(order.status)

                db_model = ExecutionOrderModel(
                    order_id=order.order_id,
                    idempotency_key=order.idempotency_key,
                    broker_type=bt_str,
                    broker_ticket=order.broker_ticket,
                    strategy_id=order.strategy_id,
                    decision_id=order.decision_id,
                    symbol=order.symbol,
                    side=order.side,
                    order_type=order.order_type,
                    requested_price=order.requested_price,
                    filled_price=order.filled_price,
                    quantity_lots=order.quantity_lots,
                    stop_loss=order.stop_loss,
                    take_profit=order.take_profit,
                    status=st_str,
                    retry_count=order.retry_count,
                    error_message=order.error_message,
                    created_at=order.created_at,
                    updated_at=order.updated_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save execution order in DB: %s", err)

        return order

    async def save_position(self, position: ExecutionPosition) -> ExecutionPosition:
        """Persist position."""
        self._memory_positions[position.position_id] = position
        return position

    async def list_orders(self, status: str | None = None, limit: int = 100) -> list[ExecutionOrder]:
        """List execution orders."""
        results = list(self._memory_orders.values())
        if status:
            results = [
                o for o in results
                if (o.status.value if hasattr(o.status, "value") else str(o.status)) == status
            ]
        return sorted(results, key=lambda o: o.created_at, reverse=True)[:limit]

    async def list_positions(self, is_open: bool | None = None, limit: int = 100) -> list[ExecutionPosition]:
        """List execution positions."""
        results = list(self._memory_positions.values())
        if is_open is not None:
            results = [p for p in results if p.is_open == is_open]
        return sorted(results, key=lambda p: p.opened_at, reverse=True)[:limit]

    async def log_sync(self, resync: ResyncResponse, broker_type: str = "MT5") -> ResyncResponse:
        """Log synchronization results."""
        if self.session:
            try:
                db_model = SyncHistoryModel(
                    broker_type=broker_type,
                    status=resync.status,
                    broker_positions_count=resync.broker_positions_count,
                    local_positions_count=resync.local_positions_count,
                    mismatches_detected=resync.mismatches_detected,
                    reconciled_at=resync.reconciled_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to log sync history in DB: %s", err)
        return resync
