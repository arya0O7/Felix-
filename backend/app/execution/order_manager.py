"""Execution Order Manager for Phase 14 MT5 Execution Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.execution import ExecutionOrder

logger = logging.getLogger(__name__)


class ExecutionOrderManager:
    """Manages idempotent order routing and duplicate request prevention."""

    def __init__(self) -> None:
        self._processed_idempotency_keys: set[str] = set()
        self._orders: dict[str, ExecutionOrder] = {}

    def is_duplicate(self, idempotency_key: str) -> bool:
        """Check if order request with idempotency key was already processed."""
        return idempotency_key in self._processed_idempotency_keys

    def register_order(self, order: ExecutionOrder) -> ExecutionOrder:
        """Register order and mark idempotency key as processed."""
        self._processed_idempotency_keys.add(order.idempotency_key)
        self._orders[order.order_id] = order
        logger.info("Registered ExecutionOrder %s (Key: %s)", order.order_id, order.idempotency_key)
        return order

    def get_order(self, order_id: str) -> ExecutionOrder | None:
        """Fetch registered order by ID."""
        return self._orders.get(order_id)
