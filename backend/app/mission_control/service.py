"""Mission Control Service — Facade for Phase 16 Operations Platform.

Unifies MissionControlEngine, MissionControlRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.mission_control.engine import MissionControlEngine
from app.mission_control.repository import MissionControlRepository
from app.shared.contracts.mission_control import (
    AlertSeverity,
    ConfigVersionItem,
    DashboardOverview,
    ReportItem,
    SystemAlert,
    SystemHealthStatus,
    UserItem,
)

logger = logging.getLogger(__name__)


class MissionControlService:
    """Service facade for operations platform management."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = MissionControlEngine(event_bus=event_bus)
        self.repository = MissionControlRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def get_health(self) -> SystemHealthStatus:
        """Get system health."""
        return self.engine.get_health()

    async def raise_alert(self, severity: AlertSeverity | str, title: str, message: str, engine: str) -> SystemAlert:
        """Raise alert."""
        alert = self.engine.raise_alert(severity=severity, title=title, message=message, engine=engine)
        await self.repository.save_alert(alert)
        return alert

    async def acknowledge_alert(self, alert_id: str, operator_name: str = "operator") -> SystemAlert | None:
        """Acknowledge alert."""
        alert = self.engine.acknowledge_alert(alert_id=alert_id, operator_name=operator_name)
        if alert:
            await self.repository.save_alert(alert)
        return alert

    async def list_alerts(self, severity: str | None = None, acknowledged: bool | None = None, limit: int = 100) -> list[SystemAlert]:
        """List alerts."""
        return self.engine.alert_center.list_alerts(severity=severity, acknowledged=acknowledged, limit=limit)

    async def save_configuration(self, scope: str, parameters: dict[str, Any], author: str = "admin", description: str = "") -> ConfigVersionItem:
        """Save new configuration version."""
        item = self.engine.save_configuration(scope=scope, parameters=parameters, author=author, description=description)
        await self.repository.save_config_version(item)
        return item

    async def rollback_configuration(self, scope: str, target_version_number: int, author: str = "admin") -> ConfigVersionItem | None:
        """Rollback configuration to target version."""
        item = self.engine.rollback_configuration(scope=scope, target_version_number=target_version_number, author=author)
        if item:
            await self.repository.save_config_version(item)
        return item

    async def get_dashboard(self) -> DashboardOverview:
        """Get dashboard overview."""
        return self.engine.get_dashboard()

    async def list_users(self) -> list[UserItem]:
        """List users."""
        return self.engine.user_manager.list_users()

    async def generate_report(self, report_type: str = "Daily", date_range: str = "2026-07-20") -> ReportItem:
        """Generate operational report."""
        return self.engine.generate_report(report_type=report_type, date_range=date_range)

    async def list_reports(self) -> list[ReportItem]:
        """List reports."""
        return self.engine.reporting_engine.list_reports()
