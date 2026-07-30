"""Hermes AI Copilot REST API (Phase 22).

Strictly read-only. No state modifications allowed.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.copilot.contracts import ChatRequest, ChatResponse
from app.copilot.service import CopilotService
from app.core.security import AuthPrincipal, require_permissions

router = APIRouter()
_svc = CopilotService()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    _: AuthPrincipal = Depends(require_permissions("use:copilot")),
) -> ChatResponse:
    """Send a message to Hermes AI Copilot and get a response."""
    return await _svc.chat(request)


@router.get("/history")
async def get_history(
    conversation_id: str,
    _: AuthPrincipal = Depends(require_permissions("use:copilot")),
) -> list[dict]:
    """Get conversation history for a given conversation ID."""
    return _svc.get_history(conversation_id)


@router.get("/tools")
async def get_tools(
    _: AuthPrincipal = Depends(require_permissions("use:copilot")),
) -> list[dict]:
    """List all available Copilot tools."""
    return _svc.get_tools()


@router.post("/search")
async def search(
    query: str,
    limit: int = 10,
    _: AuthPrincipal = Depends(require_permissions("search:knowledge_graph")),
) -> dict:
    """Semantic search across Hermes X knowledge base."""
    return _svc.search(query, limit=limit)
