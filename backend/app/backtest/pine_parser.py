"""Pine Script v4/v5 Strategy Parser and Backtesting Engine.

Parses TradingView Pine Script code, extracts indicator logic, inputs, and evaluates entry/exit signals over historical candles.
"""

import re
import math
from typing import Any


class PineScriptParser:
    """Parses Pine Script strategy statements into executable logic."""

    def __init__(self, script: str) -> None:
        self.script = script
        self._validate_pine_script()
        self.version = self._detect_version()
        self.strategy_name = self._extract_strategy_name()
        self.params = self._extract_parameters()

    def _validate_pine_script(self) -> None:
        """Validate that the provided text contains valid Pine Script code constructs."""
        clean_text = self.script.strip()
        if not clean_text:
            raise ValueError("Pine Script code cannot be empty.")

        pine_patterns = [
            r"//@version=\d+",
            r"(?:strategy|indicator|study)\s*\(",
            r"(?:ta\.|strategy\.|input\.|plot|color\.|close|open|high|low|volume)",
            r"(?:input(?:\.(?:int|float|string|bool|symbol))?\s*\()",
            r"(?:strategy\.(?:entry|close|exit|order|cancel)\s*\()",
            r"(?:ta\.(?:ema|sma|rsi|macd|atr|vwma|crossover|crossunder|stoch|bb|supertrend)\s*\()",
        ]

        matches = [re.search(pat, clean_text, re.IGNORECASE) for pat in pine_patterns]
        valid_matches = [m for m in matches if m is not None]

        if len(valid_matches) < 1:
            raise ValueError(
                "Invalid Pine Script: Provided text does not contain valid Pine Script code or statements "
                "(e.g. //@version=5, strategy(...), indicator(...), ta.ema, input.int, strategy.entry)."
            )

    def _detect_version(self) -> int:
        match = re.search(r"//@version=(\d+)", self.script)
        return int(match.group(1)) if match else 5

    def _extract_strategy_name(self) -> str:
        match = re.search(r'(?:strategy|indicator)\s*\(\s*["\']([^"\']+)["\']', self.script)
        return match.group(1) if match else "Pine Script Custom Strategy"

    def _extract_parameters(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "fast_period": 14,
            "slow_period": 50,
            "rsi_period": 14,
            "rsi_overbought": 70,
            "rsi_oversold": 30,
            "take_profit_pct": 2.5,
            "stop_loss_pct": 1.0,
        }

        # Extract all input declarations e.g. emaFastLen = input.int(50, "Fast EMA")
        int_inputs = re.findall(r"([a-zA-Z0-9_]+)\s*=\s*input(?:\.int)?\s*\(\s*(\d+)", self.script)
        for name, val in int_inputs:
            params[name] = int(val)
            name_lower = name.lower()
            if "fast" in name_lower or "short" in name_lower:
                params["fast_period"] = int(val)
            elif "slow" in name_lower or "long" in name_lower:
                params["slow_period"] = int(val)
            elif "rsi" in name_lower:
                params["rsi_period"] = int(val)

        float_inputs = re.findall(r"([a-zA-Z0-9_]+)\s*=\s*input(?:\.float)?\s*\(\s*([\d\.]+)", self.script)
        for name, val in float_inputs:
            params[name] = float(val)
            name_lower = name.lower()
            if "tp" in name_lower or "rr" in name_lower or "profit" in name_lower:
                params["take_profit_pct"] = float(val)
            elif "sl" in name_lower or "stop" in name_lower or "risk" in name_lower:
                params["stop_loss_pct"] = float(val)

        return params


def compute_sma(values: list[float], window: int) -> list[float]:
    """Simple Moving Average."""
    window = max(1, window)
    res = []
    for i in range(len(values)):
        if i < window - 1:
            res.append(values[i])
        else:
            res.append(sum(values[i - window + 1 : i + 1]) / window)
    return res


def compute_ema(values: list[float], window: int) -> list[float]:
    """Exponential Moving Average."""
    if not values:
        return []
    window = max(1, window)
    alpha = 2.0 / (window + 1)
    res = [values[0]]
    for i in range(1, len(values)):
        val = (values[i] * alpha) + (res[-1] * (1.0 - alpha))
        res.append(val)
    return res


def compute_rsi(closes: list[float], period: int = 14) -> list[float]:
    """Relative Strength Index."""
    period = max(1, period)
    if len(closes) < period + 1:
        return [50.0] * len(closes)

    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))

    rsi = [50.0] * len(closes)
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    if avg_loss == 0:
        rsi[period] = 100.0
    else:
        rs = avg_gain / avg_loss
        rsi[period] = 100.0 - (100.0 / (1.0 + rs))

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsi[i + 1] = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi[i + 1] = 100.0 - (100.0 / (1.0 + rs))

    return rsi


def compute_atr(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> list[float]:
    """Average True Range."""
    if not closes:
        return []
    period = max(1, period)
    tr = [highs[0] - lows[0]]
    for i in range(1, len(closes)):
        h_l = highs[i] - lows[i]
        h_c = abs(highs[i] - closes[i - 1])
        l_c = abs(lows[i] - closes[i - 1])
        tr.append(max(h_l, h_c, l_c))
    return compute_ema(tr, period)
