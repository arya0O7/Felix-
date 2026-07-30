"""Tests for DigitalTwinRepository."""

import pytest

from app.shared.contracts.digital_twin import DigitalTwinApproval, TwinReport
from app.digital_twin.repository import DigitalTwinRepository


@pytest.mark.asyncio
async def test_digital_twin_repository_memory_fallback():
    repo = DigitalTwinRepository(session=None)

    report = TwinReport(
        report_id="rep-101",
        strategy_id="strat-repo-1",
        simulations=100,
        expected_return=2.1,
        expected_drawdown=0.8,
        worst_drawdown=1.4,
        expected_win_rate=74.0,
        profit_factor=2.3,
        robustness=89.0,
        approval_recommendation=DigitalTwinApproval.PASS,
        warnings=["Test warning notice"],
    )

    await repo.save_report(report)

    fetched = await repo.get_report("rep-101")
    assert fetched is not None
    assert fetched.strategy_id == "strat-repo-1"
    assert fetched.robustness == 89.0

    latest = await repo.get_latest_report(strategy_id="strat-repo-1")
    assert latest is not None
    assert latest.report_id == "rep-101"

    listed = await repo.list_reports(strategy_id="strat-repo-1")
    assert len(listed) == 1
