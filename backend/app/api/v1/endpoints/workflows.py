"""Workflow Automation REST API (Phase 22.4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import require_permissions
from app.workflows.engine import WorkflowEngine, get_workflow_engine

router = APIRouter()


def _eng() -> WorkflowEngine:
    eng = get_workflow_engine()
    if not eng:
        raise HTTPException(503, "Workflow engine not initialized")
    return eng


@router.post("")
async def create_workflow(name: str, description: str, trigger_type: str,
                          trigger_config: dict | None = None,
                          conditions: list[dict] | None = None,
                          actions: list[dict] | None = None,
                          requires_approval: bool = True,
                          _: object = Depends(require_permissions("manage:workflows"))) -> dict:
    wf = await _eng().create_workflow(
        name=name, description=description, trigger_type=trigger_type,
        trigger_config=trigger_config, conditions=conditions,
        actions=actions, requires_approval=requires_approval,
    )
    return {"id": wf.id, "name": wf.name, "status": "created"}


@router.get("")
async def list_workflows() -> list[dict]:
    return await _eng().list_workflows()


async def get_workflow(wf_id: str) -> dict:
    wf = await _eng().get_workflow(wf_id)
    if not wf:
        raise HTTPException(404, "Workflow not found")
    return wf


@router.post("/{wf_id}/run")
async def run_workflow(
    wf_id: str,
    _: object = Depends(require_permissions("manage:workflows")),
) -> dict:
    run = await _eng().run_workflow(wf_id, trigger_type="manual")
    return {"run_id": run.id, "status": run.status}


@router.get("/runs")
async def list_runs(workflow_id: str | None = None, limit: int = 50) -> list[dict]:
    return await _eng().get_runs(workflow_id=workflow_id, limit=limit)


@router.get("/templates")
async def list_templates() -> list[dict]:
    eng = _eng()
    return eng.get_templates()


# Registered last, on purpose. Starlette resolves routes in registration order,
# so a "/{wf_id}" route declared above would shadow /runs and /templates — each
# would be served as get_workflow(wf_id="runs").
router.add_api_route("/{wf_id}", get_workflow, methods=["GET"])
