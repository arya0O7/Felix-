"""Integration tests for ResearchEngine."""

import pytest

from app.events.bus import EventBus
from app.shared.contracts.research import ExperimentStatus, PromotionStage
from app.research.engine import ResearchEngine


def test_research_engine_flow():
    bus = EventBus()
    engine = ResearchEngine(event_bus=bus)

    # 1. Create experiment
    exp = engine.create_experiment(title="Test Strategy v2", hypothesis="Higher Sharpe")
    assert exp.status == ExperimentStatus.PROPOSED

    # 2. Complete experiment
    completed = engine.complete_experiment(exp.experiment_id)
    assert completed.status == ExperimentStatus.COMPLETED

    # 3. Generate AI observation
    obs = engine.generate_ai_observation(exp.experiment_id)
    assert obs.confidence_score > 0.90

    # 4. Promote experiment via human approval
    prom = engine.promote_experiment(
        experiment_id=exp.experiment_id,
        current_stage=PromotionStage.RESEARCH,
        next_stage=PromotionStage.REPLAY_VALIDATION,
        approved_by="human_lead",
        comments="Approved for replay",
    )
    assert prom.next_stage == PromotionStage.REPLAY_VALIDATION
