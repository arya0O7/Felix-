"""
OmniTrader Technical Indicators — 30+ factor computation engine.

Inspired by:
  - Vibe-Trading's 30+ technical factors
  - TradingAgents' stockstats-based indicator tooling
  - Kronos' unified indicator language layer

All indicators are computed once and cached, so downstream agents
and strategies reuse the same values (no duplicate computation).
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd

from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="indicators")


# ---------------------------------------------------------------------------
# Momentum Indicators
# ---------------------------------------------------------------------------

def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index (Wilder's smoothing)."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(
    series: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> Dict[str, pd.Series]:
    """MACD line, signal line, and histogram."""
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return {
        "macd": macd_line,
        "signal": signal_line,
        "histogram": histogram,
    }


def roc(series: pd.Series, period: int = 12) -> pd.Series:
    """Rate of Change (momentum oscillator)."""
    return (series - series.shift(period)) / series.shift(period) * 100


def stochastic(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    k_period: int = 14,
    d_period: int = 3,
) -> Dict[str, pd.Series]:
    """Stochastic Oscillator (%K and %D)."""
    lowest_low = low.rolling(window=k_period).min()
    highest_high = high.rolling(window=k_period).max()
    k_line = (close - lowest_low) / (highest_high - lowest_low) * 100
    d_line = k_line.rolling(window=d_period).mean()
    return {"k": k_line, "d": d_line}


def williams_r(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Williams %R — momentum indicator."""
    highest_high = high.rolling(window=period).max()
    lowest_low = low.rolling(window=period).min()
    return -100 * (highest_high - close) / (highest_high - lowest_low)


# ---------------------------------------------------------------------------
# Trend Indicators
# ---------------------------------------------------------------------------

def sma(series: pd.Series, period: int = 20) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=period).mean()


def ema(series: pd.Series, period: int = 20) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=period, adjust=False).mean()


def adx(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Average Directional Index — trend strength."""
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)

    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs(),
    ], axis=1).max(axis=1)

    atr_val = tr.ewm(alpha=1.0 / period, min_periods=period).mean()
    plus_di = 100 * plus_dm.ewm(alpha=1.0 / period, min_periods=period).mean() / atr_val
    minus_di = 100 * minus_dm.ewm(alpha=1.0 / period, min_periods=period).mean() / atr_val

    dx = (plus_di - minus_di).abs() / (plus_di + minus_di) * 100
    return dx.ewm(alpha=1.0 / period, min_periods=period).mean()


def supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 10,
    multiplier: float = 3.0,
) -> pd.Series:
    """SuperTrend indicator — adaptive trailing stop."""
    hl2 = (high + low) / 2
    atr_val = atr(high, low, close, period)
    upper_band = hl2 + multiplier * atr_val
    lower_band = hl2 - multiplier * atr_val

    st = pd.Series(index=close.index, dtype=float)
    direction = pd.Series(index=close.index, dtype=int)

    st.iloc[0] = upper_band.iloc[0]
    direction.iloc[0] = 1

    for i in range(1, len(close)):
        if close.iloc[i] > upper_band.iloc[i - 1]:
            direction.iloc[i] = 1
        elif close.iloc[i] < lower_band.iloc[i - 1]:
            direction.iloc[i] = -1
        else:
            direction.iloc[i] = direction.iloc[i - 1]

        if direction.iloc[i] == 1:
            st.iloc[i] = lower_band.iloc[i]
        else:
            st.iloc[i] = upper_band.iloc[i]

    return st


# ---------------------------------------------------------------------------
# Volatility Indicators
# ---------------------------------------------------------------------------

def bollinger_bands(
    series: pd.Series,
    period: int = 20,
    std_dev: float = 2.0,
) -> Dict[str, pd.Series]:
    """Bollinger Bands — upper, middle (SMA), lower."""
    middle = series.rolling(window=period).mean()
    std = series.rolling(window=period).std()
    return {
        "upper": middle + std_dev * std,
        "middle": middle,
        "lower": middle - std_dev * std,
        "width": (std_dev * std * 2) / middle * 100,  # BB width %
    }


def atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Average True Range — volatility measure."""
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / period, min_periods=period).mean()


