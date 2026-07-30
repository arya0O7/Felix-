"""
OmniTrader Trade Memory — Hermes-style persistent learning journal.

Every decision is journaled. The agent periodically reviews past trades
to extract lessons and improve future analysis.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction, MarketRegime
from omnitrader.schemas.models import JournalEntry, TradeDecision

log = get_logger(__name__, component="memory")


class TradeMemory:
    """
    Persistent trade journal — Hermes-style learning loop.

    Stores every decision with its reasoning, and later resolves
    outcomes (WIN/LOSS/PENDING) for the self-improvement cycle.
    """

    def __init__(self):
        self._journal_path = config.memory_dir / "trade_journal.json"
        self._entries: List[JournalEntry] = []
        self._load()

    def record(
        self,
        decision: TradeDecision,
        agent_outputs: Optional[Dict[str, Any]] = None,
    ) -> JournalEntry:
        """Record a new trade decision in the journal."""
        entry = JournalEntry(
            ticker=decision.ticker,
            direction=decision.direction,
            confidence=decision.confidence,
            reasoning=decision.reasoning,
            agent_outputs=agent_outputs or {},
            market_regime=decision.regime,
        )
        self._entries.append(entry)
        self._save()

        log.info(
            f"Journaled: {decision.direction.value} {decision.ticker} "
            f"@ {decision.confidence:.2f}",
            extra={"ticker": decision.ticker},
        )
        return entry

    def resolve(
        self,
        entry_id: str,
        outcome: str,
        pnl: float,
        lessons: Optional[str] = None,
    ) -> None:
        """
        Resolve a pending journal entry with actual outcome.

        Args:
            entry_id: The journal entry ID
            outcome: "WIN", "LOSS", or "BREAKEVEN"
            pnl: Realized profit/loss
            lessons: Optional lessons learned
        """
        for entry in self._entries:
            if entry.id == entry_id:
                entry.outcome = outcome
                entry.pnl = pnl
                entry.lessons_learned = lessons
                entry.resolved_at = datetime.utcnow()
                self._save()
                log.info(
                    f"Resolved {entry.ticker}: {outcome} (${pnl:+,.2f})",
                    extra={"ticker": entry.ticker},
                )
                return
        log.warning(f"Journal entry {entry_id} not found")

    def get_history(
        self,
        ticker: Optional[str] = None,
        limit: int = 50,
    ) -> List[JournalEntry]:
        """Retrieve journal entries, optionally filtered by ticker."""
        entries = self._entries
        if ticker:
            entries = [e for e in entries if e.ticker == ticker]
        return entries[-limit:]

    def get_lessons(self, limit: int = 20) -> str:
        """
        Extract lessons from resolved entries — this context is fed
        back into agents as learning data (Hermes pattern).
        """
        resolved = [e for e in self._entries if e.outcome is not None]
        if not resolved:
            return "No resolved trades yet — still learning."

        recent = resolved[-limit:]
        wins = [e for e in recent if e.outcome == "WIN"]
        losses = [e for e in recent if e.outcome == "LOSS"]

        lines = [
            f"## Trading Journal Summary ({len(recent)} recent trades)",
            f"- Win Rate: {len(wins)}/{len(recent)} ({len(wins)/len(recent)*100:.0f}%)",
            f"- Total P&L: ${sum(e.pnl or 0 for e in recent):+,.2f}",
            "",
            "### Recent Lessons:",
        ]

        for entry in recent[-10:]:
            if entry.lessons_learned:
                emoji = "✅" if entry.outcome == "WIN" else "❌"
                lines.append(
                    f"- {emoji} {entry.ticker} ({entry.direction.value}): "
                    f"{entry.lessons_learned}"
                )

        return "\n".join(lines)

    def get_stats(self) -> Dict[str, Any]:
        """Get aggregate journal statistics."""
        resolved = [e for e in self._entries if e.outcome is not None]
        wins = [e for e in resolved if e.outcome == "WIN"]
        losses = [e for e in resolved if e.outcome == "LOSS"]

        return {
            "total_entries": len(self._entries),
            "resolved": len(resolved),
            "pending": len(self._entries) - len(resolved),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": len(wins) / len(resolved) if resolved else 0,
            "total_pnl": sum(e.pnl or 0 for e in resolved),
            "avg_pnl": sum(e.pnl or 0 for e in resolved) / len(resolved) if resolved else 0,
        }

    def _save(self) -> None:
        """Persist journal to JSON."""
        try:
            self._journal_path.parent.mkdir(parents=True, exist_ok=True)
            data = [e.model_dump(mode="json") for e in self._entries[-500:]]
            with open(self._journal_path, "w") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save journal: {e}")

    def _load(self) -> None:
        """Load persisted journal entries."""
        try:
            if self._journal_path.exists():
                with open(self._journal_path) as f:
                    data = json.load(f)
                self._entries = [JournalEntry(**item) for item in data]
                log.info(f"Loaded {len(self._entries)} journal entries")
        except Exception as e:
            log.warning(f"Could not load journal: {e}")
