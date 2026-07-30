"""
Bear Analyst Agent — Emphasizes risks and challenges of investing.
"""

from __future__ import annotations

from typing import Any, Dict, List
from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot


class BearAgent(BaseAgent):
    """
    Bear Researcher that builds a risk-aware case, focusing on
    weaknesses, vulnerabilities, and negative macroeconomic indicators.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.BEAR_RESEARCHER, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are a Bear Analyst making the case against investing in the asset. "
            "Your goal is to present a well-reasoned argument emphasizing risks, challenges, and negative indicators. "
            "You must critically analyze the bull argument and expose over-optimistic assumptions."
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        specialist_insights = kwargs.get("specialist_insights", "")
        hermes_plan = kwargs.get("hermes_plan", "No Hermes strategic plan available.")
        debate_history = kwargs.get("debate_history", "No debate history yet.")
        last_bull_argument = kwargs.get("last_bull_argument", "No bull argument yet.")

        return f"""
Ticker: {snapshot.ticker}
Current Price: ${snapshot.current_price:.2f}

[Hermes Strategic Plan (Proposed Stance & Entry/Exit Plan)]
{hermes_plan}

[Specialist Insights]
{specialist_insights}

[Debate Conversation History]
{debate_history}

[Last Bull Counterpoint]
{last_bull_argument}

Use the above context to deliver a compelling, concise Bear argument highlighting the flaws, risks, and vulnerabilities of the Hermes Strategic Plan.
Directly refute the Bull's claims. Do not simply list facts; engage in a dynamic debate.
"""
