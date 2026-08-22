"""Mission Control Domain Event Handlers.

Subscribes to system events across all engines and generates system alerts automatically.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.mission_control.service import MissionControlService
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.mission_control import AlertSeverity

logger = logging.getLogger(__name__)


def register_mission_control_event_handlers(
    event_bus: EventBus, mc_service: MissionControlService
) -> None:
    """Subscribe event handlers for automatic alert generation."""

    async def _on_risk_veto(event: Event) -> None:
        try:
            payload = event.payload or {}
            candidate_id = payload.get("candidate_id", "unknown")
            await mc_service.raise_alert(
                severity=AlertSeverity.WARNING,
                title="Risk Committee Veto",
                message=f"Trade candidate {candidate_id} was vetoed by Risk Committee policy.",
                engine="RiskCommittee",
            )
        except Exception as err:
            logger.exception("Failed to process RISK_VETO in alert handler: %s", err)

    async def _on_execution_failed(event: Event) -> None:
        try:
            payload = event.payload or {}
            order_id = payload.get("order_id", "unknown")
            err = payload.get("error", "Unknown execution failure")
            await mc_service.raise_alert(
                severity=AlertSeverity.CRITICAL,
                title="Execution Failure",
                message=f"Order {order_id} failed execution: {err}",
                engine="ExecutionEngine",
            )
        except Exception as err:
            logger.exception("Failed to process EXECUTION_FAILED in alert handler: %s", err)

    event_bus.subscribe(DomainEventType.RISK_POLICY_TRIGGERED, _on_risk_veto)
    event_bus.subscribe(DomainEventType.EXECUTION_FAILED, _on_execution_failed)
