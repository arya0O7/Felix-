"""Integration tests for PaperTradingEngine."""

import pytest

from app.events.bus import EventBus
from app.shared.contracts.paper import OrderStatus, PositionSide
from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem, StrategyType
from app.paper.engine import PaperTradingEngine


def test_paper_trading_engine_flow():
    bus = EventBus()
    engine = PaperTradingEngine(event_bus=bus)

    strategy = StrategyItem(
        strategy_id="strat-paper-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=88.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(risk_percent=1.0),
        reason="Paper engine integration test",
    )

    # 1. Submit order
    order = engine.submit_strategy_order(strategy)
    assert order.status == OrderStatus.PENDING
    assert order.requested_price == 1.1000

    # 2. Process price update -> Triggers fill & opens position
    engine.process_price_update(symbol="EURUSD", current_bid=1.0998, current_ask=1.1000)
    assert len(engine._pending_orders) == 0
    assert len(engine.position_manager.open_positions) == 1

    # 3. Process price update hitting TP -> Closes position & updates account
    closed = engine.process_price_update(symbol="EURUSD", current_bid=1.1102, current_ask=1.1104)
    assert len(closed) == 1
    assert closed[0].realized_pnl_usd > 0.0

    account = engine.get_account_state()
    assert account.balance > 100000.0

    perf = engine.get_performance_metrics()
    assert perf.total_trades == 1
    assert perf.win_rate == 100.0
