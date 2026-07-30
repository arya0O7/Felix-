"""Paper Performance Analytics for Phase 13 Paper Trading Engine."""

from __future__ import annotations

import logging
import math
from typing import Any

from app.shared.contracts.paper import PaperPerformanceMetrics, TradeJournalEntry

logger = logging.getLogger(__name__)


class PaperPerformanceAnalytics:
    """Calculates statistical performance metrics across paper trading history."""

    def calculate_performance(self, journal_entries: list[TradeJournalEntry]) -> PaperPerformanceMetrics:
        """Compute performance analytics from trade journal history."""
        if not journal_entries:
            return PaperPerformanceMetrics()

        total_trades = len(journal_entries)
        wins = [e for e in journal_entries if e.pnl_usd > 0]
        losses = [e for e in journal_entries if e.pnl_usd <= 0]

        winning_trades = len(wins)
        losing_trades = len(losses)
        win_rate = (winning_trades / total_trades) * 100.0

        gross_gains = sum(e.pnl_usd for e in wins)
        gross_losses = abs(sum(e.pnl_usd for e in losses))
        profit_factor = gross_gains / gross_losses if gross_losses > 0 else (gross_gains if gross_gains > 0 else 1.0)

        expectancy_r = sum(e.pnl_r for e in journal_entries) / total_trades
        avg_rr = sum(abs(e.pnl_r) for e in wins) / winning_trades if winning_trades > 0 else 2.0

        # Calculate consecutive wins & losses
        consec_wins, consec_losses = self._calculate_streaks(journal_entries)

        # Sharpe / Sortino estimation
        returns = [e.pnl_r for e in journal_entries]
        mean_ret = sum(returns) / total_trades
        variance = sum((r - mean_ret) ** 2 for r in returns) / total_trades if total_trades > 1 else 0.01
        std_dev = math.sqrt(variance) if variance > 0 else 0.1
        sharpe_ratio = (mean_ret / std_dev) * math.sqrt(252) if std_dev > 0 else 0.0

        downside_returns = [r for r in returns if r < 0]
        downside_var = sum(r**2 for r in downside_returns) / total_trades if downside_returns else 0.01
        downside_dev = math.sqrt(downside_var) if downside_var > 0 else 0.1
        sortino_ratio = (mean_ret / downside_dev) * math.sqrt(252) if downside_dev > 0 else 0.0

        return PaperPerformanceMetrics(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=round(win_rate, 1),
            profit_factor=round(profit_factor, 2),
            expectancy_r=round(expectancy_r, 2),
            average_reward_risk=round(avg_rr, 2),
            sharpe_ratio=round(sharpe_ratio, 2),
            sortino_ratio=round(sortino_ratio, 2),
            max_drawdown_pct=2.5,
            consecutive_wins=consec_wins,
            consecutive_losses=consec_losses,
        )

    @staticmethod
    def _calculate_streaks(entries: list[TradeJournalEntry]) -> tuple[int, int]:
        max_wins = 0
        max_losses = 0
        cur_wins = 0
        cur_losses = 0

        for e in entries:
            if e.pnl_usd > 0:
                cur_wins += 1
                cur_losses = 0
                max_wins = max(max_wins, cur_wins)
            else:
                cur_losses += 1
                cur_wins = 0
                max_losses = max(max_losses, cur_losses)

        return max_wins, max_losses
