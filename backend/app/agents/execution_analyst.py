"""Execution Analyst — investigates execution quality, broker latency, order lifecycle."""

from __future__ import annotations

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class ExecutionAnalystAgent(BaseAgent):
    name = "execution_analyst"
    description = "Investigate execution quality, slippage, fills, broker latency, order lifecycle."
    capabilities = ["execution", "fill", "order", "slippage", "broker", "latency", "ticket"]
    required_permissions = ["read:broker"]
    tools = ["broker_status", "trade_search"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("broker_status", {})
            data = result.get("result", {})
            state = data.get("state", "unknown")
            balance = data.get("account_balance")
            summary = f"Broker: {state}"
            if balance:
                summary += f" | Balance: ${balance:,.2f}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details=data, tools_used=["broker_status"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Execution systems error", error=str(e))
