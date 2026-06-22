"""Time management for backtest and live trading.

A single Clock instance provides the current time and supports scheduling
of callbacks. In backtest mode time is driven by event loop; in live mode
it is wall clock.
"""

from __future__ import annotations

import asyncio
import time as _time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ClockMode(str, Enum):
    BACKTEST = "BACKTEST"
    REPLAY = "REPLAY"
    LIVE = "LIVE"


@dataclass(slots=True)
class Clock:
    """Trading clock - sources the current time."""

    mode: ClockMode = ClockMode.LIVE
    _now: datetime | None = None  # override for backtest

    def now(self) -> datetime:
        """Current time. Backtest mode uses _now; live uses UTC."""
        if self.mode == ClockMode.LIVE:
            return datetime.now(tz=timezone.utc)
        if self._now is None:
            return datetime.now(tz=timezone.utc)
        return self._now

    def set_time(self, dt: datetime) -> None:
        """Set the clock to a specific time (backtest/replay)."""
        self._now = dt

    def advance(self, **kwargs: Any) -> None:
        """Advance the clock by timedelta kwargs (days=, seconds=, etc.)."""
        from datetime import timedelta
        if self._now is None:
            self._now = datetime.now(tz=timezone.utc)
        self._now = self._now + timedelta(**kwargs)

    def unix_now(self) -> float:
        """Current time as Unix epoch (UTC)."""
        if self.mode == ClockMode.LIVE or self._now is None:
            return _time.time()
        return self._now.timestamp()


def schedule(clock: Clock, delay_seconds: float,
             callback: Callable[[], Any]) -> asyncio.Task[Any] | None:
    """Schedule a one-shot async callback after delay_seconds.

    Returns the asyncio.Task if event loop is running, else None.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None

    async def _wrapper() -> Any:
        await asyncio.sleep(delay_seconds)
        return callback()

    return loop.create_task(_wrapper())
