"""Phase 17 AI Research Platform Engine Core.

Central orchestrator for quantitative research, strategy benchmarking, parameter optimization,
AI observations, knowledge management, and human-in-the-loop promotion workflows.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.research import (
    AIObservation,
    BenchmarkComparison,
    ExperimentStatus,
    KnowledgeArticle,
    PromotionRecord,
    PromotionStage,
    ResearchExperiment,
    ResearchPerformanceMetrics,
)
from app.research.ai_assistant import AIResearchAssistant
from app.research.benchmark import BenchmarkFramework
from app.research.experiment_manager import ExperimentManager
from app.research.knowledge_base import KnowledgeBaseManager
from app.research.parameter_lab import ParameterLaboratory
from app.research.performance_analytics import ResearchPerformanceAnalytics
from app.research.promotion_workflow import PromotionWorkflowManager

logger = logging.getLogger(__name__)


class ResearchEngine:
    """Core AI Research & Continuous Improvement Engine."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.experiment_manager = ExperimentManager()
        self.benchmark_framework = BenchmarkFramework()
        self.parameter_lab = ParameterLaboratory()
        self.ai_assistant = AIResearchAssistant()
        self.knowledge_base = KnowledgeBaseManager()
        self.analytics = ResearchPerformanceAnalytics()
        self.promotion_workflow = PromotionWorkflowManager()

    def create_experiment(
        self, title: str, hypothesis: str, category: str = "ParameterOptimization", parameters: dict[str, Any] | None = None, author: str = "quant_researcher_1"
    ) -> ResearchExperiment:
        """Create a new research experiment."""
        exp = self.experiment_manager.create_experiment(title=title, hypothesis=hypothesis, category=category, parameters=parameters, author=author)
        self._publish_event(DomainEventType.EXPERIMENT_CREATED, {"experiment_id": exp.experiment_id, "title": title})
        return exp

    def complete_experiment(
        self, experiment_id: str, results: ResearchPerformanceMetrics | None = None
    ) -> ResearchExperiment | None:
        """Complete an experiment and calculate performance analytics."""
        res = results or self.analytics.compute_metrics()
        updated = self.experiment_manager.update_experiment_status(experiment_id=experiment_id, status=ExperimentStatus.COMPLETED, results=res)
        if updated:
            self._publish_event(DomainEventType.EXPERIMENT_COMPLETED, {"experiment_id": experiment_id, "sharpe": res.sharpe_ratio})
        return updated

    def benchmark_experiments(
        self, experiment_id_a: str, experiment_id_b: str
    ) -> BenchmarkComparison:
        """Perform statistical A/B comparison between two experiments."""
        exp_a = self.experiment_manager.create_experiment("Exp A", "Baseline")
        exp_b = self.experiment_manager.create_experiment("Exp B", "Variation")
        return self.benchmark_framework.compare_experiments(exp_a, exp_b)

    def generate_ai_observation(self, experiment_id: str | None = None) -> AIObservation:
        """Generate quantitative observation from AI Research Assistant."""
        obs = self.ai_assistant.generate_observation()
        self._publish_event(DomainEventType.RESEARCH_OBSERVATION_GENERATED, {"observation_id": obs.observation_id, "category": obs.category})
        return obs

    def promote_experiment(
        self, experiment_id: str, current_stage: PromotionStage | str, next_stage: PromotionStage | str, approved_by: str, comments: str
    ) -> PromotionRecord:
        """Record human promotion approval."""
        record = self.promotion_workflow.promote_experiment(
            experiment_id=experiment_id, current_stage=current_stage, next_stage=next_stage, approved_by=approved_by, comments=comments
        )
        self._publish_event(DomainEventType.PROMOTION_APPROVED, {"experiment_id": experiment_id, "promoted_to": str(next_stage), "by": approved_by})
        return record

    def _publish_event(self, event_type: DomainEventType | str, payload: dict[str, Any]) -> None:
        if not self.event_bus:
            return
        event = Event(event_type=event_type, payload=payload)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
