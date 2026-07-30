"""Reporting Engine for Phase 16 Mission Control."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.mission_control import ReportItem

logger = logging.getLogger(__name__)


class ReportingEngine:
    """Generates daily, weekly, and monthly operational reports."""

    def __init__(self) -> None:
        self._reports: list[ReportItem] = [
            ReportItem(
                title="Daily Performance & Risk Summary",
                report_type="Daily",
                date_range="2026-07-20",
                metrics_summary={"total_trades": 12, "win_rate": 75.0, "pnl_usd": 1450.0, "max_drawdown": 1.2},
            )
        ]

    def generate_report(self, report_type: str = "Daily", date_range: str = "2026-07-20") -> ReportItem:
        """Generate an operational report."""
        report = ReportItem(
            title=f"{report_type} Operational Report ({date_range})",
            report_type=report_type,
            date_range=date_range,
            metrics_summary={"total_trades": 25, "win_rate": 72.0, "pnl_usd": 3200.0, "sharpe_ratio": 2.1},
            generated_at=clock.now(),
        )
        self._reports.append(report)
        logger.info("Generated %s Operational Report %s", report_type, report.report_id)
        return report

    def list_reports(self) -> list[ReportItem]:
        """List generated reports."""
        return sorted(self._reports, key=lambda r: r.generated_at, reverse=True)
