"""Prompt Registry — versioned, testable prompts stored outside code."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent / "templates"


class PromptRegistry:
    """Manages versioned prompts. Each prompt is a markdown file
    that can be versioned, A/B tested, and updated without code changes.

    Usage:
        registry = PromptRegistry()
        system = registry.get("trade_explainer", version="latest")
        system = registry.get("risk_summary", version="v2")
    """

    def __init__(self) -> None:
        self._cache: dict[str, dict[str, str]] = {}  # name → {version: content}

    def get(self, name: str, version: str = "latest",
            variables: dict[str, str] | None = None) -> str:
        """Get a prompt by name and version. Variables are interpolated."""
        if name not in self._cache:
            self._load_prompt(name)

        versions = self._cache.get(name, {})
        if not versions:
            return f"[Prompt not found: {name}]"

        if version == "latest":
            content = list(versions.values())[-1]
        else:
            content = versions.get(version, versions.get("latest", ""))
            if not content:
                return f"[Version {version} not found for {name}]"

        if variables:
            for key, value in variables.items():
                content = content.replace(f"{{{{{key}}}}}", str(value))

        return content

    def register(self, name: str, version: str, content: str) -> None:
        """Register a prompt in memory."""
        self._cache.setdefault(name, {})[version] = content

    def list_prompts(self) -> list[dict[str, Any]]:
        """List all registered prompts with their versions."""
        result = []
        for name, versions in self._cache.items():
            result.append({
                "name": name,
                "versions": list(versions.keys()),
                "latest": list(versions.keys())[-1] if versions else None,
            })
        return result

    def _load_prompt(self, name: str) -> None:
        """Load prompt from disk or cache."""
        prompt_file = PROMPTS_DIR / f"{name}.md"
        if prompt_file.exists():
            content = prompt_file.read_text()
            self._cache[name] = {"latest": content}
        else:
            self._cache[name] = {}


_registry: PromptRegistry | None = None


def get_prompt_registry() -> PromptRegistry:
    global _registry
    if _registry is None:
        _registry = PromptRegistry()
        # Auto-register built-in prompts
        for f in PROMPTS_DIR.glob("*.md"):
            content = f.read_text()
            _registry.register(f.stem, "latest", content)
    return _registry
