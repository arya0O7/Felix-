"""Strategy Lifecycle Manager.

Enforces state machine transition rules for execution strategies.
"""

from __future__ import annotations

from enum import Enum
import logging
from typing import Any

from app.core import clock
from app.shared.contracts.strategy import StrategyItem, StrategyLifecycleStatus

logger = logging.getLogger(__name__)


class StrategyLifecycleManager:
    """Manages state transitions and validity checks for strategy items."""

    VALID_TRANSITIONS: dict[str, set[str]] = {
        StrategyLifecycleStatus.PLANNED.value: {
            StrategyLifecycleStatus.ACTIVE.value,
            StrategyLifecycleStatus.PENDING.value,
            StrategyLifecycleStatus.CANCELLED.value,
            StrategyLifecycleStatus.EXPIRED.value,
        },
        StrategyLifecycleStatus.PENDING.value: {
            StrategyLifecycleStatus.ACTIVE.value,
            StrategyLifecycleStatus.CANCELLED.value,
            StrategyLifecycleStatus.EXPIRED.value,
        },
        StrategyLifecycleStatus.ACTIVE.value: {
            StrategyLifecycleStatus.MODIFIED.value,
            StrategyLifecycleStatus.COMPLETED.value,
            StrategyLifecycleStatus.CANCELLED.value,
            StrategyLifecycleStatus.EXPIRED.value,
        },
        StrategyLifecycleStatus.MODIFIED.value: {
            StrategyLifecycleStatus.ACTIVE.value,
            StrategyLifecycleStatus.COMPLETED.value,
            StrategyLifecycleStatus.CANCELLED.value,
            StrategyLifecycleStatus.EXPIRED.value,
        },
        StrategyLifecycleStatus.COMPLETED.value: set(),
        StrategyLifecycleStatus.CANCELLED.value: set(),
        StrategyLifecycleStatus.EXPIRED.value: set(),
    }

    def transition(
        self, strategy: StrategyItem, target_status: StrategyLifecycleStatus | str, reason: str | None = None
    ) -> StrategyItem:
        """Execute a validated state transition on a strategy item."""
        current_status = (
            strategy.status.value if isinstance(strategy.status, Enum) else str(strategy.status)
        )
        target_str = (
            target_status.value if isinstance(target_status, Enum) else str(target_status)
        )

        if target_str == current_status:
            return strategy

        allowed = self.VALID_TRANSITIONS.get(current_status, set())
        if target_str not in allowed:
            raise ValueError(
                f"Invalid strategy lifecycle transition from '{current_status}' to '{target_str}'. "
                f"Allowed transitions: {sorted(list(allowed))}"
            )

        data = strategy.model_dump()
        data["status"] = target_str
        data["updated_at"] = clock.now()

        if reason:
            data["execution_rules"] = list(data.get("execution_rules", [])) + [f"Status transition: {reason}"]

        logger.info(
            "Strategy %s transitioned from %s to %s (reason: %s)",
            strategy.strategy_id,
            current_status,
            target_str,
            reason,
        )

        return StrategyItem(**data)
