"""Tests for Workflow Engine — conditions, actions, triggers, execution."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.workflows.engine import WorkflowEngine


@pytest.fixture
def engine():
    mock_sf = MagicMock()
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.close = AsyncMock()
    mock_sf.return_value = mock_session
    return WorkflowEngine(mock_sf)


class TestConditionEvaluation:
    def test_eq_condition(self, engine):
        result = engine._compare(5, "eq", 5)
        assert result is True

    def test_eq_false(self, engine):
        assert engine._compare(5, "eq", 6) is False

    def test_gt_condition(self, engine):
        assert engine._compare(10, "gt", 5) is True

    def test_lt_condition(self, engine):
        assert engine._compare(3, "lt", 5) is True

    def test_gte_condition(self, engine):
        assert engine._compare(5, "gte", 5) is True
        assert engine._compare(6, "gte", 5) is True
        assert engine._compare(4, "gte", 5) is False

    def test_contains_condition(self, engine):
        assert engine._compare("hello world", "contains", "world") is True

    def test_in_condition(self, engine):
        assert engine._compare("EURUSD", "in", ["EURUSD", "GBPUSD"]) is True

    def test_neq_condition(self, engine):
        assert engine._compare(5, "neq", 6) is True

    def test_none_actual_on_compare(self, engine):
        assert engine._compare(None, "eq", 5) is False

    def test_type_error_on_compare(self, engine):
        assert engine._compare("abc", "gt", 5) is False


class TestNestedValue:
    def test_simple_path(self, engine):
        assert engine._get_nested_value({"a": 1}, "a") == 1

    def test_nested_path(self, engine):
        obj = {"a": {"b": {"c": 42}}}
        assert engine._get_nested_value(obj, "a.b.c") == 42

    def test_missing_path(self, engine):
        assert engine._get_nested_value({"a": 1}, "x.y") is None


class TestActionExecution:
    async def test_notify_action(self, engine):
        result = await engine._execute_single_action(
            {"type": "notify", "payload": {"channel": "email"}}, {}
        )
        assert result["status"] == "queued"

    async def test_create_task_action(self, engine):
        result = await engine._execute_single_action(
            {"type": "create_task", "payload": {"description": "Review"}}, {}
        )
        assert result["status"] == "created"

    async def test_unknown_action(self, engine):
        result = await engine._execute_single_action({"type": "unknown"}, {})
        assert result["status"] == "unknown"

    async def test_report_action(self, engine):
        result = await engine._execute_single_action(
            {"type": "report", "payload": {"type": "trading_summary"}}, {}
        )
        assert result["status"] == "generated"

    async def test_ai_action(self, engine):
        from app.ai.platform import get_ai_platform
        result = await engine._execute_ai_action({"prompt": "test", "workflow": "copilot"})
        assert result["status"] == "completed"


class TestWorkflowRun:
    async def test_workflow_not_found(self, engine):
        engine._sf().execute.return_value = MagicMock(scalar_one_or_none=lambda: None)
        with pytest.raises(ValueError, match="not found"):
            await engine.run_workflow("nonexistent")

    async def test_conditions_all_pass(self, engine):
        wf = MagicMock()
        wf.id = "wf1"
        wf.name = "Test Workflow"
        wf.conditions = [{"field": "balance", "operator": "gt", "value": 1000}]
        wf.actions = [{"type": "notify", "payload": {"channel": "mission_control"}}]
        wf.requires_approval = False
        engine._sf().execute.return_value = MagicMock(scalar_one_or_none=lambda: wf)

        run = await engine.run_workflow("wf1", context={"balance": 5000})
        assert run.status == "completed"

    async def test_conditions_skip_on_fail(self, engine):
        wf = MagicMock()
        wf.id = "wf2"
        wf.name = "Skip Workflow"
        wf.conditions = [{"field": "balance", "operator": "gt", "value": 10000}]
        wf.actions = []
        wf.requires_approval = False
        engine._sf().execute.return_value = MagicMock(scalar_one_or_none=lambda: wf)

        run = await engine.run_workflow("wf2", context={"balance": 100})
        assert run.status == "skipped"


class TestTemplates:
    def test_get_templates(self, engine):
        templates = engine.get_templates()
        assert len(templates) == 5
        names = [t["name"] for t in templates]
        assert "Morning Market Brief" in names
        assert "Daily Trading Summary" in names
        assert "Weekly Portfolio Review" in names
        assert "Loss Trade Analysis" in names
        assert "Broker Health Check" in names
