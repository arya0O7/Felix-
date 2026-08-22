"""Quant Research Laboratory REST API (Phase 22.7)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.research_lab.engine import ResearchLabEngine

router = APIRouter()

_engine: ResearchLabEngine | None = None


def set_research_lab_engine(engine: ResearchLabEngine) -> None:
    global _engine
    _engine = engine


def _eng() -> ResearchLabEngine:
    if not _engine:
        raise HTTPException(503, "Research Lab not initialized")
    return _engine


@router.get("")
async def list_experiments(status: str | None = None, limit: int = 50) -> list[dict]:
    return await _eng().list_experiments(status=status, limit=limit)


@router.post("")
async def create_experiment(name: str, description: str = "",
                            hypothesis: str = "", strategy_id: str | None = None,
                            dataset_id: str | None = None) -> dict:
    exp = await _eng().create_experiment(
        name=name, description=description, hypothesis=hypothesis,
        strategy_id=strategy_id, dataset_id=dataset_id,
    )
    return {"id": exp["id"], "name": exp["name"], "status": "created"}


async def get_experiment(exp_id: str) -> dict:
    exp = await _eng().get_experiment(exp_id)
    if not exp:
        raise HTTPException(404, "Experiment not found")
    return exp


@router.post("/{exp_id}/run")
async def run_experiment(exp_id: str) -> dict:
    try:
        run = await _eng().run_experiment(exp_id)
        return {"run_id": run["id"], "status": "completed", "results": run["results"]}
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@router.get("/{exp_id}/runs")
async def get_runs(exp_id: str, limit: int = 20) -> list[dict]:
    return await _eng().get_runs(exp_id, limit=limit)


@router.get("/compare")
async def compare_strategies(strategy_a: str = Query(...), strategy_b: str = Query(...)) -> dict:
    return await _eng().compare_strategies(strategy_a, strategy_b)


@router.get("/analytics")
async def get_analytics() -> dict:
    return await _eng().get_analytics()


@router.get("/datasets")
async def list_datasets(limit: int = 20) -> list[dict]:
    return await _eng().list_datasets(limit=limit)


# Registered last, on purpose. Starlette resolves routes in registration order,
# so a "/{exp_id}" route declared above would shadow /compare, /analytics and
# /datasets — each would be served as get_experiment(exp_id="compare").
router.add_api_route("/{exp_id}", get_experiment, methods=["GET"])
