"""AI Platform REST API (Phase 22.1).

Unified API for all AI platform capabilities: LLM gateway, tools, memory,
permissions, observability, configuration.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.ai.platform import get_ai_platform
from app.core.security import AuthPrincipal, require_permissions

router = APIRouter()


class GenerateRequest(BaseModel):
    prompt: str
    workflow: str = "copilot"
    user_id: str | None = None
    conversation_id: str | None = None
    model: str | None = None
    use_cache: bool = True
    retrieve_context: bool = True


class GenerateResponse(BaseModel):
    response: str
    model: str = ""
    provider: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    sources: list[dict] = Field(default_factory=list)
    confidence: float = 0.0
    cached: bool = False


@router.post("/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
    principal: AuthPrincipal = Depends(require_permissions("use:ai")),
) -> GenerateResponse:
    """Generate a response using the full AI pipeline."""
    platform = get_ai_platform()
    result = await platform.generate(
        prompt=request.prompt,
        workflow=request.workflow,
        user_id=principal.subject,
        conversation_id=request.conversation_id,
        model=request.model,
        use_cache=request.use_cache,
        retrieve_context=request.retrieve_context,
    )
    return GenerateResponse(**result)


@router.get("/tools")
async def list_tools(
    principal: AuthPrincipal = Depends(require_permissions("use:ai")),
) -> list[dict]:
    """List all registered AI tools."""
    platform = get_ai_platform()
    return [
        {"name": t.name, "description": t.description,
         "category": t.category, "permissions": t.permissions}
        for t in platform.tools.list_tools(permissions=principal.permissions)
    ]


@router.get("/prompts")
async def list_prompts(
    _: AuthPrincipal = Depends(require_permissions("use:ai")),
) -> list[dict]:
    """List all registered prompt templates."""
    platform = get_ai_platform()
    return platform.prompts.list_prompts()


@router.get("/config")
async def get_config(
    _: AuthPrincipal = Depends(require_permissions("read:config")),
) -> dict:
    """Get AI platform configuration (no secrets)."""
    platform = get_ai_platform()
    return platform.config.to_dict()


@router.get("/permissions/{user_id}")
async def get_permissions(
    user_id: str,
    principal: AuthPrincipal = Depends(require_permissions("read:permissions")),
) -> dict:
    """Get available permissions for a user."""
    platform = get_ai_platform()
    if principal.role != "admin" and user_id != principal.subject:
        raise HTTPException(status_code=403, detail="Cannot inspect another user")
    role = platform.permissions.get_role(user_id)
    perms = platform.permissions.get_available_permissions(user_id)
    return {"user_id": user_id, "role": role.value, "permissions": perms}


@router.get("/memory/context")
async def get_memory_context(
    principal: AuthPrincipal = Depends(require_permissions("use:ai")),
) -> dict:
    """Get current AI memory context."""
    platform = get_ai_platform()
    platform.memory.check_daily_reset()
    return {"user_id": principal.subject, **platform.memory.get_context()}


@router.get("/health")
async def ai_health(
    _: AuthPrincipal = Depends(require_permissions("read:system")),
) -> dict:
    """AI platform health check."""
    platform = get_ai_platform()
    providers = await platform.gateway.health()
    return {
        "status": "healthy",
        "providers": providers,
        "tools_registered": platform.tools.count(),
        "cache_stats": platform.cache.stats(),
    }


@router.get("/metrics")
async def ai_metrics(
    _: AuthPrincipal = Depends(require_permissions("read:metrics")),
) -> dict:
    """AI platform observability metrics."""
    platform = get_ai_platform()
    return platform.get_metrics()


@router.post("/config/workflow")
async def set_workflow_config(
    workflow: str,
    config: dict,
    _: object = Depends(require_permissions("manage:ai")),
) -> dict:
    """Update configuration for a specific workflow."""
    platform = get_ai_platform()
    platform.config.set_workflow(workflow, config)
    return {"status": "updated", "workflow": workflow}


@router.post("/cache/clear")
async def clear_cache(
    _: object = Depends(require_permissions("manage:ai")),
) -> dict:
    """Clear the AI response cache."""
    platform = get_ai_platform()
    platform.cache.clear()
    return {"status": "cleared"}
