import pandas as pd

from omnitrader.core.types import Direction
from omnitrader.signals import SignalDefinition, SignalGenerator


def test_generator_adds_reusable_signals_without_mutating_input():
    indicators = pd.DataFrame(
        {
            "rsi_14": [50.0, 25.0],
            "macd": [0.0, 1.0],
            "macd_signal": [0.5, 0.5],
            "volume_ratio": [1.0, 2.0],
            "sma_50": [100.0, 101.0],
            "sma_200": [100.0, 100.0],
            "close": [100.0, 105.0],
            "high": [101.0, 106.0],
            "low": [99.0, 104.0],
            "bb_width": [10.0, 8.0],
        }
    )
    original_columns = list(indicators.columns)
    generated = SignalGenerator().generate(indicators)

    assert list(indicators.columns) == original_columns
    assert generated.loc[1, "rsi_oversold"]
    assert generated.loc[1, "macd_bullish_cross"]
    assert generated.loc[1, "volume_spike"]


def test_breakout_uses_prior_bars_only():
    indicators = pd.DataFrame(
        {
            "close": [10.0, 10.5, 10.25, 11.0],
            "high": [10.0, 10.6, 10.7, 11.1],
            "low": [9.5, 10.0, 10.0, 10.8],
            "rsi_14": [50.0] * 4,
            "macd": [0.0] * 4,
            "macd_signal": [0.0] * 4,
            "volume_ratio": [1.0] * 4,
            "sma_50": [100.0] * 4,
            "sma_200": [100.0] * 4,
            "bb_width": [10.0] * 4,
        }
    )
    generated = SignalGenerator(default_signal_definitions_for_test()).generate(indicators)

    # With a two-bar lookback, the final close is tested against bars 1 and 2,
    # not against the final bar's own high.
    assert generated.loc[3, "breakout_up"]


def default_signal_definitions_for_test():
    from omnitrader.signals import default_signal_definitions

    return default_signal_definitions(breakout_period=2)


def test_custom_signal_definition_is_typed_and_index_aligned():
    definition = SignalDefinition(
        name="custom_buy",
        required_columns=("close",),
        direction=Direction.BUY,
        rule=lambda frame: frame["close"] > frame["close"].shift(1),
    )
    frame = pd.DataFrame({"close": [1.0, 2.0]}, index=["a", "b"])
    generated = SignalGenerator([definition]).generate(frame)

    assert not bool(generated.loc["a", "custom_buy"])
    assert bool(generated.loc["b", "custom_buy"])


def test_generator_rejects_unordered_history():
    frame = pd.DataFrame({"close": [2.0, 1.0]}, index=["b", "a"])
    definition = SignalDefinition(
        name="custom_buy",
        required_columns=("close",),
        direction=Direction.BUY,
        rule=lambda value: value["close"] > value["close"].shift(1),
    )

    import pytest

    with pytest.raises(ValueError, match="chronologically"):
        SignalGenerator([definition]).generate(frame)
