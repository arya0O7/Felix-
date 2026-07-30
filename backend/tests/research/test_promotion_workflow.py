"""Unit tests for PromotionWorkflowManager."""

import pytest

from app.shared.contracts.research import PromotionStage
from app.research.promotion_workflow import PromotionWorkflowManager


def test_promotion_workflow():
    pwm = PromotionWorkflowManager()

    rec = pwm.promote_experiment(
        experiment_id="exp-prom-1",
        current_stage=PromotionStage.RESEARCH,
        next_stage=PromotionStage.REPLAY_VALIDATION,
        approved_by="chief_risk_officer",
        comments="Approved for replay validation after passing Sharpe > 2.0 gate",
    )

    assert rec.experiment_id == "exp-prom-1"
    assert rec.next_stage == PromotionStage.REPLAY_VALIDATION
    assert rec.approved_by == "chief_risk_officer"

    history = pwm.list_promotions("exp-prom-1")
    assert len(history) == 1
