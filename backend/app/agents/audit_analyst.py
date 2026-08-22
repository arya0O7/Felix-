"""Audit Analyst — explains historical decisions, traces, stories."""

from __future__ import annotations

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class AuditAnalystAgent(BaseAgent):
    name = "audit_analyst"
    description = "Explain historical decisions, decision traces, trade stories, timeline reconstruction."
    capabilities = ["audit", "trace", "story", "timeline", "history", "why", "decision", "reconstruct"]
    required_permissions = ["read:audit"]
    tools = ["audit_trail"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("audit_trail", {"limit": 20})
            data = result.get("result", [])
            records = data if isinstance(data, list) else []
            summary = f"Audit records: {len(records)}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details={"records": records},
                tools_used=["audit_trail"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Audit systems error", error=str(e))
