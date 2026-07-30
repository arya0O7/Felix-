"""Alert Center for Phase 16 Mission Control."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.mission_control import AlertSeverity, SystemAlert

logger = logging.getLogger(__name__)


class AlertCenter:
    """Manages system alerts and operator acknowledgements."""

    def __init__(self) -> None:
        self._alerts: dict[str, SystemAlert] = {
            "alert-init-1": SystemAlert(
                alert_id="alert-init-1",
                severity=AlertSeverity.INFO,
                title="System Initialized",
                message="Hermes X Mission Control service initialized cleanly.",
                engine="MissionControl",
                acknowledged=True,
                acknowledged_by="system",
            )
        }

    def raise_alert(
        self, severity: AlertSeverity | str, title: str, message: str, engine: str
    ) -> SystemAlert:
        """Raise a new system alert."""
        alert = SystemAlert(
            severity=severity,
            title=title,
            message=message,
            engine=engine,
            acknowledged=False,
            created_at=clock.now(),
        )
        self._alerts[alert.alert_id] = alert
        logger.info("Raised %s Alert [%s]: %s", alert.severity, alert.engine, alert.title)
        return alert

    def acknowledge_alert(self, alert_id: str, operator_name: str = "operator") -> SystemAlert | None:
        """Acknowledge an active alert."""
        alert = self._alerts.get(alert_id)
        if not alert:
            return None

        data = alert.model_dump()
        data["acknowledged"] = True
        data["acknowledged_by"] = operator_name
        updated = SystemAlert(**data)

        self._alerts[alert_id] = updated
        logger.info("Alert %s acknowledged by %s", alert_id, operator_name)
        return updated

    def list_alerts(
        self, severity: str | None = None, acknowledged: bool | None = None, limit: int = 100
    ) -> list[SystemAlert]:
        """List active/historical alerts."""
        results = list(self._alerts.values())
        if severity:
            results = [a for a in results if str(a.severity) == severity]
        if acknowledged is not None:
            results = [a for a in results if a.acknowledged == acknowledged]
        return sorted(results, key=lambda a: a.created_at, reverse=True)[:limit]
