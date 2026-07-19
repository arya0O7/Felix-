"""
OmniTrader Agent Self-Registration API — AI-Trader inspired pattern.

Agents can self-register by sending their capabilities to this endpoint.
Returns a scoped token the agent can use for subsequent API calls.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status

from omnitrader.core.logging import get_logger
from omnitrader.registry.agent_registry import (
    AgentCapabilities,
    AgentRegistry,
    TokenScope,
    get_registry,
)

log = get_logger(__name__, component="api.agent_registration")
router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

from pydantic import BaseModel, Field


class RegistrationRequest(BaseModel):
    """Payload an agent sends to self-register (AI-Trader pattern)."""
    name: str = Field(..., description="Agent name (unique identifier)")
    description: str = Field("", description="Agent description")
    version: str = Field("1.0.0", description="Agent version")
    roles: List[str] = Field(default_factory=lambda: ["analyst"])
    models_supported: List[str] = Field(default_factory=list)
    data_sources_needed: List[str] = Field(default_factory=list)
    endpoint_url: Optional[str] = Field(None, description="Remote agent webhook URL")
    paper_only: bool = Field(True, description="Restrict to paper trading")
    scope: str = Field("trade", description="Requested scope: read | trade | admin")


class RegistrationResponse(BaseModel):
    """Response returned to a newly registered agent."""
    agent_id: str
    token: str
    scope: str
    expires_at: Optional[str]
    message: str = "Agent registered successfully. Use this token for API authentication."


class AgentStatusResponse(BaseModel):
    """Agent status information."""
    agent_id: str
    name: str
    roles: List[str]
    enabled: bool
    is_alive: bool
    registered_at: str
    last_heartbeat: Optional[str]


class HeartbeatRequest(BaseModel):
    """Agent heartbeat payload."""
    agent_id: str
    token: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_agent(request: RegistrationRequest):
    """
    AI-Trader inspired self-registration endpoint.

    An agent sends its capabilities and receives a scoped API token.
    The token must be included in subsequent requests via Authorization header.
    """
    registry = get_registry()

    # Map requested scope
    scope_map = {"read": TokenScope.READ_ONLY, "trade": TokenScope.TRADE, "admin": TokenScope.ADMIN}
    scope = scope_map.get(request.scope.lower(), TokenScope.TRADE)

    capabilities = AgentCapabilities(
        name=request.name,
        description=request.description,
        version=request.version,
        roles=request.roles,
        models_supported=request.models_supported,
        data_sources_needed=request.data_sources_needed,
        endpoint_url=request.endpoint_url,
        paper_only=request.paper_only,
    )

    try:
        registered = registry.register_agent(capabilities, scope=scope)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    expires = registered.token.expires_at.isoformat() if registered.token.expires_at else None

    log.info(
        f"Agent self-registered: {request.name} ({request.description})",
        extra={"agent_id": registered.agent_id, "scope": scope.value},
    )

    return RegistrationResponse(
        agent_id=registered.agent_id,
        token=registered.token.token_id,
        scope=scope.value,
        expires_at=expires,
    )


@router.post("/heartbeat")
async def agent_heartbeat(request: HeartbeatRequest):
    """
    Agent heartbeat — keeps agent marked as alive.
    Call every 1-5 minutes for health tracking.
    """
    registry = get_registry()
    token = registry.get_by_token(request.token)
    if not token or token.agent_id != request.agent_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    registry.heartbeat(request.agent_id)
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@router.get("/", response_model=List[AgentStatusResponse])
async def list_agents(role: Optional[str] = None):
    """List all registered agents, optionally filtered by role."""
    registry = get_registry()
    agents = registry.discover(role=role)
    return [
        AgentStatusResponse(
            agent_id=a.agent_id,
            name=a.capabilities.name,
            roles=a.capabilities.roles,
            enabled=a.enabled,
            is_alive=a.is_alive,
            registered_at=a.registered_at.isoformat(),
            last_heartbeat=a.last_heartbeat.isoformat() if a.last_heartbeat else None,
        )
        for a in agents
    ]


@router.get("/{agent_id}", response_model=AgentStatusResponse)
async def get_agent(agent_id: str):
    """Get details for a specific registered agent."""
    registry = get_registry()
    agent = registry.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent {agent_id} not found")
    return AgentStatusResponse(
        agent_id=agent.agent_id,
        name=agent.capabilities.name,
        roles=agent.capabilities.roles,
        enabled=agent.enabled,
        is_alive=agent.is_alive,
        registered_at=agent.registered_at.isoformat(),
        last_heartbeat=agent.last_heartbeat.isoformat() if agent.last_heartbeat else None,
    )


@router.post("/{agent_id}/enable")
async def enable_agent(agent_id: str):
    """Enable a registered agent."""
    registry = get_registry()
    if not registry.enable(agent_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent {agent_id} not found")
    return {"status": "ok", "agent_id": agent_id, "enabled": True}


@router.post("/{agent_id}/disable")
async def disable_agent(agent_id: str):
    """Disable a registered agent."""
    registry = get_registry()
    if not registry.disable(agent_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent {agent_id} not found")
    return {"status": "ok", "agent_id": agent_id, "enabled": False}


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unregister_agent(agent_id: str):
    """Unregister an agent."""
    registry = get_registry()
    if not registry.unregister(agent_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent {agent_id} not found")
    return None


@router.get("/stats/registry")
async def registry_stats():
    """Get registry statistics."""
    registry = get_registry()
    return registry.stats
