"""Tests for AI Planner."""

import pytest

from app.ai.planner import AIPlanner, ExecutionPlan, PlanStep


@pytest.fixture
def planner():
    return AIPlanner()


class TestPlanExecution:
    async def test_execute_plan_empty(self, planner):
        plan = ExecutionPlan()
        results = await planner._execute_plan(plan)
        assert results == {}

    async def test_execute_plan_single_step(self, planner):
        plan = ExecutionPlan(steps=[PlanStep("system_health", {})])
        results = await planner._execute_plan(plan)
        assert "system_health" in results

    async def test_plan_and_execute_health_query(self, planner):
        results = await planner.plan_and_execute("check system health")
        assert len(results) > 0


class TestPlanBuilder:
    async def test_build_empty_plan(self, planner):
        plan = await planner._build_plan("")
        assert len(plan.steps) > 0  # Should default to system_health

    async def test_build_health_query(self, planner):
        plan = await planner._build_plan("how is system health and uptime")
        assert any(s.tool_name == "system_health" for s in plan.steps)

    async def test_build_portfolio_query(self, planner):
        plan = await planner._build_plan("what is my portfolio exposure")
        assert any(s.tool_name == "portfolio" for s in plan.steps)

    async def test_build_trade_query(self, planner):
        plan = await planner._build_plan("show me recent trades")
        assert any(s.tool_name == "trade_search" for s in plan.steps)

    async def test_build_risk_query(self, planner):
        plan = await planner._build_plan("what is my current risk")
        assert any(s.tool_name == "risk_status" for s in plan.steps)

    async def test_build_market_query(self, planner):
        plan = await planner._build_plan("current market regime and volatility")
        assert any(s.tool_name == "market_context" for s in plan.steps)

    async def test_build_broker_query(self, planner):
        plan = await planner._build_plan("broker connection status")
        assert any(s.tool_name == "broker_status" for s in plan.steps)
