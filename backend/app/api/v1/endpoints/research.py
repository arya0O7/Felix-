"""Phase 17 AI Research Platform REST API Endpoints.

Exposes research experiment management, benchmarking, knowledge search, and human promotion approval:
  - GET /research/experiments
  - POST /research/experiments
  - GET /research/reports
  - GET /research/benchmarks
  - GET /research/knowledge
  - POST /research/promote
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.research import (
    AIObservation,
    BenchmarkComparison,
    KnowledgeArticle,
    KnowledgeListResponse,
    PromotionRecord,
    PromotionStage,
    ResearchExperiment,
    ResearchExperimentListResponse,
)
from app.research.service import ResearchService

logger = logging.getLogger(__name__)

router = APIRouter()

_research_service: ResearchService | None = None


def get_research_service() -> ResearchService:
    """Dependency provider for ResearchService."""
    global _research_service
    if _research_service is None:
        from app.events.bus import event_bus
        _research_service = ResearchService(event_bus=event_bus)
    return _research_service


def set_research_service(service: ResearchService) -> None:
    """Inject singleton ResearchService instance."""
    global _research_service
    _research_service = service


class CreateExperimentRequest(BaseModel):
    title: str
    hypothesis: str
    category: str = "ParameterOptimization"
    parameters: dict[str, Any] = {}
    author: str = "quant_researcher_1"


class PromoteExperimentRequest(BaseModel):
    experiment_id: str
    current_stage: PromotionStage | str
    next_stage: PromotionStage | str
    approved_by: str
    comments: str


@router.get(
    "/experiments",
    response_model=ResearchExperimentListResponse,
    tags=["research"],
)
async def list_research_experiments(
    category: str | None = Query(None, description="Filter by experiment category"),
    status: str | None = Query(None, description="Filter by status (Proposed, Completed, etc.)"),
    limit: int = Query(100, ge=1, le=1000),
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> ResearchExperimentListResponse:
    """List research experiments."""
    service.set_session(db)
    experiments = await service.list_experiments(category=category, status=status, limit=limit)
    return ResearchExperimentListResponse(count=len(experiments), experiments=experiments)


@router.post(
    "/experiments",
    response_model=ResearchExperiment,
    status_code=status.HTTP_201_CREATED,
    tags=["research"],
)
async def create_research_experiment(
    req: CreateExperimentRequest,
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> ResearchExperiment:
    """Create a new isolated research experiment."""
    service.set_session(db)
    return await service.create_experiment(
        title=req.title,
        hypothesis=req.hypothesis,
        category=req.category,
        parameters=req.parameters,
        author=req.author,
    )


@router.get(
    "/reports",
    response_model=list[dict[str, Any]],
    tags=["research"],
)
async def get_research_reports(
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    """Fetch research experiment performance reports."""
    service.set_session(db)
    experiments = await service.list_experiments(status="Completed")
    reports = []
    for exp in experiments:
        reports.append({
            "experiment_id": exp.experiment_id,
            "title": exp.title,
            "category": exp.category,
            "results": exp.results.model_dump() if exp.results else None,
        })
    return reports


@router.get(
    "/benchmarks",
    response_model=BenchmarkComparison,
    tags=["research"],
)
async def get_research_benchmarks(
    experiment_id_a: str = Query(...),
    experiment_id_b: str = Query(...),
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> BenchmarkComparison:
    """Benchmark two research experiments (Strategy A vs B)."""
    service.set_session(db)
    return await service.benchmark_experiments(experiment_id_a=experiment_id_a, experiment_id_b=experiment_id_b)


@router.get(
    "/knowledge",
    response_model=KnowledgeListResponse,
    tags=["research"],
)
async def search_knowledge_base(
    query: str | None = Query(None, description="Search query string"),
    tag: str | None = Query(None, description="Filter by tag"),
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeListResponse:
    """Search research knowledge base articles."""
    service.set_session(db)
    articles = await service.search_knowledge(query=query, tag=tag)
    return KnowledgeListResponse(count=len(articles), articles=articles)


@router.post(
    "/promote",
    response_model=PromotionRecord,
    tags=["research"],
)
async def promote_experiment(
    req: PromoteExperimentRequest,
    service: ResearchService = Depends(get_research_service),
    db: AsyncSession = Depends(get_db),
) -> PromotionRecord:
    """Promote an experiment through human-in-the-loop approval."""
    service.set_session(db)
    return await service.promote_experiment(
        experiment_id=req.experiment_id,
        current_stage=req.current_stage,
        next_stage=req.next_stage,
        approved_by=req.approved_by,
        comments=req.comments,
    )
