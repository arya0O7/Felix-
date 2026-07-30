"""Phase 14 MT5 Execution Engine Core.

Orchestrates broker adapter routing, order placement idempotency, position reconciliation,
execution safety guards, metrics tracking, and normalized event publishing.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.execution import (
    BrokerAccountStatus,
    BrokerType,
    ExecutionMetrics,
    ExecutionOrder,
    ExecutionOrderStatus,
    ExecutionPosition,
    ResyncResponse,
)
from app.execution.adapters.base import BaseBrokerAdapter
from app.execution.adapters.mt5 import MT5Adapter
from app.execution.adapters.paper import PaperBrokerAdapter
from app.execution.metrics import ExecutionMetricsTracker
from app.execution.order_manager import ExecutionOrderManager
from app.execution.position_reconciler import PositionReconciler
from app.execution.safety import ExecutionSafetyGuard

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """Core broker execution engine."""

    def __init__(
        self,
        event_bus: EventBus | None = None,
        adapter: BaseBrokerAdapter | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.adapter = adapter or MT5Adapter()
        self.order_manager = ExecutionOrderManager()
        self.reconciler = PositionReconciler()
        self.safety_guard = ExecutionSafetyGuard()
        self.metrics_tracker = ExecutionMetricsTracker()

    def set_adapter(self, adapter: BaseBrokerAdapter) -> None:
        """Switch active broker adapter (e.g. MT5 vs Paper)."""
        self.adapter = adapter
        logger.info("ExecutionEngine switched adapter to %s", type(adapter).__name__)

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
        """Execute approved execution plan with duplicate request prevention and safety guards."""
        key = idempotency_key or f"exec-{strategy_id}-{symbol}-{requested_price}"

        if self.order_manager.is_duplicate(key):
            logger.warning("Duplicate execution request rejected for key %s", key)
            self._publish_event(DomainEventType.ORDER_REJECTED, {"idempotency_key": key, "reason": "Duplicate request"})
            raise ValueError(f"Duplicate execution request rejected for key '{key}'")

        if not self.safety_guard.can_execute():
            logger.error("Execution blocked by circuit breaker for key %s", key)
            self._publish_event(DomainEventType.EXECUTION_FAILED, {"idempotency_key": key, "reason": "Circuit breaker OPEN"})
            raise RuntimeError("Execution blocked by circuit breaker")

        order = ExecutionOrder(
            order_id=str(uuid.uuid4()),
            idempotency_key=key,
            broker_type=BrokerType.MT5 if isinstance(self.adapter, MT5Adapter) else BrokerType.PAPER,
            strategy_id=strategy_id,
            decision_id=decision_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            requested_price=requested_price,
            quantity_lots=quantity_lots,
            stop_loss=stop_loss,
            take_profit=take_profit,
            status=ExecutionOrderStatus.SUBMITTED,
        )

        self.order_manager.register_order(order)
        self._publish_event(DomainEventType.ORDER_SUBMITTED, {"order_id": order.order_id, "symbol": symbol})

        try:
            filled_order, success = await self.adapter.place_order(order)
            if success:
                self.safety_guard.record_success()
                self.metrics_tracker.record_order_result(success=True)
                self._publish_event(DomainEventType.ORDER_FILLED, {"order_id": filled_order.order_id, "filled_price": filled_order.filled_price})

                # Reconcile position
                await self.reconciler.reconcile(self.adapter)
                return filled_order
            else:
                self.safety_guard.record_failure(order.order_id, "Broker placement returned failure")
                self.metrics_tracker.record_order_result(success=False)
                self._publish_event(DomainEventType.ORDER_REJECTED, {"order_id": order.order_id, "reason": "Broker placement failed"})
                return order
        except Exception as err:
            self.safety_guard.record_failure(order.order_id, err)
            self.metrics_tracker.record_order_result(success=False)
            self._publish_event(DomainEventType.EXECUTION_FAILED, {"order_id": order.order_id, "error": str(err)})
            raise

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel pending broker order."""
        return await self.adapter.cancel_order(order_id)

    async def resync_positions(self) -> ResyncResponse:
        """Manually trigger position resynchronization and reconciliation."""
        return await self.reconciler.reconcile(self.adapter)

    async def get_account_status(self) -> BrokerAccountStatus:
        """Get live broker account status."""
        return await self.adapter.get_account_status()

    def get_metrics(self) -> ExecutionMetrics:
        """Get execution engine metrics."""
        return self.metrics_tracker.get_metrics()

    def _publish_event(self, event_type: DomainEventType | str, payload: dict[str, Any]) -> None:
        if not self.event_bus:
            return
        event = Event(event_type=event_type, payload=payload)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
