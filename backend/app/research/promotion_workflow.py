"""Promotion Workflow Manager for Phase 17 AI Research Platform."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.research import PromotionRecord, PromotionStage

logger = logging.getLogger(__name__)


class PromotionWorkflowManager:
    """Manages multi-stage human approval workflow for promoting research to production."""

    def __init__(self) -> None:
        self._history: list[PromotionRecord] = []

    def promote_experiment(
        self, experiment_id: str, current_stage: PromotionStage | str, next_stage: PromotionStage | str, approved_by: str, comments: str
    ) -> PromotionRecord:
        """Record human-in-the-loop promotion approval."""
        cur_str = current_stage.value if hasattr(current_stage, "value") else str(current_stage)
        nxt_str = next_stage.value if hasattr(next_stage, "value") else str(next_stage)

        record = PromotionRecord(
            experiment_id=experiment_id,
            current_stage=cur_str,
            next_stage=nxt_str,
            approved_by=approved_by,
            comments=comments,
            promoted_at=clock.now(),
        )
        self._history.append(record)
        logger.info("Human Approval: Promoted experiment %s from %s to %s by %s", experiment_id, cur_str, nxt_str, approved_by)
        return record

    def list_promotions(self, experiment_id: str | None = None) -> list[PromotionRecord]:
        """List promotion approval audit trail."""
        results = list(self._history)
        if experiment_id:
            results = [p for p in results if p.experiment_id == experiment_id]
        return sorted(results, key=lambda p: p.promoted_at, reverse=True)
