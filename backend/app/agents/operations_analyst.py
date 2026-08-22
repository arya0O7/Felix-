"""Operations Analyst — monitors platform health, metrics, broker connectivity."""

from __future__ import annotations

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class OperationsAnalystAgent(BaseAgent):
    name = "operations_analyst"
    description = "Monitor platform health, infrastructure, services, metrics, broker connectivity."
    capabilities = ["health", "status", "uptime", "service", "queue", "infra", "system", "error"]
    required_permissions = ["read:system"]
    tools = ["system_health"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("system_health", {})
            data = result.get("result", {})
            services = data.get("services", {})
            status_str = "all up" if all(v == "up" for v in services.values()) else f"degraded: {services}"
            summary = f"System: {status_str}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details=data, tools_used=["system_health"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Operations systems error", error=str(e))
