"""Production scheduler: 周期执行 daily cycle / health / recovery.

Usage:
    python -m quant_fund.scripts.run_scheduler
    python -m quant_fund.scripts.run_scheduler --no-auto
"""

from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

from loguru import logger

from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
from quant_fund.ops.health import HealthMonitor, HealthStatus
from quant_fund.ops.health.monitor import default_recovery_manager
from quant_fund.scheduling.scheduler import JobScheduler
from quant_fund.scheduling.jobs import daily_data_sync_job
from quant_fund.utils.logging import setup_logging


def _run_daily_cycle() -> None:
    try:
        dc = DailyCycle(DailyCycleConfig(enable_macro=True))
        res = dc.run()
        logger.info(
            f"daily cycle: ok={res.ok} regime={res.regime} "
            f"signals={res.n_signals_combined} orders={res.n_orders}"
        )
    except Exception as e:
        logger.exception(f"daily cycle failed: {e}")


def _run_health() -> None:
    try:
        m = HealthMonitor()
        m.run()
        s = m.overall_status()
        logger.info(f"health: {s.value}")
        alerts = m.should_alert()
        for ck in alerts:
            logger.warning(
                f"HEALTH ALERT: {ck.name} failed {ck.n_consecutive_failures} "
                f"consecutively: {ck.message}"
            )
    except Exception as e:
        logger.exception(f"health check failed: {e}")


def _run_recovery() -> None:
    try:
        rm = default_recovery_manager()
        results = rm.run_all_available()
        for name, ok in results:
            logger.info(f"recovery {name}: {'OK' if ok else 'FAILED'}")
    except Exception as e:
        logger.exception(f"recovery failed: {e}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Quant Fund 生产 scheduler"
    )
    parser.add_argument("--cron-data-sync", default="0 16 * * 1-5",
                          help="数据同步 cron")
    parser.add_argument("--cron-daily-cycle", default="30 9 * * 1-5",
                          help="daily cycle cron")
    parser.add_argument("--cron-health", default="*/5 * * * *",
                          help="健康检查 cron")
    parser.add_argument("--cron-recovery", default="0 * * * *",
                          help="恢复 cron")
    args = parser.parse_args()

    setup_logging(log_level="INFO", log_path=Path("logs"))
    logger.info("starting production scheduler")

    from unittest.mock import MagicMock
    pipeline = MagicMock()
    sch = JobScheduler(pipeline)

    sch.add_cron_job("data_sync", daily_data_sync_job,
                      cron=args.cron_data_sync,
                      universe_name="hs300", lookback_days=7)
    sch.add_cron_job("daily_cycle", _run_daily_cycle,
                      cron=args.cron_daily_cycle)
    sch.add_cron_job("health", _run_health,
                      cron=args.cron_health)
    sch.add_cron_job("recovery", _run_recovery,
                      cron=args.cron_recovery)

    sch.start()
    logger.info("scheduler started. jobs:")
    for j in sch.list_jobs():
        logger.info(f"  - {j['name']}: next={j.get('next_run_time', '?')}")

    def _signal_handler(sig: int, frame: object) -> None:
        logger.info(f"received signal {sig}, shutting down")
        sch.shutdown()
        sys.exit(0)
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
