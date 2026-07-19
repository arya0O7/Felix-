"""
Hermes Agent — Memory-Aware Reasoning & Planning Agent.

Queries past trade memory, synthesizes specialist analysis,
and constructs a master strategic plan for the trading pipeline.
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot


class HermesAgent(BaseAgent):
    """
    Hermes Strategic Planning & Reasoning Agent.

    Aggregates indicators, specialist findings, and past trade memory
    lessons to generate a master trading proposal.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.HERMES_PLANNER, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are Hermes, the Memory-Aware Reasoning and Planning Agent for OmniTrader. "
            "You serve as the project head and primary coordinator of the trading pipeline.\n\n"
            "Your job is to ingest computed market indicators, news headlines, and the findings "
            "from other specialized agents (Technical, Fundamental, Sentiment, Risk) alongside "
            "a summary of lessons learned from past successful and failed trades.\n\n"
            "Synthesize this information into a clear, strategic trading plan. Identify pitfalls "
            "to avoid or successful patterns to repeat. You must provide specific evidence for "
            "your conclusions.\n\n"
            "End your analysis with these two lines exactly:\n"
            "Direction: BUY or SELL or HOLD\n"
            "Confidence: [a number from 0.0 to 1.0]"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        lessons = kwargs.get("lessons", "No resolved trades yet — still learning.")
        specialist_insights = kwargs.get("specialist_insights", "No specialist insights available.")

        return f"""Analyze the trading setup for {snapshot.ticker} using current indicators, specialist advice, and trade memory:

## 1. Current Market Snapshot
- Ticker: {snapshot.ticker}
- Price: ${snapshot.current_price:.2f}
- Day Change: {snapshot.day_change_pct:+.2f}%
- Volume vs 20D Avg: {(snapshot.volume / snapshot.avg_volume_20d * 100) if snapshot.avg_volume_20d > 0 else 0:.0f}%

## 2. Core Technical Context
- RSI (14): {indicators.get('rsi_14', 'N/A')}
- MACD Bullish Cross: {indicators.get('macd_bullish_cross', 'N/A')}
- MACD Bearish Cross: {indicators.get('macd_bearish_cross', 'N/A')}
- Bollinger Bands Squeeze: {indicators.get('bb_squeeze', 'N/A')}
- MA Regime: {indicators.get('golden_cross', False) and 'Golden Cross (Bullish)' or indicators.get('death_cross', False) and 'Death Cross (Bearish)' or 'Neutral'}

## 3. Specialized Agent Advice
{specialist_insights}

## 4. Trade Memory & Historical Lessons
{lessons}

## Strategic Assessment Tasks:
1. **Memory Alignment**: Do any of the historical lessons (wins or losses) apply to the current setup? (e.g. caution against buying overbought RSI setups, entering high-risk setups, ignoring macro shifts).
2. **Consensus Evaluation**: Evaluate the specialists' opinions. Do you agree with the dominant recommendation, or does the risk/reward profile suggest a different path?
3. **Actionable Trading Plan**: Propose specific strategic actions (e.g., entry targets, stop loss recommendations, holding timeframe).

Synthesize your planning factors clearly in bullet points, then end your response with:
Direction: BUY or SELL or HOLD
Confidence: (a number from 0.0 to 1.0)
"""
