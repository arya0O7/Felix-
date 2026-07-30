"""
Task scheduler — wraps APScheduler for managing recurring jobs.

Provides a simple interface for registering and controlling scheduled
tasks without direct APScheduler dependency in application code.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.scheduler.job_store import JobStore, create_job_store

log = get_logger(__name__, component="scheduler")

_HAS_APSCHEDULER = False
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    _HAS_APSCHEDULER = True
except ImportError:
    BackgroundScheduler = None  # type: ignore[assignment]
    CronTrigger = None  # type: ignore[assignment]


class TaskScheduler:
    """
    Manages scheduled jobs via APScheduler BackgroundScheduler.

    Gracefully degrades if APScheduler is not installed — jobs are
    registered but never fire (planned for the dependency install).

    Usage:
        scheduler = TaskScheduler()
        scheduler.register_cron("morning_scan", morning_scan_job, hour=7, minute=0)
        scheduler.start()
        # ...
        scheduler.stop()
    """

    def __init__(
        self,
        scheduler_timezone: Optional[str] = None,
        use_job_store: bool = False,
    ) -> None:
        self._scheduler_timezone = scheduler_timezone or config.get(
            "scheduler_timezone", "America/New_York"
        )
        self._job_store = JobStore() if use_job_store else None
        self._scheduler: Any = None
        self._jobs: List[Dict[str, Any]] = []
        self._running = False

        if _HAS_APSCHEDULER:
            kwargs: Dict[str, Any] = {
                "timezone": self._scheduler_timezone,
            }
            if self._job_store and self._job_store.available:
                kwargs["jobstores"] = {"default": self._job_store.store}

            self._scheduler = BackgroundScheduler(**kwargs)
        else:
            log.warning(
                "APScheduler not installed. Install with: pip install apscheduler"
            )

    def register_cron(
        self,
        job_id: str,
        func: Callable,
        **cron_kwargs: Any,
    ) -> None:
        """
        Register a cron-triggered job.

        Args:
            job_id: Unique identifier for the job.
            func: Callable to run.
            **cron_kwargs: cron expression kwargs (hour, minute, day_of_week, etc.)
        """
        job_def = {
            "id": job_id,
            "func": func,
            "trigger": "cron",
            "kwargs": {k: v for k, v in cron_kwargs.items() if not k.startswith("_")},
            "cron_kwargs": cron_kwargs,
        }
        self._jobs.append(job_def)
        log.info(f"Registered cron job: {job_id} [{cron_kwargs}]")

    def start(self) -> None:
        """Start the scheduler. Jobs begin firing at their scheduled times."""
        if self._running:
            log.warning("Scheduler already running")
            return

        if not self._scheduler:
            log.warning("APScheduler not available — jobs will not fire")
            return

        for job in self._jobs:
            trigger = CronTrigger(**job["cron_kwargs"])
            self._scheduler.add_job(
                job["func"],
                trigger=trigger,
                id=job["id"],
                replace_existing=True,
                name=job["id"],
            )

        self._scheduler.start()
        self._running = True
        log.info(f"Scheduler started with {len(self._jobs)} jobs")

    def stop(self) -> None:
        """Stop the scheduler gracefully."""
        if self._scheduler and self._running:
            self._scheduler.shutdown(wait=False)
            self._running = False
            log.info("Scheduler stopped")

    def run_once(self, job_id: str) -> Optional[Any]:
        """Execute a registered job immediately (for testing)."""
        for job in self._jobs:
            if job["id"] == job_id:
                return job["func"]()
        log.warning(f"Job {job_id} not found")
        return None

    @property
    def running(self) -> bool:
        return self._running

    @property
    def job_count(self) -> int:
        return len(self._jobs)

    @property
    def job_ids(self) -> List[str]:
        return [j["id"] for j in self._jobs]

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self._running,
            "apscheduler_available": _HAS_APSCHEDULER,
            "job_count": self.job_count,
            "jobs": self.job_ids,
            "timezone": self._scheduler_timezone,
        }


# ---------------------------------------------------------------------------
# Factory with default jobs pre-registered
# ---------------------------------------------------------------------------

_default_scheduler: Optional[TaskScheduler] = None


def get_scheduler(use_job_store: bool = False) -> TaskScheduler:
    """Get or create the module-level scheduler with default jobs."""
    global _default_scheduler
    if _default_scheduler is None:
        _default_scheduler = TaskScheduler(use_job_store=use_job_store)
        _register_default_jobs(_default_scheduler)
    return _default_scheduler


def _register_default_jobs(scheduler: TaskScheduler) -> None:
    """Register the standard set of scheduled jobs."""
    from omnitrader.scheduler.jobs import (
        cache_refresh_job,
        eod_report_job,
        health_check_job,
        morning_scan_job,
    )

    # Daily jobs
    scheduler.register_cron("cache_refresh", cache_refresh_job, hour=6, minute=0)
    scheduler.register_cron("morning_scan", morning_scan_job, hour=7, minute=0)
    scheduler.register_cron("eod_report", eod_report_job, hour=16, minute=30)

    # Periodic health check (every 30 min during market hours)
    scheduler.register_cron(
        "health_check",
        health_check_job,
        hour="9-16",
        minute="*/30",
        day_of_week="mon-fri",
    )
