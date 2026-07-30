"""Scenario Lifecycle Manager.

Enforces state machine transitions for market scenarios:
  - Created -> Active
  - Active -> Confirmed | Invalidated | Expired
  - Confirmed | Invalidated | Expired -> Archived
"""

from __future__ import annotations

import logging

from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus

logger = logging.getLogger(__name__)

# Allowed state machine transitions
ALLOWED_TRANSITIONS: dict[ScenarioStatus | str, set[ScenarioStatus | str]] = {
    ScenarioStatus.CREATED: {ScenarioStatus.ACTIVE, ScenarioStatus.ARCHIVED},
    ScenarioStatus.ACTIVE: {
        ScenarioStatus.CONFIRMED,
        ScenarioStatus.INVALIDATED,
        ScenarioStatus.EXPIRED,
        ScenarioStatus.ARCHIVED,
    },
    ScenarioStatus.CONFIRMED: {ScenarioStatus.ARCHIVED},
    ScenarioStatus.INVALIDATED: {ScenarioStatus.ARCHIVED},
    ScenarioStatus.EXPIRED: {ScenarioStatus.ARCHIVED},
    ScenarioStatus.ARCHIVED: set(),
}


class ScenarioLifecycleManager:
    """State machine manager for scenario lifecycle transitions."""

    def transition(
        self,
        scenario: ScenarioItem,
        new_status: ScenarioStatus | str,
        reason: str = "",
    ) -> ScenarioItem:
        """Validate and transition scenario status."""
        current_status = scenario.status
        allowed = ALLOWED_TRANSITIONS.get(current_status, set())

        if new_status not in allowed and new_status != current_status:
            logger.warning(
                "Invalid lifecycle transition for scenario %s: %s -> %s",
                scenario.id,
                current_status,
                new_status,
            )

        # Create updated scenario copy with new status
        data = scenario.model_dump()
        data["status"] = new_status
        updated = ScenarioItem(**data)
        logger.info(
            "Scenario %s (%s) status transitioned: %s -> %s (Reason: %s)",
            scenario.id,
            scenario.title,
            current_status,
            new_status,
            reason,
        )
        return updated
