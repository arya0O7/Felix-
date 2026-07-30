"""Unit tests for AIResearchAssistant."""

import pytest

from app.shared.contracts.research import ResearchExperiment
from app.research.ai_assistant import AIResearchAssistant


def test_ai_research_assistant_observation():
    assistant = AIResearchAssistant()
    exp = ResearchExperiment(title="Test Exp", hypothesis="H1", category="Strategy")

    obs = assistant.generate_observation(exp)
    assert obs.experiment_id == exp.experiment_id
    assert obs.category == "RegimeSuitability"
    assert obs.confidence_score >= 0.90
    assert "recommendation" in obs.model_dump()
