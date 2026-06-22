"""限售解禁风险过滤.

不是策略, 是过滤器: 在策略组合中, 减仓高解禁压力的股票.

逻辑: 限售解禁日前后 20 天, 股价通常承压.
- 解禁占比 > 5%: 减仓
- 解禁占比 > 10%: 清仓

用法: 在策略中作为过滤器调用.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from quant_fund.data.china_specific.restricted_release import (
    ReleaseEvent, RestrictedReleaseSource,
)
from quant_fund.utils.logging import get_logger

logger = get_logger("release_filter")


class ReleasePressureFilter:
    """限售解禁风险过滤器."""

    def __init__(self, source: RestrictedReleaseSource | None = None,
                 high_pressure_threshold: float = 0.05,
                 extreme_pressure_threshold: float = 0.10,
                 window_days: int = 20,
                 should_reduce_threshold: float = 0.4) -> None:
        self.source = source or RestrictedReleaseSource()
        self.high_pressure_threshold = high_pressure_threshold
        self.extreme_pressure_threshold = extreme_pressure_threshold
        self.window_days = window_days
        self._cache: list[ReleaseEvent] = []
        self._cache_loaded_at: datetime | None = None

    def refresh(self, start: datetime, end: datetime,
                 force: bool = False) -> None:
        if (not force and self._cache_loaded_at
                and (start - self._cache_loaded_at).days < 30):
            return
        try:
            self._cache = self.source.fetch(start, end)
        except Exception as e:
            logger.warning(f"release refresh failed: {e}")
            self._cache = []
        self._cache_loaded_at = start

    def pressure_score(self, symbol: str, dt: datetime) -> float:
        """返回某日某股票的解禁压力分数 (0-1).

        0: 无压力
        1: 极端压力 (即将解禁 > 10% 流通市值)
        """
        for ev in self._cache:
            if ev.symbol != symbol:
                continue
            days_to_release = (ev.date - dt).days
            if -self.window_days <= days_to_release <= self.window_days:
                # 越接近解禁日, 压力越大
                proximity = 1.0 - abs(days_to_release) / self.window_days
                if ev.pct_of_market_cap > self.extreme_pressure_threshold:
                    return min(1.0, proximity * 1.0)
                elif ev.pct_of_market_cap > self.high_pressure_threshold:
                    return min(1.0, proximity * 0.5)
                else:
                    return min(1.0, proximity * 0.2)
        return 0.0

    def should_reduce(self, symbol: str, dt: datetime) -> tuple[bool, float]:
        """判断是否应该减仓.

        Returns:
            (should_reduce, target_weight_multiplier)
            multiplier in [0, 1]: 1=不调整, 0=清仓
        """
        score = self.pressure_score(symbol, dt)
        thr = getattr(self, "should_reduce_threshold", 0.4)
        if score >= 0.8:
            return True, 0.0  # 清仓
        elif score >= thr:
            return True, 0.5  # 减半
        return False, 1.0
