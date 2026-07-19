"""
Volatility analysis agent — volatility surface, term structure, regime shifts.
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import AgentOutput, MarketSnapshot


class VolatilityAgent(BaseAgent):
    """Specialist in volatility analysis and regime shifts."""

    def __init__(self, weight: float = 0.4):
        super().__init__(role=AgentRole.RISK, weight=weight)
        self.name = "volatility"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a volatility specialist. Analyze VIX term structure, "
            "IV skew, volatility regime shifts, and volatility-of-volatility. "
            "Advise on position sizing adjustments based on vol environment. "
            "End with BUY/SELL/HOLD and a confidence score (0-1)."
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        vix = indicators.get("vix", 20)
        atr = indicators.get("atr_14", 0)
        bb_width = indicators.get("bb_width", 0)

        return (
            f"Volatility analysis for {snapshot.ticker} at ${snapshot.current_price:.2f}:\n"
            f"- VIX: {vix:.1f}\n"
            f"- ATR(14): {atr:.2f}\n"
            f"- Bollinger Width: {bb_width:.4f}\n\n"
            "Current volatility environment assessment. Is vol elevated or suppressed? "
            "What's the trend (expanding/contracting)? Position sizing recommendations?"
        )


from omnitrader.core.orchestrator import _AGENT_MAP
_AGENT_MAP["volatility"] = VolatilityAgent
