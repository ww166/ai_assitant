"""Logging setup using loguru.

- Console + rotating file output
- Structured logging
- Idempotent setup() - safe to call multiple times
- Robust stdlib interception (handle custom log levels like urllib3's "Level 5")
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from loguru import logger


def setup_logging(log_level: str = "INFO", log_path: Path | str = "logs",
                  console: bool = True) -> None:
    """Configure loguru with console + file output.

    Idempotent: removes existing handlers and re-adds.
    """
    log_path = Path(log_path)
    log_path.mkdir(parents=True, exist_ok=True)
    log_file = log_path / "quant_fund.log"

    logger.remove()

    fmt = ("<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
           "<level>{level: <8}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
           "<level>{message}</level>")

    if console:
        logger.add(sys.stderr, level=log_level, format=fmt,
                   enqueue=True, backtrace=True, diagnose=False)

    logger.add(
        str(log_file),
        level=log_level,
        format=fmt,
        rotation="50 MB",
        retention="30 days",
        compression="zip",
        enqueue=True,
        backtrace=True,
        diagnose=False,
    )

    # Reset stdlib root logger
    root = logging.getLogger()
    root.handlers = [_InterceptHandler()]
    root.setLevel(logging.WARNING)

    # Mute chatty third-party loggers that use custom level names
    for name in ("urllib3", "urllib3.connectionpool", "asyncio", "akshare"):
        logging.getLogger(name).setLevel(logging.WARNING)


# Map stdlib numeric levels to loguru level names
_LEVEL_MAP = {
    logging.DEBUG: "DEBUG",
    logging.INFO: "INFO",
    logging.WARNING: "WARNING",
    logging.WARN: "WARNING",
    logging.ERROR: "ERROR",
    logging.CRITICAL: "CRITICAL",
    logging.FATAL: "CRITICAL",
}


class _InterceptHandler(logging.Handler):
    """Route stdlib log records into loguru safely.

    Handles custom urllib3 level names ("Level 5") by falling back to the
    record's numeric level.
    """

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = _LEVEL_MAP.get(record.levelno, "INFO")
            logger.opt(depth=6, exception=record.exc_info).log(
                level, record.getMessage(),
            )
        except Exception:  # noqa: BLE001
            # Never let logging break the app
            pass


def get_logger(name: str | None = None):
    """Return a logger, optionally bound to a name."""
    if name:
        return logger.bind(module=name)
    return logger
