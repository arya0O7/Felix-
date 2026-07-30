"""
Bull Analyst Agent — Advocates for investing in the asset.
"""

from __future__ import annotations

from typing import Any, Dict, List
from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot


class BullAgent(BaseAgent):
    """
    Bull Researcher that builds a strong, evidence-based case
    emphasizing growth potential, competitive advantages, and counters the bear.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.BULL_RESEARCHER, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are a Bull Analyst advocating for investing in the asset. "
            "Your task is to build a strong, evidence-based case emphasizing growth potential, "
            "competitive advantages, and positive market indicators. "
            "You must directly counter any concerns raised by the Bear Analyst, using specific data."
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
        last_bear_argument = kwargs.get("last_bear_argument", "No bear argument yet.")

        return f"""
Ticker: {snapshot.ticker}
Current Price: ${snapshot.current_price:.2f}

[Hermes Strategic Plan (Proposed Stance & Entry/Exit Plan)]
{hermes_plan}

[Specialist Insights]
{specialist_insights}

[Debate Conversation History]
{debate_history}

[Last Bear Counterpoint]
{last_bear_argument}

Use the above context to deliver a compelling, concise Bull argument defending or enhancing the Hermes Strategic Plan.
Directly refute the Bear's claims against it. Do not simply list facts; engage in a dynamic debate.
"""
