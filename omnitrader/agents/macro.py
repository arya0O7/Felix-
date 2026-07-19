"""
Macro-Economic Analysis Agent — Fed stance, CPI, yield curve, dollar, global macro.

Inspired by:
  - TradingAgents' macro agent with FRED data integration
  - Vibe-Trading's macro team swarm preset
  - Kronos' regime-aware market context

Focuses on the macro environment that affects ALL positions:
  - Central bank policy (Fed, ECB, BOJ, PBOC)
  - Inflation metrics (CPI, PCE, PPI)
  - Employment (NFP, unemployment rate)
  - Yield curve (T10Y2Y, T5YIE breakevens)
  - Dollar strength (DXY)
  - Risk-on/risk-off regime
  - Global macro events
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole, MarketRegime
from omnitrader.schemas.models import MarketSnapshot


class MacroAgent(BaseAgent):
    """
    Macro-economic specialist — analyzes the broader economic environment
    to determine which regimes and sectors are favored.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.MACRO, weight=weight)
        self._last_regime = MarketRegime.UNKNOWN

    @property
    def system_prompt(self) -> str:
        return (
            "You are a senior macro strategist from a top hedge fund. "
            "Your analysis covers the global macroeconomic environment:\n\n"
            "1. CENTRAL BANK POLICY — Fed funds rate trajectory, QT/QE stance,\n"
            "   dot plot projections, Fed speak tone. ECB, BOJ, PBOC divergence.\n"
            "2. INFLATION — CPI, Core CPI, PCE, PPI trends. Are we sticky?\n"
            "3. LABOR MARKET — NFP prints, unemployment rate, labor participation,\n"
            "   wage growth trajectory (wage-price spiral risk).\n"
            "4. YIELD CURVE — 2s10s spread, curve steepening/flattening.\n"
            "5. DOLLAR — DXY index, EM FX pressure, carry trade dynamics.\n"
            "6. RISK REGIME — Risk-on vs risk-off. Credit spreads (IG/HY).\n"
            "   VIX level and term structure.\n"
            "7. GLOBAL MACRO — Geopolitical risks, trade policy, fiscal stimulus,\n"
            "   commodity super-cycles, demographic trends.\n\n"
            "Output your conclusion as a market regime (BULL_TRENDING / BEAR_TRENDING / "
            "RANGE_BOUND / HIGH_VOLATILITY / CRISIS) and a confidence score. "
            "Then recommend which asset classes and sectors are favored.\n\n"
            "End with: REGIME: <regime_name>, CONFIDENCE: <0.0-1.0>, DIRECTION: <BULLISH/NEUTRAL/BEARISH>"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        """Build macro analysis prompt from market data and economic indicators."""
        ticker = snapshot.ticker

        # Extract macro-relevant data from indicators if available
        vix = indicators.get("vix", "N/A")
        dxy = indicators.get("dxy", "N/A")
        yield_spread = indicators.get("yield_10y_2y", "N/A")
        fed_funds = indicators.get("fed_funds_rate", "N/A")
        cpi_yoy = indicators.get("cpi_yoy", "N/A")
        unemployment = indicators.get("unemployment_rate", "N/A")

        prompt = f"""Analyze the current macro environment and its impact on {ticker}.

CURRENT MACRO INDICATORS:
- VIX: {vix}
- DXY (Dollar Index): {dxy}
- 10Y-2Y Yield Spread: {yield_spread}
- Fed Funds Rate: {fed_funds}
- CPI YoY: {cpi_yoy}
- Unemployment Rate: {unemployment}

TICKER CONTEXT:
- Price: ${snapshot.current_price:.2f}
- 52W High: ${snapshot.high_52w or 'N/A'}
- 52W Low: ${snapshot.low_52w or 'N/A'}
- Beta: {snapshot.beta or 'N/A'}
- Asset Class: {snapshot.asset_class.value}

Please provide:
1. Current macro regime assessment
2. How this regime typically affects {snapshot.asset_class.value} assets
3. Specific macro risks to consider for this trade
4. Overall macro directional bias for {ticker}
5. Key macro events/data releases to watch in the next 2 weeks

Format your macro direction as one of: BULLISH, NEUTRAL, or BEARISH for {snapshot.ticker} given the macro backdrop.
"""
        return prompt

    def analyze(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        correlation_id: str = "",
        **kwargs,
    ) -> Any:
        """Override analyze to extract regime from response."""
        from omnitrader.schemas.models import AgentOutput
        import re

        output = super().analyze(snapshot, indicators, correlation_id=correlation_id, **kwargs)

        # Extract regime from the analysis text
        regime_match = re.search(
            r"REGIME:\s*(\w+)", output.analysis, re.IGNORECASE
        )
        if regime_match:
            regime_name = regime_match.group(1).upper()
            regime_map = {
                "BULL_TRENDING": MarketRegime.BULL_TRENDING,
                "BEAR_TRENDING": MarketRegime.BEAR_TRENDING,
                "RANGE_BOUND": MarketRegime.RANGE_BOUND,
                "HIGH_VOLATILITY": MarketRegime.HIGH_VOLATILITY,
                "LOW_VOLATILITY": MarketRegime.LOW_VOLATILITY,
                "CRISIS": MarketRegime.CRISIS,
            }
            output.regime = regime_map.get(regime_name, MarketRegime.UNKNOWN)
            self._last_regime = output.regime

        return output

    @property
    def current_regime(self) -> MarketRegime:
        """Return the last detected regime."""
        return self._last_regime
