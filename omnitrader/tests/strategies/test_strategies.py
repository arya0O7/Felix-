import pandas as pd

from omnitrader.core.types import Direction
from omnitrader.strategies import BreakoutStrategy, MomentumStrategy


def _signal_frame(**overrides):
    values = {
        "close": [100.0],
        "atr_14": [2.0],
        "rsi_oversold": [False],
        "rsi_overbought": [False],
        "macd_bullish_cross": [False],
        "macd_bearish_cross": [False],
        "volume_spike": [False],
        "golden_cross": [False],
        "death_cross": [False],
        "breakout_up": [False],
        "breakout_down": [False],
        "bb_squeeze": [False],
    }
    values.update({key: [value] for key, value in overrides.items()})
    return pd.DataFrame(values, index=pd.to_datetime(["2026-01-01"]))


def test_momentum_strategy_consumes_signals_and_sets_risk_levels():
    signal = MomentumStrategy().generate(
        _signal_frame(macd_bullish_cross=True, volume_spike=True), "TEST"
    )

    assert signal.direction == Direction.BUY
    assert signal.source == "momentum"
    assert signal.entry_price == 100.0
    assert signal.stop_loss == 96.0
    assert signal.take_profit == 106.0


def test_breakout_strategy_can_trade_without_recomputing_indicators():
    signal = BreakoutStrategy().generate(
        _signal_frame(breakout_down=True, volume_spike=True), "TEST"
    )

    assert signal.direction == Direction.SELL
    assert signal.confidence == 0.8
    assert "range breakout" in signal.reasoning


def test_strategy_uses_latest_bar_only():
    frame = pd.concat(
        [
            _signal_frame(macd_bullish_cross=True, volume_spike=True),
            _signal_frame(),
        ]
    )
    signal = MomentumStrategy().generate(frame, "TEST")

    assert signal.direction == Direction.HOLD
