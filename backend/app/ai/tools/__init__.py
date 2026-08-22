"""Tool Registry — every subsystem exposes AI tools as plugins."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

logger = logging.getLogger(__name__)


@dataclass
class ToolSchema:
    """Schema for a registered AI tool."""
    name: str
    description: str
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    permissions: list[str] = field(default_factory=list)
    timeout_seconds: float = 30.0
    category: str = "general"
    tags: list[str] = field(default_factory=list)


class ToolRegistry:
    """Central registry for all AI tools.

    Every Hermes X subsystem registers tools here. The AI planner
    (LLM with tool calling) sees all registered tools as available
    functions it can invoke.

    Tools are READ-ONLY by default.
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolSchema] = {}
        self._handlers: dict[str, Callable] = {}

    def register(self, schema: ToolSchema, handler: Callable | None = None) -> None:
        """Register a tool with its schema and optional handler."""
        self._tools[schema.name] = schema
        if handler:
            self._handlers[schema.name] = handler
        logger.info("Registered AI tool: %s (%s)", schema.name, schema.category)

    def get_schema(self, name: str) -> ToolSchema | None:
        return self._tools.get(name)

    def get_handler(self, name: str) -> Callable | None:
        return self._handlers.get(name)

    def list_tools(
        self,
        category: str | None = None,
        permissions: set[str] | frozenset[str] | None = None,
    ) -> list[ToolSchema]:
        """List tools, optionally filtered by category and permissions."""
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        if permissions is not None:
            tools = [
                tool
                for tool in tools
                if set(tool.permissions).issubset(permissions)
            ]
        return tools

    def to_openai_tools(
        self,
        names: list[str] | None = None,
        permissions: set[str] | frozenset[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Convert registered tools to OpenAI function calling format."""
        tools = []
        for name, schema in self._tools.items():
            if names and name not in names:
                continue
            if permissions is not None and not set(schema.permissions).issubset(permissions):
                continue
            tools.append({
                "type": "function",
                "function": {
                    "name": schema.name,
                    "description": schema.description,
                    "parameters": schema.input_schema,
                },
            })
        return tools

    async def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        granted_permissions: set[str] | frozenset[str] | None = None,
    ) -> dict[str, Any]:
        """Execute a tool by name with arguments."""
        schema = self._tools.get(name)
        if not schema:
            return {"error": f"Tool not found: {name}"}

        handler = self._handlers.get(name)
        if not handler:
            return {"error": f"No handler for tool: {name}"}

        required = set(schema.permissions)
        granted = set(granted_permissions or ())
        if not required.issubset(granted):
            return {
                "error": "Insufficient permissions",
                "missing_permissions": sorted(required - granted),
            }

        try:
            result = await handler(**arguments)
            return {"result": result}
        except Exception as e:
            logger.error("Tool %s failed: %s", name, e)
            return {"error": str(e)}

    def count(self) -> int:
        return len(self._tools)


_registry: ToolRegistry | None = None


def get_tool_registry() -> ToolRegistry:
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
    return _registry
