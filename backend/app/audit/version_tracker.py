"""Version Tracker & Configuration Manager for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.audit import ConfigurationSnapshot, EngineVersionInfo

logger = logging.getLogger(__name__)


class VersionTracker:
    """Tracks engine versions and configuration snapshots for full decision reproducibility."""

    def __init__(self) -> None:
        self.current_versions = EngineVersionInfo()
        self.current_config_version = "2026.07"

    def get_engine_versions(self) -> EngineVersionInfo:
        """Return current registered engine versions."""
        return self.current_versions

    def create_config_snapshot(
        self,
        risk_limits: dict[str, Any] | None = None,
        evidence_weights: dict[str, Any] | None = None,
        strategy_config: dict[str, Any] | None = None,
        digital_twin_config: dict[str, Any] | None = None,
    ) -> ConfigurationSnapshot:
        """Create exact configuration snapshot."""
        return ConfigurationSnapshot(
            configuration_version=self.current_config_version,
            risk_limits=risk_limits or {"max_drawdown_pct": 5.0, "max_position_size_lots": 10.0},
            evidence_weights=evidence_weights or {"structure": 0.35, "smart_money": 0.35, "context": 0.30},
            strategy_config=strategy_config or {"planners_enabled": 8},
            digital_twin_config=digital_twin_config or {"default_simulations": 100},
            timestamp=clock.now(),
        )
