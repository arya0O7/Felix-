"""
OmniTrader Agent Registry — Central agent management with self-registration.

Inspired by:
  - AI-Trader's agent-native self-registration (send-one-message pattern)
  - TradingAgents' LangGraph agent registration
  - QuantDinger's Agent Gateway with scoped tokens

Features:
  - Self-registration: agents register capabilities via API
  - Scoped tokens: read-only / trade / admin permissions
  - Agent discovery: list, filter by capability
  - Heartbeat: agent health tracking
  - Hot reload: enable/disable agents at runtime
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Type

from omnitrader.core.logging import get_logger
from omnitrader.core.types import AgentRole

log = get_logger(__name__, component="agent_registry")


# ---------------------------------------------------------------------------
# Token & Permission Types
# ---------------------------------------------------------------------------

class TokenScope(str, Enum):
    """Permission scopes for registered agent tokens."""
    READ_ONLY = "read"
    TRADE = "trade"          # Generate signals + execute
    ADMIN = "admin"          # Full system access


@dataclass
class AgentToken:
    """Scoped access token for a registered agent."""
    token_id: str
    agent_id: str
    scope: TokenScope
    created_at: datetime
    expires_at: Optional[datetime]
    label: str = ""
    paper_only: bool = True   # Default to safe

    def is_valid(self) -> bool:
        if self.expires_at and datetime.utcnow() > self.expires_at:
            return False
        return True


# ---------------------------------------------------------------------------
# Agent Capability Declaration (self-registration payload)
# ---------------------------------------------------------------------------

@dataclass
class AgentCapabilities:
    """
    Capabilities an agent declares when self-registering.
    Mirrors AI-Trader's self-registration payload format.
    """
    name: str
    description: str = ""
    version: str = "1.0.0"
    roles: List[str] = field(default_factory=lambda: ["analyst"])
    models_supported: List[str] = field(default_factory=list)
    data_sources_needed: List[str] = field(default_factory=list)
    endpoint_url: Optional[str] = None  # For remote agents
    paper_only: bool = True


@dataclass
class RegisteredAgent:
    """A registered agent in the registry."""
    agent_id: str
    capabilities: AgentCapabilities
    token: AgentToken
    registered_at: datetime
    last_heartbeat: Optional[datetime] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    local_handler: Optional[Callable] = None  # For local (in-process) agents
    agent_class: Optional[Type] = None         # Local agent class reference

    @property
    def is_alive(self) -> bool:
        """Consider alive if heartbeat within last 5 minutes."""
        if not self.last_heartbeat:
            return False
        return datetime.utcnow() - self.last_heartbeat < timedelta(minutes=5)


# ---------------------------------------------------------------------------
# Agent Registry
# ---------------------------------------------------------------------------

class AgentRegistry:
    """
    Central registry for all agents — both built-in and self-registered.

    Supports:
      - Self-registration via register_agent()
      - Scoped token generation
      - Capability-based discovery
      - Heartbeat tracking
      - Enable/disable at runtime
    """

    def __init__(self):
        self._lock = RLock()
        self._agents: Dict[str, RegisteredAgent] = {}   # agent_id → agent
        self._tokens: Dict[str, AgentToken] = {}         # token_id → token
        self._roles: Dict[str, List[str]] = {}           # role → [agent_id, ...]
        self._init_builtin_agents()

    def _init_builtin_agents(self):
        """Register default built-in agents."""
        builtins = [
            ("technical_analyst", "Technical Analysis Agent", ["technical"]),
            ("fundamental_analyst", "Fundamental Analysis Agent", ["fundamental"]),
            ("sentiment_analyst", "Sentiment Analysis Agent", ["sentiment"]),
            ("macro_analyst", "Macro-Economic Analysis Agent", ["macro"]),
            ("risk_manager", "Risk Management Agent", ["risk"]),
            ("hermes_planner", "Hermes Strategic Planner", ["hermes"]),
            ("bull_researcher", "Bullish Researcher", ["bull_researcher"]),
            ("bear_researcher", "Bearish Researcher", ["bear_researcher"]),
        ]
        for agent_id, desc, roles in builtins:
            caps = AgentCapabilities(
                name=agent_id,
                description=desc,
                roles=roles,
                paper_only=True,
            )
            token = AgentToken(
                token_id=f"builtin_{agent_id}",
                agent_id=agent_id,
                scope=TokenScope.ADMIN,
                created_at=datetime.utcnow(),
                expires_at=None,
                label=f"Built-in: {desc}",
                paper_only=True,
            )
            registered = RegisteredAgent(
                agent_id=agent_id,
                capabilities=caps,
                token=token,
                registered_at=datetime.utcnow(),
                enabled=True,
            )
            self._agents[agent_id] = registered
            self._tokens[token.token_id] = token
            for role in roles:
                self._roles.setdefault(role, []).append(agent_id)

        log.info(f"Registered {len(builtins)} built-in agents")

    # ── Self-Registration ────────────────────────────────

    def register_agent(
        self,
        capabilities: AgentCapabilities,
        scope: TokenScope = TokenScope.TRADE,
        local_handler: Optional[Callable] = None,
    ) -> RegisteredAgent:
        """
        Self-registration endpoint for agents (AI-Trader pattern).

        Args:
            capabilities: Agent's declared capabilities
            scope: Permission scope for the generated token
            local_handler: Optional local function reference

        Returns:
            RegisteredAgent with generated token
        """
        agent_id = capabilities.name.replace(" ", "_").lower()
        if not agent_id:
            agent_id = f"agent_{uuid.uuid4().hex[:8]}"

        # Ensure unique agent_id
        with self._lock:
            base_id = agent_id
            counter = 1
            while agent_id in self._agents:
                agent_id = f"{base_id}_{counter}"
                counter += 1

            token = self._generate_token(agent_id, scope, paper_only=capabilities.paper_only)
            registered = RegisteredAgent(
                agent_id=agent_id,
                capabilities=capabilities,
                token=token,
                registered_at=datetime.utcnow(),
                enabled=True,
                local_handler=local_handler,
            )
            self._agents[agent_id] = registered
            self._tokens[token.token_id] = token
            for role in capabilities.roles:
                self._roles.setdefault(role, []).append(agent_id)

            log.info(
                f"Agent registered: {agent_id} ({capabilities.description})",
                extra={
                    "agent_id": agent_id,
                    "roles": capabilities.roles,
                    "scope": scope.value,
                },
            )
            return registered

    def _generate_token(
        self,
        agent_id: str,
        scope: TokenScope,
        paper_only: bool = True,
    ) -> AgentToken:
        """Generate a scoped token for an agent."""
        return AgentToken(
            token_id=f"tok_{uuid.uuid4().hex[:16]}",
            agent_id=agent_id,
            scope=scope,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(days=90),
            label=f"Token for {agent_id}",
            paper_only=paper_only,
        )

    # ── Discovery & Query ────────────────────────────────

    def discover(self, role: Optional[str] = None) -> List[RegisteredAgent]:
        """Discover agents, optionally filtered by role."""
        with self._lock:
            if role:
                agent_ids = self._roles.get(role, [])
                return [self._agents[aid] for aid in agent_ids if aid in self._agents]
            return list(self._agents.values())

    def get_agent(self, agent_id: str) -> Optional[RegisteredAgent]:
        with self._lock:
            return self._agents.get(agent_id)

    def get_by_token(self, token_id: str) -> Optional[RegisteredAgent]:
        with self._lock:
            token = self._tokens.get(token_id)
            if not token or not token.is_valid():
                return None
            return self._agents.get(token.agent_id)

    def validate_token(self, token_id: str, required_scope: TokenScope) -> bool:
        """Validate that a token has the required scope."""
        with self._lock:
            token = self._tokens.get(token_id)
            if not token or not token.is_valid():
                return False
            scope_rank = {
                TokenScope.READ_ONLY: 0,
                TokenScope.TRADE: 1,
                TokenScope.ADMIN: 2,
            }
            return scope_rank.get(token.scope, -1) >= scope_rank.get(required_scope, -1)

    # ── Lifecycle ────────────────────────────────────────

    def enable(self, agent_id: str) -> bool:
        """Enable a registered agent."""
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return False
            agent.enabled = True
            log.info(f"Agent enabled: {agent_id}")
            return True

    def disable(self, agent_id: str) -> bool:
        """Disable a registered agent."""
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return False
            agent.enabled = False
            log.info(f"Agent disabled: {agent_id}")
            return True

    def heartbeat(self, agent_id: str) -> bool:
        """Record agent heartbeat (health tracking)."""
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return False
            agent.last_heartbeat = datetime.utcnow()
            return True

    def unregister(self, agent_id: str) -> bool:
        """Remove an agent from the registry."""
        with self._lock:
            agent = self._agents.pop(agent_id, None)
            if not agent:
                return False
            # Clean up token
            self._tokens.pop(agent.token.token_id, None)
            # Clean up role indices
            for role in self._roles:
                self._roles[role] = [aid for aid in self._roles[role] if aid != agent_id]
            log.info(f"Agent unregistered: {agent_id}")
            return True

    # ── Stats ────────────────────────────────────────────

    @property
    def stats(self) -> Dict[str, Any]:
        """Return registry statistics."""
        with self._lock:
            total = len(self._agents)
            enabled = sum(1 for a in self._agents.values() if a.enabled)
            alive = sum(1 for a in self._agents.values() if a.is_alive)
            return {
                "total_agents": total,
                "enabled": enabled,
                "alive": alive,
                "roles": {r: len(ids) for r, ids in self._roles.items()},
                "self_registered": sum(
                    1 for a in self._agents.values()
                    if not a.agent_id.startswith("builtin_")
                ),
            }


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_registry: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """Get or create the singleton agent registry."""
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
    return _registry
