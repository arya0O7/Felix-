"""Tests for VersionTracker."""

import pytest

from app.audit.version_tracker import VersionTracker


def test_version_tracker_snapshots():
    vt = VersionTracker()

    versions = vt.get_engine_versions()
    assert versions.structure == "2.1.0"
    assert versions.evidence == "1.8.0"

    snap = vt.create_config_snapshot()
    assert snap.configuration_version == "2026.07"
    assert "max_drawdown_pct" in snap.risk_limits
