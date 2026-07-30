"""Mission Control Repository for Phase 16 Operations Platform."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.mission_control import (
    ConfigVersionModel,
    DashboardLayoutModel,
    ReportMetadataModel,
    SystemAlertModel,
    UserModel,
)
from app.shared.contracts.mission_control import (
    ConfigVersionItem,
    ReportItem,
    SystemAlert,
    UserItem,
)

logger = logging.getLogger(__name__)


class MissionControlRepository:
    """Async database repository for Mission Control alerts, configs, users, and reports."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_alerts: dict[str, SystemAlert] = {}
        self._memory_configs: dict[str, list[ConfigVersionItem]] = {}
        self._memory_users: dict[str, UserItem] = {}

    async def save_alert(self, alert: SystemAlert) -> SystemAlert:
        """Persist alert."""
        self._memory_alerts[alert.alert_id] = alert
        if self.session:
            try:
                sev_str = alert.severity.value if hasattr(alert.severity, "value") else str(alert.severity)
                db_model = SystemAlertModel(
                    alert_id=alert.alert_id,
                    severity=sev_str,
                    title=alert.title,
                    message=alert.message,
                    engine=alert.engine,
                    acknowledged=alert.acknowledged,
                    acknowledged_by=alert.acknowledged_by,
                    created_at=alert.created_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save alert in DB: %s", err)
        return alert

    async def save_config_version(self, item: ConfigVersionItem) -> ConfigVersionItem:
        """Persist versioned configuration."""
        self._memory_configs.setdefault(item.scope, []).append(item)
        if self.session:
            try:
                db_model = ConfigVersionModel(
                    version_id=item.version_id,
                    scope=item.scope,
                    version_number=item.version_number,
                    parameters_json=item.parameters,
                    author=item.author,
                    description=item.description,
                    created_at=item.created_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save config version in DB: %s", err)
        return item
