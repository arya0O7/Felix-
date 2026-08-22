"""Research Analyst — analyzes experiments, benchmarks, strategy performance."""

from __future__ import annotations

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class ResearchAnalystAgent(BaseAgent):
    name = "research_analyst"
    description = "Analyze research experiments, benchmarks, strategy performance, parameter comparisons."
    capabilities = ["research", "experiment", "benchmark", "strategy", "parameter", "ab test", "hypothesis"]
    required_permissions = ["read:research"]
    tools = ["research"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("research", {"limit": 20})
            data = result.get("result", [])
            experiments = data if isinstance(data, list) else []
            summary = f"Experiments found: {len(experiments)}"
            active = [e for e in experiments if e.get("status", "").lower() == "running"]
            if active:
                summary += f" | Active: {len(active)}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details={"experiments": experiments, "count": len(experiments)},
                tools_used=["research"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Research systems error", error=str(e))
