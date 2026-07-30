"""Base Agent — common interface for all specialized agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentContext:
    """Shared context passed between collaborating agents."""
    query: str = ""
    user_id: str | None = None
    conversation_id: str | None = None
    intermediate_results: dict[str, Any] = field(default_factory=dict)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    """Standardized response from any agent."""
    agent_name: str
    summary: str
    details: dict[str, Any] = field(default_factory=dict)
    tools_used: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.5
    error: str | None = None


class BaseAgent(ABC):
    """Abstract base for all specialized AI agents.

    Each agent has one responsibility, a defined set of tools,
    explicit permissions, and must never execute trades.
    """

    name: str = "base"
    description: str = ""
    capabilities: list[str] = field(default_factory=list)
    required_permissions: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    timeout_seconds: float = 30.0

    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResponse:
        """Execute the agent's core responsibility."""
        ...

    def can_handle(self, query: str) -> float:
        """Score how well this agent matches the query (0.0 to 1.0)."""
        q = query.lower()
        score = 0.0
        for kw in self.capabilities:
            if kw in q:
                score += 0.15
        return min(score, 1.0)
