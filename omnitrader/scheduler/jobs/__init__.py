"""
Scheduled job definitions for APScheduler.

Each job is a callable scheduled via TaskScheduler.
"""

from omnitrader.scheduler.jobs.morning_scan import morning_scan_job
from omnitrader.scheduler.jobs.eod_report import eod_report_job
from omnitrader.scheduler.jobs.cache_refresh import cache_refresh_job
from omnitrader.scheduler.jobs.health_check import health_check_job
