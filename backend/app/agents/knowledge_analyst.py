"""Knowledge Analyst — searches knowledge graph for connected entities."""

from __future__ import annotations

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class KnowledgeAnalystAgent(BaseAgent):
    name = "knowledge_analyst"
    description = "Search across Hermes X knowledge graph for connected concepts, entities, and relationships."
    capabilities = ["search", "find", "knowledge", "graph", "connect", "relate", "linked"]
    required_permissions = ["search:knowledge_graph"]
    tools = ["knowledge_graph"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        query = context.query
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("knowledge_graph", {"query": query, "limit": 20})
            data = result.get("result", [])
            nodes = data if isinstance(data, list) else []
            summary = f"Knowledge Graph matches: {len(nodes)}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details={"results": nodes[:10]},
                tools_used=["knowledge_graph"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Knowledge graph error", error=str(e))
