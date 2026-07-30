"""
Market Regime Controller — rule-based regime detection from indicators.

Determines the current market regime (BULL_TRENDING, BEAR_TRENDING,
HIGH_VOLATILITY, etc.) from computed technical indicators and macro data.

Regime drives strategy selection: bull+trending → momentum,
volatile+risk-off → defensive, etc.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from omnitrader.core.logging import get_logger
from omnitrader.core.types import MarketRegime

log = get_logger(__name__, component="regime")


class RegimeController:
    """
    Detects the current market regime from indicator data.

    Uses a rule-based system with configurable thresholds.
    No LLM calls — pure numerical analysis for speed.

    Usage:
        rc = RegimeController()
        regime = rc.detect({
            "adx": 35, "vix": 22, "rsi_14": 55,
            "macd": 0.5, "macd_signal": 0.3,
            "yield_10y_2y": 0.15,
        })
    """

    def __init__(self, history_size: int = 20):
        self._history: deque = deque(maxlen=history_size)
        self._thresholds = {
            "adx_strong_trend": 30,
            "adx_weak_trend": 20,
            "vix_high": 25,
            "vix_extreme": 35,
            "rsi_overbought": 70,
            "rsi_oversold": 30,
            "yield_curve_inversion": 0.0,
        }

    def detect(self, indicators: Dict[str, Any]) -> MarketRegime:
        """
        Detect current regime from indicator values.

        Priority order (first matching rule wins):
          1. Crisis: VIX > 35
          2. High Volatility: VIX > 25
          3. Trending (Bull/Bear): ADX > 30 + price direction
          4. Range-bound: ADX < 20
          5. Default: UNKNOWN
        """
        vix = indicators.get("vix", 20)
        adx = indicators.get("adx", 25)
        rsi = indicators.get("rsi_14", 50)
        macd = indicators.get("macd", 0)
        macd_signal = indicators.get("macd_signal", 0)
        yield_10y_2y = indicators.get("yield_10y_2y", 0.1)

        # 1. Crisis
        if vix >= self._thresholds["vix_extreme"]:
            regime = MarketRegime.CRISIS

        # 2. High volatility
        elif vix >= self._thresholds["vix_high"]:
            regime = MarketRegime.HIGH_VOLATILITY

        # 3. Trending
        elif adx >= self._thresholds["adx_strong_trend"]:
            if macd > macd_signal and rsi > 50:
                regime = MarketRegime.BULL_TRENDING
            elif macd < macd_signal and rsi < 50:
                regime = MarketRegime.BEAR_TRENDING
            else:
                # ADX high but direction ambiguous
                regime = MarketRegime.HIGH_VOLATILITY

        # 4. Low volatility trending
        elif adx >= self._thresholds["adx_weak_trend"]:
            if macd > macd_signal:
                regime = MarketRegime.BULL_TRENDING
            else:
                regime = MarketRegime.BEAR_TRENDING

        # 5. Range-bound
        elif adx < self._thresholds["adx_weak_trend"]:
            regime = MarketRegime.LOW_VOLATILITY

        else:
            regime = MarketRegime.UNKNOWN

        # Record detection
        self._history.append({
            "regime": regime.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "indicators": {k: v for k, v in indicators.items()
                          if k in ("adx", "vix", "rsi_14", "macd", "macd_signal")},
        })

        log.info(f"Regime detected: {regime.value}", extra={"action": "regime_detect"})
        return regime

    def detect_with_confidence(
        self,
        indicators: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Detect regime and return confidence score + reasoning."""
        regime = self.detect(indicators)

        vix = indicators.get("vix", 20)
        adx = indicators.get("adx", 25)

        # Confidence based on how clearly the indicators point to this regime
        if regime in (MarketRegime.CRISIS, MarketRegime.HIGH_VOLATILITY):
            confidence = min(1.0, (vix - 20) / 20)  # Higher VIX → higher confidence
        elif regime in (MarketRegime.BULL_TRENDING, MarketRegime.BEAR_TRENDING):
            confidence = min(1.0, (adx - 20) / 30)  # Higher ADX → higher confidence
        elif regime == MarketRegime.LOW_VOLATILITY:
            confidence = min(1.0, (25 - adx) / 15)  # Lower ADX → higher confidence
        else:
            confidence = 0.3

        return {
            "regime": regime.value,
            "confidence": round(max(0.1, min(1.0, confidence)), 3),
            "history_size": len(self._history),
        }

    @property
    def history(self) -> List[Dict[str, Any]]:
        return list(self._history)

    @property
    def current_regime(self) -> Optional[str]:
        return self._history[-1]["regime"] if self._history else None

    def strategy_recommendation(self, regime: MarketRegime) -> Dict[str, Any]:
        """
        Map regime to strategy recommendations.

        Based on architecture section A7 (Regime → Strategy Mapping).
        """
        mapping = {
            MarketRegime.BULL_TRENDING: {
                "strategies": ["momentum", "trend_following"],
                "asset_preference": ["equities", "growth", "crypto"],
                "position_bias": "aggressive",
                "notes": "Trend-following works well. Ride momentum.",
            },
            MarketRegime.BEAR_TRENDING: {
                "strategies": ["mean_reversion", "pairs_trading"],
                "asset_preference": ["bonds", "defensive", "gold"],
                "position_bias": "conservative",
                "notes": "Avoid catching falling knives. Short-side opportunities.",
            },
            MarketRegime.HIGH_VOLATILITY: {
                "strategies": ["mean_reversion", "options_straddle"],
                "asset_preference": ["cash", "VIX_hedge"],
                "position_bias": "defensive",
                "notes": "Widen stops. Reduce size. VIX premium selling opportunity.",
            },
            MarketRegime.LOW_VOLATILITY: {
                "strategies": ["breakout", "pairs_trading"],
                "asset_preference": ["range-bound", "yield"],
                "position_bias": "neutral",
                "notes": "Range strategies. Watch for breakout setup.",
            },
            MarketRegime.CRISIS: {
                "strategies": ["defensive"],
                "asset_preference": ["cash", "treasuries", "gold"],
                "position_bias": "maximum_defensive",
                "notes": "Capital preservation. Wait for stabilization.",
            },
        }

        return mapping.get(regime, {
            "strategies": ["balanced"],
            "asset_preference": [],
            "position_bias": "neutral",
            "notes": "Unknown regime. Use balanced approach.",
        })


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_default_controller: Optional[RegimeController] = None


def get_regime_controller() -> RegimeController:
    global _default_controller
    if _default_controller is None:
        _default_controller = RegimeController()
    return _default_controller
