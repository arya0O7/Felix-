"""Unit tests for ConfigurationCenter."""

import pytest

from app.mission_control.config_manager import ConfigurationCenter


def test_config_versioning_and_rollback():
    cc = ConfigurationCenter()

    # Initial version 1
    v1 = cc.get_latest_config("RiskPolicy")
    assert v1.version_number == 1
    assert v1.parameters["max_drawdown_pct"] == 5.0

    # Save version 2
    v2 = cc.save_config("RiskPolicy", {"max_drawdown_pct": 3.0, "max_leverage": 5.0}, author="alice")
    assert v2.version_number == 2

    current = cc.get_latest_config("RiskPolicy")
    assert current.parameters["max_drawdown_pct"] == 3.0

    # Rollback to version 1
    v3 = cc.rollback_config("RiskPolicy", target_version_number=1, author="alice")
    assert v3.version_number == 3
    assert v3.parameters["max_drawdown_pct"] == 5.0
