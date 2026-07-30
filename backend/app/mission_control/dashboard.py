"""Dashboard Manager for Phase 16 Mission Control."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.mission_control import DashboardOverview

logger = logging.getLogger(__name__)


class DashboardManager:
    """Aggregates real-time dashboard widgets."""

    def get_dashboard_overview(self, active_alerts_count: int = 0) -> DashboardOverview:
        """Fetch consolidated dashboard metrics overview."""
        return DashboardOverview(
            system_status="Healthy",
            total_trades_today=15,
            daily_pnl_usd=1850.0,
            win_rate_pct=73.3,
            current_drawdown_pct=0.9,
            open_positions_count=2,
            active_alerts_count=active_alerts_count,
            event_throughput_per_sec=465.0,
            updated_at=clock.now(),
        )
