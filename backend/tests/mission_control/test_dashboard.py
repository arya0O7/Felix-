"""Unit tests for DashboardManager."""

import pytest

from app.mission_control.dashboard import DashboardManager


def test_dashboard_manager():
    dm = DashboardManager()
    dash = dm.get_dashboard_overview(active_alerts_count=2)

    assert dash.system_status == "Healthy"
    assert dash.active_alerts_count == 2
    assert dash.daily_pnl_usd > 0.0
