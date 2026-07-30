"""Unit tests for TradeJournal."""

import pytest

from app.shared.contracts.paper import PaperPosition, PositionSide
from app.paper.journal import TradeJournal


def test_trade_journal_recording():
    journal = TradeJournal()

    pos = PaperPosition(
        position_id="p200",
        order_id="o1",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side=PositionSide.LONG,
        entry_price=1.1000,
        current_price=1.1100,
        exit_price=1.1100,
        quantity_lots=1.0,
        stop_loss=1.0950,
        take_profit=1.1100,
        realized_pnl_usd=1000.0,
        is_open=False,
    )

    entry = journal.record_closed_position(pos)
    assert entry.position_id == "p200"
    assert entry.pnl_usd == 1000.0
    assert entry.pnl_r == 2.0

    entries = journal.get_entries()
    assert len(entries) == 1
