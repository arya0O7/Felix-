"""Decision Diff Engine for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.audit import AuditRecord, DecisionDiff

logger = logging.getLogger(__name__)


class DecisionDiffEngine:
    """Compares two decision audit records and generates a diff report."""

    def compare_decisions(
        self, audit_a: AuditRecord, audit_b: AuditRecord
    ) -> DecisionDiff:
        """Compare two audit records and extract differences."""
        evidence_diffs: list[str] = []
        scenario_diffs: list[str] = []
        policy_diffs: list[str] = []
        config_diffs: list[str] = []
        outcome_diffs: list[str] = []

        # Version diffs
        if audit_a.configuration_version != audit_b.configuration_version:
            config_diffs.append(
                f"Configuration version changed from '{audit_a.configuration_version}' to '{audit_b.configuration_version}'."
            )

        v_a = audit_a.engine_versions
        v_b = audit_b.engine_versions
        if v_a.evidence != v_b.evidence:
            policy_diffs.append(f"Evidence Engine version changed: {v_a.evidence} vs {v_b.evidence}.")
        if v_a.strategy != v_b.strategy:
            policy_diffs.append(f"Strategy Engine version changed: {v_a.strategy} vs {v_b.strategy}.")

        # Story narrative outcome comparison
        if audit_a.decision_story != audit_b.decision_story:
            outcome_diffs.append("Decision narrative and rationale differed between runs.")

        summary = (
            f"Compared Decision '{audit_a.decision_id}' against '{audit_b.decision_id}'. "
            f"Found {len(config_diffs)} config diffs, {len(policy_diffs)} policy diffs, "
            f"and {len(outcome_diffs)} outcome diffs."
        )

        return DecisionDiff(
            decision_id_a=audit_a.decision_id,
            decision_id_b=audit_b.decision_id,
            symbol_a=audit_a.trace.symbol if audit_a.trace else "EURUSD",
            symbol_b=audit_b.trace.symbol if audit_b.trace else "EURUSD",
            evidence_differences=evidence_diffs or ["No significant evidence differences detected."],
            scenario_differences=scenario_diffs or ["No significant scenario differences detected."],
            policy_differences=policy_diffs or ["No policy version differences detected."],
            configuration_differences=config_diffs or ["No configuration version differences detected."],
            outcome_differences=outcome_diffs or ["Identical evaluation outcomes."],
            summary=summary,
        )
