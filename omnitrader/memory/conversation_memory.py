"""
Conversation Memory — per-user session history.

Tracks user preferences, custom instructions, and conversation
context across sessions. JSON-backed, in-memory.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="conversation_memory")


class ConversationMemory:
    """Per-user conversation history and learned preferences."""

    def __init__(self, user_id: str = "default"):
        self._user_id = user_id
        self._path = config.memory_dir / f"conversation_{user_id}.json"
        self._sessions: List[Dict[str, Any]] = []
        self._preferences: Dict[str, Any] = {}
        self._load()

    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None) -> None:
        self._sessions.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
        })
        self._save()

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self._sessions[-limit:]

    def set_preference(self, key: str, value: Any) -> None:
        self._preferences[key] = value
        self._save()

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self._preferences.get(key, default)

    def get_preferences(self) -> Dict[str, Any]:
        return dict(self._preferences)

    def clear_history(self) -> None:
        self._sessions.clear()
        self._save()

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "w") as f:
                json.dump({"sessions": self._sessions[-200:], "preferences": self._preferences}, f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save conversation memory: {e}")

    def _load(self) -> None:
        try:
            if self._path.exists():
                with open(self._path) as f:
                    data = json.load(f)
                self._sessions = data.get("sessions", [])
                self._preferences = data.get("preferences", {})
        except Exception:
            pass
