"""Tests for ResearchRepository."""

import pytest

from app.research.repository import ResearchRepository
from app.shared.contracts.research import ResearchExperiment


@pytest.mark.asyncio
async def test_research_repository_memory_fallback():
    repo = ResearchRepository(session=None)

    exp = ResearchExperiment(title="Repo Test Exp", hypothesis="Testing repo", category="Strategy")
    await repo.save_experiment(exp)

    exps = await repo.list_experiments()
    assert len(exps) == 1
    assert exps[0].title == "Repo Test Exp"
