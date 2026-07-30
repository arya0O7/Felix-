"""Tests for the scheduler."""

import pytest

from omnitrader.scheduler.scheduler import TaskScheduler


class TestTaskScheduler:

    def test_register_cron(self):
        sched = TaskScheduler()
        sched.register_cron("test_job", lambda: "ok", hour=9, minute=0)
        assert "test_job" in sched.job_ids
        assert sched.job_count == 1

    def test_run_once(self):
        results = []
        sched = TaskScheduler()
        sched.register_cron("counter", lambda: results.append(1), hour=9)
        sched.run_once("counter")
        assert results == [1]

    def test_run_once_unknown(self):
        sched = TaskScheduler()
        assert sched.run_once("nonexistent") is None

    def test_get_status(self):
        sched = TaskScheduler()
        sched.register_cron("j1", lambda: None, hour=9)
        status = sched.get_status()
        assert status["job_count"] == 1
        assert status["running"] is False
        assert "j1" in status["jobs"]

    def test_not_running_by_default(self):
        sched = TaskScheduler()
        assert sched.running is False
