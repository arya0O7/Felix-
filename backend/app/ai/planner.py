"""AI Planner — determines required tools, sequences execution, merges results.

The planner does NOT execute trading actions — it only sequences AI tool calls.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from itertools import count
from typing import Any

from app.ai.tools import ToolRegistry, get_tool_registry

logger = logging.getLogger(__name__)
_step_sequence = count(1)


@dataclass
class PlanStep:
    """One step in an execution plan."""
    tool_name: str
    arguments: dict[str, Any]
    depends_on: list[str] = field(default_factory=list)
    step_id: str = ""

    def __post_init__(self) -> None:
        if not self.step_id:
            self.step_id = f"step-{next(_step_sequence)}"


class ExecutionPlan:
    """Ordered sequence of tool executions with dependency resolution."""
    def __init__(self, steps: list[PlanStep] | None = None) -> None:
        self.steps = steps or []
        self.results: dict[str, Any] = {}


class AIPlanner:
    """Plans multi-tool execution sequences based on user query.

    Analyzes the query, determines which tools are needed, orders them
    by dependency, executes them, and merges results into a coherent response.
    """

    def __init__(self) -> None:
        self._registry: ToolRegistry = get_tool_registry()
        if not self._registry.list_tools():
            # Ensure tools are available even when the planner is used
            # without one of the agents/platform bootstrapping first.
            from app.ai.tools.registry import register_all_tools

            register_all_tools()

    async def plan_and_execute(
        self,
        query: str,
        granted_permissions: set[str] | frozenset[str] | None = None,
    ) -> dict[str, Any]:
        """Analyze query, build execution plan, run tools, return merged results.

        ``granted_permissions=None`` means an unrestricted system-level call;
        pass an explicit set to constrain which tools may run.
        """
        plan = await self._build_plan(query)
        return await self._execute_plan(plan, granted_permissions)

    async def _build_plan(self, query: str) -> ExecutionPlan:
        """Build an execution plan from a natural language query.

        Maps query keywords to required tools and orders them by dependency.
        """
        q = query.lower()
        steps: list[PlanStep] = []

        # Map query terms to tool sequences
        tool_map: list[tuple[list[str], str, dict]] = [
            (["health", "status", "system", "uptime"], "system_health", {}),
            (["position", "portfolio", "exposure", "pnl", "balance"], "portfolio", {}),
            (["risk", "rejected", "drawdown", "committee"], "risk_status", {}),
            (["trade", "order", "fill", "executed"], "trade_search",
             {"limit": 20}),
            (["market", "regime", "session", "volatility"], "market_context", {}),
            (["evidence", "signal"], "evidence", {"limit": 20}),
            (["scenario"], "scenarios", {"limit": 20}),
            (["experiment", "research"], "research", {"limit": 20}),
            (["audit", "trace", "timeline"], "audit_trail", {"limit": 20}),
            (["broker", "connection", "account"], "broker_status", {}),
            (["graph", "search", "find", "connect"], "knowledge_graph",
             {"query": query}),
        ]

        for keywords, tool_name, args in tool_map:
            if any(kw in q for kw in keywords):
                steps.append(PlanStep(tool_name=tool_name, arguments=args))

        if not steps:
            # Default: get system health
            steps.append(PlanStep(tool_name="system_health", arguments={}))

        return ExecutionPlan(steps=steps)

    async def _execute_plan(
        self,
        plan: ExecutionPlan,
        granted_permissions: set[str] | frozenset[str] | None = None,
    ) -> dict[str, Any]:
        """Execute all steps in the plan, respecting dependencies."""
        if granted_permissions is None:
            granted_permissions = frozenset(
                permission
                for tool in self._registry.list_tools()
                for permission in tool.permissions
            )
        completed: set[str] = set()
        results: dict[str, Any] = {}

        while len(completed) < len(plan.steps):
            progress = False
            for step in plan.steps:
                if step.step_id in completed:
                    continue
                # Check dependencies
                if all(dep in completed for dep in step.depends_on):
                    result = await self._registry.execute(
                        step.tool_name, step.arguments, granted_permissions
                    )
                    results[step.tool_name] = result
                    completed.add(step.step_id)
                    progress = True
            if not progress:
                break  # Deadlock or all done

        return results
