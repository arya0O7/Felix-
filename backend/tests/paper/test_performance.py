"""Unit tests for PaperPerformanceAnalytics."""

import pytest

from app.shared.contracts.paper import TradeJournalEntry
from app.paper.performance import PaperPerformanceAnalytics


def test_performance_analytics_calculation():
    analytics = PaperPerformanceAnalytics()

    entries = [
        TradeJournalEntry(position_id="p1", strategy_id="s1", decision_id="d1", symbol="EURUSD", side="Long", entry_price=1.1, exit_price=1.11, pnl_usd=1000.0, pnl_r=2.0, duration_hours=2.0),
        TradeJournalEntry(position_id="p2", strategy_id="s1", decision_id="d1", symbol="EURUSD", side="Long", entry_price=1.1, exit_price=1.11, pnl_usd=800.0, pnl_r=1.6, duration_hours=3.0),
        TradeJournalEntry(position_id="p3", strategy_id="s1", decision_id="d1", symbol="EURUSD", side="Long", entry_price=1.1, exit_price=1.095, pnl_usd=-500.0, pnl_r=-1.0, duration_hours=1.5),
    ]

    metrics = analytics.calculate_performance(entries)
    assert metrics.total_trades == 3
    assert metrics.winning_trades == 2
    assert metrics.losing_trades == 1
    assert metrics.win_rate == 66.7
    assert metrics.profit_factor == 3.6
    assert metrics.consecutive_wins == 2
    assert metrics.consecutive_losses == 1
