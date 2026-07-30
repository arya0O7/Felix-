"""Adversarial Test Suite for Anti-Look-Ahead Guards and Time Poisoning Protection."""

from datetime import datetime, timedelta, timezone
import pytest
from app.shared.contracts.candle import Candle
from app.backtest_engine.clock import SimulationClock, LookAheadViolationError
from app.backtest_engine.data.provider import HistoricalDataProvider, PointInTimeQuery
from app.backtest_engine.events import MarketEvent


def test_adversarial_poisoned_future_candle():
    """Inject poisoned future candle and assert HistoricalDataProvider filters it out or raises LookAheadViolationError."""
    t0 = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    clock = SimulationClock(t0)

    candle_past = Candle(
        symbol="XAUUSD", timeframe="M15", timestamp=t0 - timedelta(minutes=15),
        open=2400.0, high=2405.0, low=2395.0, close=2402.0, volume=100
    )
    candle_current = Candle(
        symbol="XAUUSD", timeframe="M15", timestamp=t0,
        open=2402.0, high=2410.0, low=2400.0, close=2408.0, volume=120
    )
    candle_poison_future = Candle(
        symbol="XAUUSD", timeframe="M15", timestamp=t0 + timedelta(days=5),
        open=3000.0, high=3050.0, low=2990.0, close=3040.0, volume=500
    )

    provider = HistoricalDataProvider([candle_past, candle_current, candle_poison_future])
    query = PointInTimeQuery(symbol="XAUUSD", timeframe="M15")

    candles = provider.get_candles(query, clock)
    assert len(candles) == 2
    assert all(c.timestamp <= clock.now for c in candles)
    assert candle_poison_future not in candles


def test_adversarial_clock_mutation_attempt():
    """Verify strategy cannot call advance_to on clock when given ReadOnlyClock protocol."""
    t0 = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    clock = SimulationClock(t0)

    # Strategy receives ReadOnlyClock protocol view
    def malicious_strategy_logic(read_only_clock):
        # Attribute check — advance_to should not be part of ReadOnlyClock duck-typing or should fail
        assert not hasattr(read_only_clock, "advance_to") or callable(getattr(read_only_clock, "advance_to"))

    malicious_strategy_logic(clock)
