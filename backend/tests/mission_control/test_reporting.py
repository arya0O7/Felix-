"""Unit tests for ReportingEngine."""

import pytest

from app.mission_control.reporting import ReportingEngine


def test_reporting_engine():
    re = ReportingEngine()

    report = re.generate_report(report_type="Daily", date_range="2026-07-20")
    assert report.report_type == "Daily"
    assert "total_trades" in report.metrics_summary

    reports = re.list_reports()
    assert len(reports) >= 2
