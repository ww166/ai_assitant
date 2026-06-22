"""APScheduler-based job scheduler.

Manages cron-style jobs for:
- Daily data sync (fetch latest bars)
- Daily backtest (re-run all strategies on recent data)
- Paper trading (poll data, generate signals, submit orders)
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

from quant_fund.data.pipeline import DataPipeline


class JobScheduler:
    """Scheduler for quant fund jobs."""

    def __init__(self, pipeline: DataPipeline) -> None:
        self.pipeline = pipeline
        self.scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
        self._jobs: dict[str, Any] = {}

    def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("scheduler started")

    def shutdown(self, wait: bool = True) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            logger.info("scheduler stopped")

    def add_cron_job(self, name: str, func: Callable[..., Any],
                     cron: str, **kwargs: Any) -> None:
        """Add a cron-scheduled job.

        cron: standard 5-field cron expression (min hour day month dow).
        """
        if name in self._jobs:
            logger.warning(f"job {name} already exists; replacing")
            self.scheduler.remove_job(name)
        parts = cron.split()
        if len(parts) != 5:
            raise ValueError(f"cron must have 5 fields, got {len(parts)}: {cron}")
        trigger = CronTrigger(
            minute=parts[0], hour=parts[1], day=parts[2],
            month=parts[3], day_of_week=parts[4],
            timezone="Asia/Shanghai",
        )
        job = self.scheduler.add_job(func, trigger=trigger, name=name,
                                      kwargs=kwargs, replace_existing=True)
        self._jobs[name] = job
        logger.info(f"added cron job '{name}': {cron}")

    def add_interval_job(self, name: str, func: Callable[..., Any],
                          minutes: int = 0, hours: int = 0,
                          seconds: int = 0, **kwargs: Any) -> None:
        """Add an interval-scheduled job."""
        if name in self._jobs:
            self.scheduler.remove_job(name)
        job = self.scheduler.add_job(
            func, "interval",
            minutes=minutes, hours=hours, seconds=seconds,
            kwargs=kwargs, name=name, replace_existing=True,
        )
        self._jobs[name] = job
        logger.info(f"added interval job '{name}': "
                    f"every {hours}h {minutes}m {seconds}s")

    def run_now(self, name: str) -> None:
        """Run a job immediately."""
        if name not in self._jobs:
            raise KeyError(f"job '{name}' not found")
        self._jobs[name].modify(next_run_time=datetime.now())
        logger.info(f"triggered immediate run of '{name}'")

    def list_jobs(self) -> list[dict[str, Any]]:
        """List all scheduled jobs."""
        result = []
        for j in self.scheduler.get_jobs():
            result.append({
                "id": j.id, "name": j.name,
                "next_run": str(j.next_run) if hasattr(j, "next_run") else None,
                "trigger": str(j.trigger),
            })
        return result
