"""Research Repository for Phase 17 AI Research Platform."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.research import (
    AIObservationModel,
    BenchmarkModel,
    ExperimentModel,
    KnowledgeBaseModel,
    PromotionRecordModel,
)
from app.shared.contracts.research import (
    AIObservation,
    BenchmarkComparison,
    KnowledgeArticle,
    PromotionRecord,
    ResearchExperiment,
)

logger = logging.getLogger(__name__)


class ResearchRepository:
    """Async database repository for research experiments, benchmarks, and knowledge articles."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_experiments: dict[str, ResearchExperiment] = {}

    async def save_experiment(self, experiment: ResearchExperiment) -> ResearchExperiment:
        """Persist experiment."""
        self._memory_experiments[experiment.experiment_id] = experiment
        if self.session:
            try:
                st_str = experiment.status.value if hasattr(experiment.status, "value") else str(experiment.status)
                res_dict = experiment.results.model_dump() if experiment.results else None

                db_model = ExperimentModel(
                    experiment_id=experiment.experiment_id,
                    title=experiment.title,
                    hypothesis=experiment.hypothesis,
                    category=experiment.category,
                    status=st_str,
                    parameters_json=experiment.parameters,
                    results_json=res_dict,
                    author=experiment.author,
                    created_at=experiment.created_at,
                    completed_at=experiment.completed_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save experiment in DB: %s", err)
        return experiment

    async def list_experiments(self, category: str | None = None, status: str | None = None, limit: int = 100) -> list[ResearchExperiment]:
        """List experiments."""
        results = list(self._memory_experiments.values())
        if category:
            results = [e for e in results if e.category == category]
        if status:
            results = [e for e in results if str(e.status) == status]
        return sorted(results, key=lambda e: e.created_at, reverse=True)[:limit]
