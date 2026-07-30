"""
Model Router — cost-aware LLM task dispatch.

Classifies incoming tasks by complexity and routes to the cheapest
model that can handle the job. Tracks per-request and daily token costs.

Architecture section 11:
  Task Classifier → Model Assignment → Budget Check
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="model_router")


# ---------------------------------------------------------------------------
# Task complexity classifier
# ---------------------------------------------------------------------------

class TaskComplexity:
    SIMPLE = "simple"           # Lookup, cached data, formatting
    STRUCTURED = "structured"   # Parse financial numbers, extract fields
    COMPLEX = "complex"         # Bull/bear debate, multi-factor analysis
    DEEP_REASONING = "deep"     # Macro analysis, strategic planning

# Keywords that hint at higher complexity
_DEEP_KEYWORDS = {"macro", "geopolitical", "long-term", "strategic", "regime", "forecast", "scenario"}
_COMPLEX_KEYWORDS = {"debate", "bull", "bear", "risk", "portfolio", "optimize", "correlat"}
_STRUCTURED_KEYWORDS = {"extract", "parse", "format", "summarize", "list", "compare"}


def classify_task(prompt: str, **kwargs) -> str:
    """Classify a prompt's complexity level."""
    text = prompt.lower()
    prompt_len = len(text)

    # Short, simple prompts → simple
    if prompt_len < 100 and not any(kw in text for kw in _COMPLEX_KEYWORDS + _DEEP_KEYWORDS):
        return TaskComplexity.SIMPLE

    # Check for deep reasoning keywords
    if any(kw in text for kw in _DEEP_KEYWORDS):
        return TaskComplexity.DEEP_REASONING

    # Check for complex keywords
    if any(kw in text for kw in _COMPLEX_KEYWORDS) or prompt_len > 1000:
        return TaskComplexity.COMPLEX

    # Check for structured extraction
    if any(kw in text for kw in _STRUCTURED_KEYWORDS):
        return TaskComplexity.STRUCTURED

    # Default by length
    if prompt_len > 500:
        return TaskComplexity.COMPLEX
    elif prompt_len > 200:
        return TaskComplexity.STRUCTURED

    return TaskComplexity.SIMPLE


# ---------------------------------------------------------------------------
# Model Router
# ---------------------------------------------------------------------------

class ModelRouter:
    """
    Routes LLM tasks to the cheapest sufficient model.

    Model assignments are configurable. Budget tracking is per-day
    with an optional per-request cap.
    """

    def __init__(self):
        self._model_map = {
            TaskComplexity.SIMPLE: config.llm_fast_model,
            TaskComplexity.STRUCTURED: config.llm_fast_model,
            TaskComplexity.COMPLEX: config.llm_model,
            TaskComplexity.DEEP_REASONING: config.llm_model,
        }
        self._daily_cost: float = 0.0
        self._daily_date: str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._request_count: int = 0

    def route(
        self,
        prompt: str,
        force_model: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Classify the task and select a model.

        Returns dict with:
          - model: selected model ID
          - complexity: task complexity level
          - estimated_cost: rough estimate (tokens × rate)
          - budget_remaining: daily budget left
        """
        if force_model:
            return {
                "model": force_model,
                "complexity": "forced",
                "estimated_cost": 0,
                "budget_remaining": config.daily_budget_usd - self._daily_cost,
            }

        # Reset daily counter if new day
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if today != self._daily_date:
            self._daily_cost = 0.0
            self._daily_date = today

        complexity = classify_task(prompt, **kwargs)
        model = self._model_map.get(complexity, config.llm_model)

        # Rough cost estimate (tokens → dollars)
        estimated_tokens = len(prompt.split()) * 1.3  # ~1.3 tokens per word
        estimated_cost = estimated_tokens * 0.00001  # Rough: $0.01 per 1K tokens

        budget_remaining = config.daily_budget_usd - self._daily_cost

        log.debug(
            f"Routed task: complexity={complexity}, model={model}, "
            f"est_cost=${estimated_cost:.4f}, budget_left=${budget_remaining:.2f}"
        )

        return {
            "model": model,
            "complexity": complexity,
            "estimated_cost": round(estimated_cost, 6),
            "budget_remaining": round(budget_remaining, 2),
        }

    def record_usage(self, tokens_used: int, cost: float = 0.0) -> None:
        """Record token usage after an LLM call completes."""
        self._request_count += 1
        self._daily_cost += cost

    def set_model_map(self, complexity: str, model: str) -> None:
        """Override the model for a given complexity level."""
        self._model_map[complexity] = model

    @property
    def daily_cost(self) -> float:
        return self._daily_cost

    @property
    def budget_remaining(self) -> float:
        return max(0, config.daily_budget_usd - self._daily_cost)

    @property
    def budget_exceeded(self) -> bool:
        return self._daily_cost >= config.daily_budget_usd

    def stats(self) -> Dict[str, Any]:
        return {
            "daily_cost": round(self._daily_cost, 4),
            "daily_budget": config.daily_budget_usd,
            "budget_remaining": round(self.budget_remaining, 2),
            "request_count": self._request_count,
            "model_map": dict(self._model_map),
            "budget_exceeded": self.budget_exceeded,
        }


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_default_router: Optional[ModelRouter] = None


def get_model_router() -> ModelRouter:
    global _default_router
    if _default_router is None:
        _default_router = ModelRouter()
    return _default_router
