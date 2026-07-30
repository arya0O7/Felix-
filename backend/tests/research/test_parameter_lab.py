"""Unit tests for ParameterLaboratory."""

import pytest

from app.research.parameter_lab import ParameterLaboratory


def test_parameter_laboratory_optimization():
    lab = ParameterLaboratory()

    res = lab.optimize_evidence_weights({"structure_weight": 0.35, "smart_money_weight": 0.40})
    assert "parameters" in res
    assert res["parameters"]["structure_weight"] > 0.35
    assert res["estimated_metrics"].sharpe_ratio > 2.0
