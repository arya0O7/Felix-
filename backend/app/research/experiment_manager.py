"""Experiment Manager for Phase 17 AI Research Platform."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.research import (
    ExperimentStatus,
    ResearchExperiment,
    ResearchPerformanceMetrics,
)

logger = logging.getLogger(__name__)


class ExperimentManager:
    """Manages research experiment lifecycle and isolated parameter runs."""

    def __init__(self) -> None:
        self._experiments: dict[str, ResearchExperiment] = {}

    def create_experiment(
        self, title: str, hypothesis: str, category: str = "ParameterOptimization", parameters: dict[str, Any] | None = None, author: str = "quant_researcher_1"
    ) -> ResearchExperiment:
        """Create a new isolated experiment."""
        exp = ResearchExperiment(
            title=title,
            hypothesis=hypothesis,
            category=category,
            status=ExperimentStatus.PROPOSED,
            parameters=parameters or {},
            author=author,
            created_at=clock.now(),
        )
        self._experiments[exp.experiment_id] = exp
        logger.info("Created ResearchExperiment %s: '%s'", exp.experiment_id, title)
        return exp

    def update_experiment_status(
        self, experiment_id: str, status: ExperimentStatus | str, results: ResearchPerformanceMetrics | None = None
    ) -> ResearchExperiment | None:
        """Update experiment status lifecycle and attach results."""
        exp = self._experiments.get(experiment_id)
        if not exp:
            return None

        status_str = status.value if hasattr(status, "value") else str(status)
        data = exp.model_dump()
        data["status"] = status_str

        if results:
            data["results"] = results
        if status_str == ExperimentStatus.COMPLETED.value:
            data["completed_at"] = clock.now()

        updated = ResearchExperiment(**data)
        self._experiments[experiment_id] = updated
        logger.info("Updated ResearchExperiment %s status to %s", experiment_id, status_str)
        return updated

    def list_experiments(
        self, category: str | None = None, status: str | None = None, limit: int = 100
    ) -> list[ResearchExperiment]:
        """List experiments."""
        results = list(self._experiments.values())
        if category:
            results = [e for e in results if e.category == category]
        if status:
            results = [e for e in results if str(e.status) == status]
        return sorted(results, key=lambda e: e.created_at, reverse=True)[:limit]
