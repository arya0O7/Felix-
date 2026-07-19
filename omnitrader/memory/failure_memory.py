"""
Failure Memory — tracks failed API calls, prediction errors, and strategy failures.

Helps the system avoid repeating known failures. Pattern from Hermes Agent.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="failure_memory")


class FailureMemory:
    """Records system failures for avoidance patterns."""

    def __init__(self):
        self._path = config.memory_dir / "failure_memory.json"
        self._records: List[Dict[str, Any]] = []
        self._load()

    def record_failure(
        self,
        failure_type: str,
        component: str,
        error: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._records.append({
            "type": failure_type,
            "component": component,
            "error": error,
            "context": context or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save()

    def get_failures(
        self,
        failure_type: Optional[str] = None,
        component: Optional[str] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        records = self._records
        if failure_type:
            records = [r for r in records if r["type"] == failure_type]
        if component:
            records = [r for r in records if r["component"] == component]
        return records[-limit:]

    def get_failure_summary(self) -> Dict[str, Any]:
        from collections import Counter
        type_counts = Counter(r["type"] for r in self._records[-100:])
        component_counts = Counter(r["component"] for r in self._records[-100:])
        return {
            "total": len(self._records),
            "by_type": dict(type_counts.most_common(10)),
            "by_component": dict(component_counts.most_common(10)),
        }

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "w") as f:
                json.dump(self._records[-200:], f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save failure memory: {e}")

    def _load(self) -> None:
        try:
            if self._path.exists():
                with open(self._path) as f:
                    self._records = json.load(f)
        except Exception:
            pass
