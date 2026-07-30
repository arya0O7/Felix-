"""Configuration Center for Phase 16 Mission Control."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.mission_control import ConfigVersionItem

logger = logging.getLogger(__name__)


class ConfigurationCenter:
    """Manages versioned configuration entries and rollbacks across Hermes X engines."""

    def __init__(self) -> None:
        self._history: dict[str, list[ConfigVersionItem]] = {}
        # Initial default configs
        self.save_config("RiskPolicy", {"max_drawdown_pct": 5.0, "max_leverage": 10.0}, author="system", description="Default Risk Policy")
        self.save_config("EvidenceWeights", {"structure_weight": 0.35, "smart_money_weight": 0.40}, author="system", description="Default Evidence Weights")

    def save_config(
        self, scope: str, parameters: dict[str, Any], author: str = "admin", description: str = ""
    ) -> ConfigVersionItem:
        """Create a new versioned configuration entry."""
        versions = self._history.setdefault(scope, [])
        v_num = len(versions) + 1

        item = ConfigVersionItem(
            scope=scope,
            version_number=v_num,
            parameters=parameters,
            author=author,
            description=description,
            created_at=clock.now(),
        )
        versions.append(item)
        logger.info("Saved Config Version %d for scope '%s' by %s", v_num, scope, author)
        return item

    def get_latest_config(self, scope: str) -> ConfigVersionItem | None:
        """Fetch current active configuration for a scope."""
        versions = self._history.get(scope, [])
        return versions[-1] if versions else None

    def rollback_config(self, scope: str, target_version_number: int, author: str = "admin") -> ConfigVersionItem | None:
        """Rollback configuration to a target historical version number."""
        versions = self._history.get(scope, [])
        target = next((v for v in versions if v.version_number == target_version_number), None)
        if not target:
            return None

        return self.save_config(
            scope=scope,
            parameters=target.parameters,
            author=author,
            description=f"Rolled back to version {target_version_number}",
        )
