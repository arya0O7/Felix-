"""Multi-Agent Intelligence API (Phase 22.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.agents.orchestrator import get_orchestrator
from app.agents.registry import get_agent_registry
from app.core.security import AuthPrincipal, require_permissions

router = APIRouter()


class AgentQueryRequest(BaseModel):
    query: str
    conversation_id: str | None = None
    user_id: str | None = None
    mode: str = "parallel"  # "parallel" | "sequential"
    agents: list[str] | None = None


@router.post("/query")
async def agent_query(
    request: AgentQueryRequest,
    principal: AuthPrincipal = Depends(require_permissions("use:agents")),
) -> dict:
    """Route a query to the appropriate agents and return unified results."""
    orch = get_orchestrator()
    if request.mode == "sequential" and request.agents:
        return await orch.query_sequential(
            query=request.query,
            agent_names=request.agents,
            user_id=principal.subject,
        )
    return await orch.query(
        query=request.query,
        conversation_id=request.conversation_id,
        user_id=principal.subject,
    )


@router.get("")
async def list_agents(
    _: AuthPrincipal = Depends(require_permissions("use:agents")),
) -> list[dict]:
    """List all registered agents with their capabilities."""
    registry = get_agent_registry()
    return registry.list_agents()


@router.get("/capabilities")
async def agent_capabilities(
    _: AuthPrincipal = Depends(require_permissions("use:agents")),
) -> list[dict]:
    """Get all agent capabilities for UI display."""
    registry = get_agent_registry()
    return registry.get_capabilities()
