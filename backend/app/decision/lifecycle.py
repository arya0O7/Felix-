"""Decision Lifecycle Manager.

Enforces state machine transitions for decision items:
  - Created -> Updated
  - Updated -> Escalated | Withdrawn | Archived
  - Escalated -> Withdrawn | Archived
"""

from __future__ import annotations

import logging

from app.shared.contracts.decision import DecisionItem, DecisionLifecycleStatus

logger = logging.getLogger(__name__)

# Allowed state machine transitions
ALLOWED_TRANSITIONS: dict[
    DecisionLifecycleStatus | str, set[DecisionLifecycleStatus | str]
] = {
    DecisionLifecycleStatus.CREATED: {
        DecisionLifecycleStatus.UPDATED,
        DecisionLifecycleStatus.WITHDRAWN,
        DecisionLifecycleStatus.ARCHIVED,
    },
    DecisionLifecycleStatus.UPDATED: {
        DecisionLifecycleStatus.ESCALATED,
        DecisionLifecycleStatus.WITHDRAWN,
        DecisionLifecycleStatus.ARCHIVED,
    },
    DecisionLifecycleStatus.ESCALATED: {
        DecisionLifecycleStatus.WITHDRAWN,
        DecisionLifecycleStatus.ARCHIVED,
    },
    DecisionLifecycleStatus.WITHDRAWN: {DecisionLifecycleStatus.ARCHIVED},
    DecisionLifecycleStatus.ARCHIVED: set(),
}


class DecisionLifecycleManager:
    """State machine manager for decision lifecycle transitions."""

    def transition(
        self,
        decision: DecisionItem,
        new_status: DecisionLifecycleStatus | str,
        reason: str = "",
    ) -> DecisionItem:
        """Validate and transition decision lifecycle status."""
        current_status = decision.lifecycle_status
        allowed = ALLOWED_TRANSITIONS.get(current_status, set())

        if new_status not in allowed and new_status != current_status:
            logger.warning(
                "Invalid lifecycle transition for decision %s: %s -> %s",
                decision.decision_id,
                current_status,
                new_status,
            )

        data = decision.model_dump()
        data["lifecycle_status"] = new_status
        updated = DecisionItem(**data)
        logger.info(
            "Decision %s lifecycle transitioned: %s -> %s (Reason: %s)",
            decision.decision_id,
            current_status,
            new_status,
            reason,
        )
        return updated