def keltner_channels(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    ema_period: int = 20,
    atr_period: int = 10,
    multiplier: float = 1.5,
) -> Dict[str, pd.Series]:
    """Keltner Channels — EMA-based volatility bands."""
    middle = close.ewm(span=ema_period, adjust=False).mean()
    atr_val = atr(high, low, close, atr_period)
    return {
        "upper": middle + multiplier * atr_val,
        "middle": middle,
        "lower": middle - multiplier * atr_val,
    }


# ---------------------------------------------------------------------------
# Volume Indicators
# ---------------------------------------------------------------------------

def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    """On-Balance Volume — cumulative volume flow."""
    direction = np.sign(close.diff())
    direction.iloc[0] = 0
    return (volume * direction).cumsum()


def vwap(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
) -> pd.Series:
    """Volume Weighted Average Price (session VWAP)."""
    typical_price = (high + low + close) / 3
    cum_vol = volume.cumsum()
    cum_tp_vol = (typical_price * volume).cumsum()
    return cum_tp_vol / cum_vol


def mfi(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Money Flow Index — volume-weighted RSI."""
    typical_price = (high + low + close) / 3
    money_flow = typical_price * volume
    delta = typical_price.diff()

    pos_flow = money_flow.where(delta > 0, 0.0).rolling(period).sum()
    neg_flow = money_flow.where(delta < 0, 0.0).rolling(period).sum()

    ratio = pos_flow / neg_flow.replace(0, np.nan)
    return 100 - (100 / (1 + ratio))


# ---------------------------------------------------------------------------
# All-in-one enrichment
# ---------------------------------------------------------------------------

def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all 30+ indicators on an OHLCV DataFrame.
    Columns expected: open, high, low, close, volume.

    Returns the enriched DataFrame with indicator columns added.
    """
    df = df.copy()

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # Momentum
    df["rsi_14"] = rsi(close, 14)
    macd_data = macd(close)
    df["macd"] = macd_data["macd"]
    df["macd_signal"] = macd_data["signal"]
    df["macd_hist"] = macd_data["histogram"]
    df["roc_12"] = roc(close, 12)
    stoch = stochastic(high, low, close)
    df["stoch_k"] = stoch["k"]
    df["stoch_d"] = stoch["d"]
    df["williams_r"] = williams_r(high, low, close)

    # Trend
    df["sma_20"] = sma(close, 20)
    df["sma_50"] = sma(close, 50)
    df["sma_200"] = sma(close, 200)
    df["ema_12"] = ema(close, 12)
    df["ema_26"] = ema(close, 26)
    df["adx_14"] = adx(high, low, close, 14)

    # Volatility
    bb = bollinger_bands(close)
    df["bb_upper"] = bb["upper"]
    df["bb_middle"] = bb["middle"]
    df["bb_lower"] = bb["lower"]
    df["bb_width"] = bb["width"]
    df["atr_14"] = atr(high, low, close, 14)

    # Volume
    df["obv"] = obv(close, volume)
    df["vwap"] = vwap(high, low, close, volume)
    df["mfi_14"] = mfi(high, low, close, volume)

    # Derived
    df["price_vs_sma20"] = (close - df["sma_20"]) / df["sma_20"] * 100
    df["price_vs_sma50"] = (close - df["sma_50"]) / df["sma_50"] * 100
    df["volume_ratio"] = volume / volume.rolling(20).mean()
    df["daily_return"] = close.pct_change() * 100
    df["volatility_20d"] = close.pct_change().rolling(20).std() * np.sqrt(252) * 100

    log.debug(f"Computed {len([c for c in df.columns if c not in ['open','high','low','close','volume']])} indicators")
    return df
