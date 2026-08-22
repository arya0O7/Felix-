"""Research Service — Facade for Phase 17 AI Research Platform.

Unifies ResearchEngine, ResearchRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.research.engine import ResearchEngine
from app.research.repository import ResearchRepository
from app.shared.contracts.research import (
    AIObservation,
    BenchmarkComparison,
    KnowledgeArticle,
    PromotionRecord,
    PromotionStage,
    ResearchExperiment,
)

logger = logging.getLogger(__name__)


class ResearchService:
    """Service facade for research operations, benchmarking, and human promotion approval."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = ResearchEngine(event_bus=event_bus)
        self.repository = ResearchRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def create_experiment(
        self, title: str, hypothesis: str, category: str = "ParameterOptimization", parameters: dict[str, Any] | None = None, author: str = "quant_researcher_1"
    ) -> ResearchExperiment:
        """Create a new research experiment."""
        exp = self.engine.create_experiment(title=title, hypothesis=hypothesis, category=category, parameters=parameters, author=author)
        await self.repository.save_experiment(exp)
        return exp

    async def list_experiments(self, category: str | None = None, status: str | None = None, limit: int = 100) -> list[ResearchExperiment]:
        """List research experiments."""
        memory_exps = self.engine.experiment_manager.list_experiments(category=category, status=status, limit=limit)
        if memory_exps:
            return memory_exps
        return await self.repository.list_experiments(category=category, status=status, limit=limit)

    async def benchmark_experiments(self, experiment_id_a: str, experiment_id_b: str) -> BenchmarkComparison:
        """Compare two experiments."""
        return self.engine.benchmark_experiments(experiment_id_a=experiment_id_a, experiment_id_b=experiment_id_b)

    async def generate_ai_observation(self, experiment_id: str | None = None) -> AIObservation:
        """Generate AI Research Assistant observation."""
        return self.engine.generate_ai_observation(experiment_id=experiment_id)

    async def search_knowledge(self, query: str | None = None, tag: str | None = None) -> list[KnowledgeArticle]:
        """Search research knowledge base."""
        return self.engine.knowledge_base.search_articles(query=query, tag=tag)

    async def promote_experiment(
        self, experiment_id: str, current_stage: PromotionStage | str, next_stage: PromotionStage | str, approved_by: str, comments: str
    ) -> PromotionRecord:
        """Promote experiment via human-in-the-loop approval."""
        return self.engine.promote_experiment(
            experiment_id=experiment_id, current_stage=current_stage, next_stage=next_stage, approved_by=approved_by, comments=comments
        )
