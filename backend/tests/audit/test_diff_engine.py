"""Tests for DecisionDiffEngine."""

import pytest

from app.audit.diff_engine import DecisionDiffEngine
from app.audit.engine import AuditEngine


def test_decision_diff_engine():
    audit_engine = AuditEngine()
    rec_a = audit_engine.create_audit_record(decision_id="dec-a", symbol="EURUSD")
    rec_b = audit_engine.create_audit_record(decision_id="dec-b", symbol="GBPUSD")

    diff_engine = DecisionDiffEngine()
    diff = diff_engine.compare_decisions(audit_a=rec_a, audit_b=rec_b)

    assert diff is not None
    assert diff.decision_id_a == "dec-a"
    assert diff.decision_id_b == "dec-b"
    assert diff.summary is not None
