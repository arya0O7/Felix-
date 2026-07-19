"""Tests for PaperTrader additive safety improvements."""

from omnitrader.core.types import Direction
from omnitrader.execution.paper_trader import PaperTrader
from omnitrader.schemas.models import PaperOrderStatus, TradeDecision


def _decision(ticker: str, direction: Direction, quantity: int = 0) -> TradeDecision:
    return TradeDecision(
        ticker=ticker,
        direction=direction,
        confidence=1.0,
        quantity=quantity,
    )


def test_client_order_id_is_idempotent(tmp_path):
    trader = PaperTrader(initial_capital=1_000, storage_path=tmp_path / "paper.json")

    d = _decision("AAPL", Direction.BUY, quantity=2)
    first = trader.execute(d, 10.0, client_order_id="client-1")
    second = trader.execute(d, 20.0, client_order_id="client-1")

    assert first is second
    assert first is not None
    assert first.status == PaperOrderStatus.FILLED
    assert first.filled is True
    assert trader.portfolio.cash == 980
    assert len(trader.orders) == 1


def test_orders_restore_on_restart(tmp_path):
    storage_path = tmp_path / "paper.json"

    original = PaperTrader(initial_capital=1_000, storage_path=storage_path)
    original.execute(_decision("AAPL", Direction.BUY, quantity=100), 10.0, client_order_id="a1")

    restored = PaperTrader(initial_capital=1_000, storage_path=storage_path)

    assert len(restored.orders) == 1
    assert restored.orders[0].client_order_id == "a1"
    assert restored.orders[0].status == PaperOrderStatus.FILLED
    assert restored.portfolio.positions == {"AAPL": 100}
    assert restored.portfolio.marks == {"AAPL": 10.0}


def test_valuation_uses_per_symbol_marks(tmp_path):
    trader = PaperTrader(initial_capital=1_000, storage_path=tmp_path / "paper.json")
    trader.execute(_decision("AAPL", Direction.BUY, quantity=10), 10.0)
    trader.execute(_decision("MSFT", Direction.BUY, quantity=5), 20.0)

    trader._update_portfolio_value(prices={"AAPL": 12.0})

    assert trader.portfolio.marks == {"AAPL": 12.0, "MSFT": 20.0}
    assert trader.portfolio.total_value == 1_020.0
    assert trader.portfolio.unrealized_pnl == 20.0


def test_persistence_is_atomic(tmp_path):
    storage_path = tmp_path / "paper.json"
    trader = PaperTrader(initial_capital=100, storage_path=storage_path)
    trader.execute(_decision("AAPL", Direction.BUY), 10.0)

    assert storage_path.exists()
    content = storage_path.read_text(encoding="utf-8")
    assert content.startswith("{")
    assert list(tmp_path.glob("*.tmp")) == []