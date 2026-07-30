"""Feature Flag Manager for Phase 13 Paper Trading Engine & Progressive Rollout."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.paper import FeatureFlag

logger = logging.getLogger(__name__)


class FeatureFlagManager:
    """Manages cross-cutting feature flags, symbol targeting, and progressive rollout."""

    def __init__(self) -> None:
        self._flags: dict[str, FeatureFlag] = {
            "smart_money_v2": FeatureFlag(
                name="smart_money_v2",
                enabled=True,
                rollout_percentage=100.0,
                target_symbols=["EURUSD", "GBPUSD", "USDJPY"],
                description="Enable Smart Money Engine v2 detector enhancements.",
            ),
            "strategy_engine_ab_test": FeatureFlag(
                name="strategy_engine_ab_test",
                enabled=True,
                rollout_percentage=50.0,
                target_symbols=[],
                description="Run Strategy Engine v2 A/B test against v1.",
            ),
            "digital_twin_strict_gaps": FeatureFlag(
                name="digital_twin_strict_gaps",
                enabled=False,
                rollout_percentage=0.0,
                target_symbols=[],
                description="Enforce strict weekend gap rejection in Digital Twin.",
            ),
        }

    def is_feature_enabled(self, flag_name: str, symbol: str | None = None) -> bool:
        """Check if feature flag is active for a given symbol."""
        flag = self._flags.get(flag_name)
        if not flag or not flag.enabled:
            return False

        if flag.target_symbols and symbol:
            if symbol not in flag.target_symbols:
                return False

        return True

    def toggle_flag(self, flag_name: str, enabled: bool | None = None) -> FeatureFlag | None:
        """Toggle or set feature flag state."""
        flag = self._flags.get(flag_name)
        if not flag:
            return None

        new_status = not flag.enabled if enabled is None else enabled
        data = flag.model_dump()
        data["enabled"] = new_status
        data["updated_at"] = clock.now()

        updated = FeatureFlag(**data)
        self._flags[flag_name] = updated
        logger.info("Toggled FeatureFlag '%s' to enabled=%s", flag_name, new_status)
        return updated

    def list_flags(self) -> list[FeatureFlag]:
        """List all registered feature flags."""
        return list(self._flags.values())
