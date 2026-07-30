"""Risk Analyst — explains risk decisions, drawdown, exposure, rejections."""

from __future__ import annotations
from typing import Any
from app.agents.base import BaseAgent, AgentContext, AgentResponse


class RiskAnalystAgent(BaseAgent):
    name = "risk_analyst"
    description = "Explain risk decisions, drawdown, exposure, portfolio constraints, rejection analysis."
    capabilities = ["risk", "rejected", "drawdown", "budget", "committee", "approval",
                    "constraint", "policy", "exposure"]
    required_permissions = ["read:risk"]
    tools = ["risk_status", "portfolio"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        all_tools, details = [], {}
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("risk_status", {})
            data = result.get("result", {})
            details["risk"] = data
            all_tools.append("risk_status")
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary=f"Risk systems error", error=str(e))

        summary = f"Risk policy active: {details.get('risk', {}).get('policy_active', 'unknown')}"
        if details.get("risk", {}).get("recent_evaluations"):
            summary += f" | Recent evaluations: {len(details['risk']['recent_evaluations'])}"
        return AgentResponse(agent_name=self.name, summary=summary, details=details, tools_used=all_tools)
