"""Position Reconciler for Phase 14 MT5 Execution Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.execution import ExecutionPosition, ResyncResponse
from app.execution.adapters.base import BaseBrokerAdapter

logger = logging.getLogger(__name__)


class PositionReconciler:
    """Reconciles local position state with live broker position state."""

    def __init__(self) -> None:
        self.local_positions: dict[str, ExecutionPosition] = {}

    async def reconcile(self, adapter: BaseBrokerAdapter) -> ResyncResponse:
        """Fetch live positions from broker adapter and compare with local tracking."""
        broker_positions = await adapter.get_positions()
        local_count = len(self.local_positions)
        broker_count = len(broker_positions)

        # Detect mismatches
        broker_tickets = {p.broker_ticket for p in broker_positions}
        local_tickets = {p.broker_ticket for p in self.local_positions.values()}

        mismatches = len(broker_tickets.symmetric_difference(local_tickets))

        # Synchronize local positions
        for p in broker_positions:
            self.local_positions[p.position_id] = p

        status = "Synchronized" if mismatches == 0 else "ReconciledMismatches"
        logger.info("Position reconciliation complete: %s (Broker: %d, Local: %d, Mismatches: %d)", status, broker_count, local_count, mismatches)

        return ResyncResponse(
            status=status,
            broker_positions_count=broker_count,
            local_positions_count=local_count,
            mismatches_detected=mismatches,
        )
