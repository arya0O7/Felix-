"""
Durable job store for APScheduler — SQLite-backed.

Required by the scheduler for reliable job state across restarts.
Production would use PostgreSQL as the job store backend.
"""

from __future__ import annotations

import logging
from typing import Optional

from omnitrader.core.config import config

log = logging.getLogger(__name__)

try:
    from apscheduler.jobstores.sqlite import SQLiteJobStore
    _HAS_APSCHEDULER = True
except ImportError:
    _HAS_APSCHEDULER = False
    SQLiteJobStore = None  # type: ignore[assignment]


def create_job_store(db_path: Optional[str] = None):
    """
    Create a SQLiteJobStore for APScheduler.

    Returns None if APScheduler not installed (graceful fallback).
    """
    if not _HAS_APSCHEDULER:
        log.warning("APScheduler not installed — job store unavailable")
        return None

    if db_path is None:
        db_path = str(config.storage_dir / "scheduler.db")

    log.info(f"Job store: sqlite://{db_path}")
    return SQLiteJobStore(url=f"sqlite:///{db_path}")


class JobStore:
    """Thin wrapper around the APScheduler job store."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._store = create_job_store(db_path)

    @property
    def store(self):
        return self._store

    @property
    def available(self) -> bool:
        return self._store is not None
