"""Copilot Service — facade for engine."""

from __future__ import annotations
from typing import Any

from app.copilot.contracts import ChatRequest, ChatResponse
from app.copilot.engine import CopilotEngine


_copilot: CopilotEngine | None = None


def get_copilot() -> CopilotEngine:
    global _copilot
    if _copilot is None:
        _copilot = CopilotEngine()
    return _copilot


class CopilotService:
    def __init__(self) -> None:
        self.engine = get_copilot()

    async def chat(self, request: ChatRequest) -> ChatResponse:
        return await self.engine.chat(request)

    def get_history(self, conversation_id: str) -> list[dict]:
        return self.engine.get_history(conversation_id)

    def get_tools(self) -> list[dict]:
        return self.engine.get_tools()

    def search(self, query: str, limit: int = 10) -> dict:
        return {"results": [], "total": 0, "query": query}
