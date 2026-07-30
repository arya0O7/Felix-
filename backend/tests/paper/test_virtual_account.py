"""Unit tests for VirtualAccountManager."""

import pytest

from app.shared.contracts.paper import PaperPosition, PositionSide
from app.paper.virtual_account import VirtualAccountManager


def test_virtual_account_accounting():
    acc = VirtualAccountManager(starting_balance=100000.0, leverage=100.0)

    pos = PaperPosition(
        position_id="p1",
        order_id="o1",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side=PositionSide.LONG,
        entry_price=1.1000,
        current_price=1.1050,
        quantity_lots=1.0,
        unrealized_pnl_usd=500.0,
        margin_used_usd=1100.0,
        is_open=True,
    )

    state = acc.update_account([pos])
    assert state.balance == 100000.0
    assert state.equity == 100500.0
    assert state.free_margin == 99400.0
    assert state.margin_level_pct > 900.0

    acc.apply_realized_pnl(500.0)
    state2 = acc.update_account([])
    assert state2.balance == 100500.0
    assert state2.equity == 100500.0
