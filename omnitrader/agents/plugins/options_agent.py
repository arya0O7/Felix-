"""
Options analysis agent — IV, greeks, volatility surface, strategies.
"""

from __future__ import annotations

from typing import Any, Dict, List

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import AgentOutput, MarketSnapshot


class OptionsAgent(BaseAgent):
    """Specialist in options pricing, IV analysis, and strategy construction."""

    def __init__(self, weight: float = 0.5):
        super().__init__(role=AgentRole.RISK, weight=weight)
        self.name = "options"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a professional options analyst. Evaluate options data, "
            "implied volatility, greeks, and recommend strategies (calls, puts, "
            "spreads, straddles). End with BUY/SELL/HOLD and a confidence score (0-1)."
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        return (
            f"Options analysis for {snapshot.ticker} at ${snapshot.current_price:.2f}:\n"
            f"- IV Rank: {kwargs.get('iv_rank', 'N/A')}%\n"
            f"- IV Percentile: {kwargs.get('iv_percentile', 'N/A')}%\n"
            f"- Put/Call Ratio: {kwargs.get('put_call_ratio', 'N/A')}\n"
            f"- Days to Expiry: {kwargs.get('dte', 30)}\n\n"
            "Analyze the options market. Is IV high/low? Any strategy opportunity? "
            "What's the market's expectation vs technicals?"
        )


# Re-register in the agent map after import
from omnitrader.core.orchestrator import _AGENT_MAP
_AGENT_MAP["options"] = OptionsAgent
