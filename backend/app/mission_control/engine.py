"""Phase 16 Mission Control Engine Core.

Central operating engine integrating system health, alert center, versioned configuration,
user RBAC management, operational reporting, and dashboard aggregation.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.mission_control import (
    AlertSeverity,
    ConfigVersionItem,
    DashboardOverview,
    ReportItem,
    SystemAlert,
    SystemHealthStatus,
    UserItem,
    UserRole,
)
from app.mission_control.alerts import AlertCenter
from app.mission_control.config_manager import ConfigurationCenter
from app.mission_control.dashboard import DashboardManager
from app.mission_control.health import SystemHealthMonitor
from app.mission_control.reporting import ReportingEngine
from app.mission_control.users import UserManager

logger = logging.getLogger(__name__)


class MissionControlEngine:
    """Core Mission Control Engine."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.health_monitor = SystemHealthMonitor()
        self.alert_center = AlertCenter()
        self.config_center = ConfigurationCenter()
        self.user_manager = UserManager()
        self.reporting_engine = ReportingEngine()
        self.dashboard_manager = DashboardManager()

    def get_health(self) -> SystemHealthStatus:
        """Get system health status."""
        return self.health_monitor.collect_health_status()

    def raise_alert(
        self, severity: AlertSeverity | str, title: str, message: str, engine: str
    ) -> SystemAlert:
        """Raise system alert and publish event."""
        alert = self.alert_center.raise_alert(severity=severity, title=title, message=message, engine=engine)
        self._publish_event(DomainEventType.SYSTEM_ALERT_RAISED, {"alert_id": alert.alert_id, "title": alert.title})
        return alert

    def acknowledge_alert(self, alert_id: str, operator_name: str = "operator") -> SystemAlert | None:
        """Acknowledge system alert and publish event."""
        alert = self.alert_center.acknowledge_alert(alert_id=alert_id, operator_name=operator_name)
        if alert:
            self._publish_event(DomainEventType.SYSTEM_ALERT_ACKNOWLEDGED, {"alert_id": alert_id, "by": operator_name})
        return alert

    def save_configuration(
        self, scope: str, parameters: dict[str, Any], author: str = "admin", description: str = ""
    ) -> ConfigVersionItem:
        """Save a new versioned configuration and publish event."""
        config_item = self.config_center.save_config(scope=scope, parameters=parameters, author=author, description=description)
        self._publish_event(DomainEventType.CONFIG_CHANGED, {"scope": scope, "version_number": config_item.version_number})
        return config_item

    def rollback_configuration(self, scope: str, target_version_number: int, author: str = "admin") -> ConfigVersionItem | None:
        """Rollback configuration to historical version number."""
        config_item = self.config_center.rollback_config(scope=scope, target_version_number=target_version_number, author=author)
        if config_item:
            self._publish_event(DomainEventType.CONFIG_ROLLED_BACK, {"scope": scope, "target_version_number": target_version_number})
        return config_item

    def get_dashboard(self) -> DashboardOverview:
        """Get dashboard overview."""
        active_alerts = len(self.alert_center.list_alerts(acknowledged=False))
        return self.dashboard_manager.get_dashboard_overview(active_alerts_count=active_alerts)

    def generate_report(self, report_type: str = "Daily", date_range: str = "2026-07-20") -> ReportItem:
        """Generate operational report and publish event."""
        report = self.reporting_engine.generate_report(report_type=report_type, date_range=date_range)
        self._publish_event(DomainEventType.REPORT_GENERATED, {"report_id": report.report_id, "type": report_type})
        return report

    def _publish_event(self, event_type: DomainEventType | str, payload: dict[str, Any]) -> None:
        if not self.event_bus:
            return
        event = Event(event_type=event_type, payload=payload)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
