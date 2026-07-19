"""
Technical Analysis Agent — Price action, indicators, and chart patterns.

Inspired by:
  - TradingAgents' market_analyst.py agent
  - Vibe-Trading's 30+ factor analysis
  - Kronos' unified indicator prompt layer
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot


class TechnicalAgent(BaseAgent):
    """
    Specialist agent analyzing price action, technical indicators,
    chart patterns, and momentum signals.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.TECHNICAL, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are an elite technical analyst with 20 years of experience. "
            "You analyze price action, chart patterns, technical indicators, and "
            "market microstructure. You use RSI, MACD, Bollinger Bands, moving "
            "averages, volume analysis, and momentum oscillators to form your view. "
            "Provide specific entry/exit levels and confidence scores. "
            "End with: Direction: BUY/SELL/HOLD and Confidence: 0.0-1.0"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        """Build technical analysis prompt with full indicator data."""

        # Extract latest indicator values
        latest = {}
        for key, value in indicators.items():
            if hasattr(value, 'iloc'):
                latest[key] = f"{value.iloc[-1]:.4f}" if not value.empty else "N/A"
            else:
                latest[key] = str(value)

        price_data = ""
        if snapshot.bars:
            recent_bars = snapshot.bars[-10:]
            price_data = "\n".join([
                f"  {bar.timestamp.strftime('%Y-%m-%d')}: "
                f"O={bar.open:.2f} H={bar.high:.2f} L={bar.low:.2f} "
                f"C={bar.close:.2f} V={bar.volume:,.0f}"
                for bar in recent_bars
            ])

        return f"""Analyze {snapshot.ticker} using the following technical data:

## Current Price
- Price: ${snapshot.current_price:.2f}
- Previous Close: ${snapshot.prev_close:.2f}
- Day Change: {snapshot.day_change_pct:+.2f}%
- Volume: {snapshot.volume:,.0f}
- Avg Volume (20d): {snapshot.avg_volume_20d:,.0f}
- 52-Week High: ${snapshot.high_52w or 0:.2f}
- 52-Week Low: ${snapshot.low_52w or 0:.2f}

## Recent Price Action (Last 10 Days)
{price_data}

## Technical Indicators
- RSI (14): {latest.get('rsi_14', 'N/A')}
- MACD: {latest.get('macd', 'N/A')}
- MACD Signal: {latest.get('macd_signal', 'N/A')}
- MACD Histogram: {latest.get('macd_hist', 'N/A')}
- Stochastic %K: {latest.get('stoch_k', 'N/A')}
- Stochastic %D: {latest.get('stoch_d', 'N/A')}
- Williams %R: {latest.get('williams_r', 'N/A')}
- ROC (12): {latest.get('roc_12', 'N/A')}

## Moving Averages
- SMA 20: {latest.get('sma_20', 'N/A')}
- SMA 50: {latest.get('sma_50', 'N/A')}
- SMA 200: {latest.get('sma_200', 'N/A')}
- EMA 12: {latest.get('ema_12', 'N/A')}
- EMA 26: {latest.get('ema_26', 'N/A')}
- Price vs SMA20: {latest.get('price_vs_sma20', 'N/A')}%
- Price vs SMA50: {latest.get('price_vs_sma50', 'N/A')}%

## Volatility
- Bollinger Upper: {latest.get('bb_upper', 'N/A')}
- Bollinger Lower: {latest.get('bb_lower', 'N/A')}
- BB Width: {latest.get('bb_width', 'N/A')}%
- ATR (14): {latest.get('atr_14', 'N/A')}
- 20-Day Volatility: {latest.get('volatility_20d', 'N/A')}%

## Volume Analysis
- OBV: {latest.get('obv', 'N/A')}
- VWAP: {latest.get('vwap', 'N/A')}
- MFI: {latest.get('mfi_14', 'N/A')}
- Volume Ratio: {latest.get('volume_ratio', 'N/A')}

## ADX (Trend Strength)
- ADX (14): {latest.get('adx_14', 'N/A')}

Analyze the technical picture considering:
1. Trend direction and strength (moving average alignment, ADX)
2. Momentum (RSI extremes, MACD crossovers, stochastic)
3. Volatility (BB squeeze/expansion, ATR)
4. Volume confirmation (OBV trend, volume ratio, MFI)
5. Key support/resistance levels
6. Any chart patterns forming

Provide your analysis with key factors as bullet points, then end with:
Direction: BUY or SELL or HOLD
Confidence: (a number from 0.0 to 1.0)
"""
