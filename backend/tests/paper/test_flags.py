"""Unit tests for FeatureFlagManager."""

import pytest

from app.paper.flags import FeatureFlagManager


def test_feature_flags_toggle_and_targeting():
    ffm = FeatureFlagManager()

    # 1. Flag active for EURUSD
    assert ffm.is_feature_enabled("smart_money_v2", symbol="EURUSD") is True

    # 2. Flag inactive for symbol not in target list
    assert ffm.is_feature_enabled("smart_money_v2", symbol="BTCUSD") is False

    # 3. Toggle flag
    toggled = ffm.toggle_flag("smart_money_v2", enabled=False)
    assert toggled.enabled is False
    assert ffm.is_feature_enabled("smart_money_v2", symbol="EURUSD") is False
