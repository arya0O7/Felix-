"""Unit tests for SystemHealthMonitor."""

import pytest

from app.mission_control.health import SystemHealthMonitor


def test_health_monitor_collection():
    monitor = SystemHealthMonitor()
    health = monitor.collect_health_status()

    assert health.status == "Healthy"
    assert health.cpu_usage_pct > 0.0
    assert health.memory_usage_mb > 0.0
    assert health.database_connected is True
    assert health.broker_connected is True
    assert "MarketData" in health.engine_statuses
