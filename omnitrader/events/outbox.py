"""
Transactional outbox pattern — reliable event emission.

Ensures events are persisted before being published to the bus.
Follows the architecture contract:
  "The transactional outbox publishes database changes after commit;
   no critical order or fill event is emitted only from memory."

Uses SQLite for local dev. Production would use PostgreSQL.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from omnitrader.core.config import config
from omnitrader.core.types import EventType
from omnitrader.events.schemas import EventEnvelope

log = logging.getLogger(__name__)


class OutboxStore:
    """
    SQLite-backed transactional outbox for durable event storage.

    Events are written to the outbox table atomically with the business
    transaction, then published to the bus by a background drainer.

    Usage:
        outbox = OutboxStore()
        outbox.enqueue(event)
        outbox.drain(publish_fn)  # calls publish_fn for each pending event
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        if db_path is None:
            db_path = str(config.storage_dir / "outbox.db")
        self._db_path = db_path
        self._local = threading.local()
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """Get a thread-local connection."""
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self._db_path)
            self._local.conn.row_factory = sqlite3.Row
        return self._local.conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS outbox (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                correlation_id TEXT DEFAULT '',
                aggregate_id TEXT DEFAULT '',
                producer TEXT DEFAULT '',
                occurred_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                published INTEGER DEFAULT 0,
                attempts INTEGER DEFAULT 0,
                last_error TEXT DEFAULT ''
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_outbox_unpublished "
            "ON outbox(published, created_at) WHERE published = 0"
        )
        conn.commit()

    def enqueue(self, event: EventEnvelope) -> None:
        """Write an event to the outbox (within a business transaction)."""
        conn = self._get_conn()
        try:
            conn.execute(
                """
                INSERT OR IGNORE INTO outbox
                    (event_id, event_type, payload, correlation_id,
                     aggregate_id, producer, occurred_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.event_type.value,
                    json.dumps(event.payload, default=str),
                    event.correlation_id,
                    event.aggregate_id,
                    event.producer,
                    event.occurred_at.isoformat(),
                ),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            log.debug(f"Event {event.event_id} already in outbox (idempotent)")
        except Exception as exc:
            log.error(f"Failed to enqueue event {event.event_id}: {exc}")
            conn.rollback()
            raise

    def drain(self, publish_fn, batch_size: int = 50) -> int:
        """
        Pull unpublished events and publish them via publish_fn.

        Args:
            publish_fn: Callable that accepts an EventEnvelope and publishes it.
            batch_size: Max events to drain per call.

        Returns:
            Number of events successfully published.
        """
        conn = self._get_conn()
        cursor = conn.execute(
            """
            SELECT id, event_id, event_type, payload, correlation_id,
                   aggregate_id, producer, occurred_at, attempts
            FROM outbox
            WHERE published = 0 AND attempts < 5
            ORDER BY created_at ASC
            LIMIT ?
            """,
            (batch_size,),
        )
        rows = cursor.fetchall()

        published = 0
        for row in rows:
            event = EventEnvelope(
                event_id=row["event_id"],
                event_type=EventType(row["event_type"]),
                payload=json.loads(row["payload"]),
                correlation_id=row["correlation_id"] or "",
                aggregate_id=row["aggregate_id"] or "",
                producer=row["producer"] or "",
                occurred_at=datetime.fromisoformat(row["occurred_at"]),
            )

            try:
                publish_fn(event)
                conn.execute(
                    "UPDATE outbox SET published = 1 WHERE id = ?", (row["id"],)
                )
                published += 1
            except Exception as exc:
                conn.execute(
                    "UPDATE outbox SET attempts = attempts + 1, last_error = ? WHERE id = ?",
                    (str(exc)[:500], row["id"]),
                )
                log.warning(f"Failed to publish event {event.event_id}: {exc}")

        conn.commit()
        return published

    def pending_count(self) -> int:
        conn = self._get_conn()
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM outbox WHERE published = 0 AND attempts < 5"
        ).fetchone()
        return row["cnt"] if row else 0

    def dead_letter_count(self) -> int:
        conn = self._get_conn()
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM outbox WHERE attempts >= 5 AND published = 0"
        ).fetchone()
        return row["cnt"] if row else 0

    def stats(self) -> dict:
        conn = self._get_conn()
        total = conn.execute("SELECT COUNT(*) as cnt FROM outbox").fetchone()["cnt"]
        published = conn.execute(
            "SELECT COUNT(*) as cnt FROM outbox WHERE published = 1"
        ).fetchone()["cnt"]
        return {
            "total": total,
            "published": published,
            "pending": self.pending_count(),
            "dead_letter": self.dead_letter_count(),
        }
