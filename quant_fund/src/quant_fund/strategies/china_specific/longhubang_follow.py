"""龙虎榜跟随策略.

逻辑: T 日龙虎榜披露, 净买入金额占市场总成交额 > 阈值 (默认 5%),
或游资席位 (待识别) 净买入 -> T+1 日开盘买入, 持有 N 天.

依据: 游资有信息优势, 跟随有正期望值.
但 2024 监管趋严, 游资活跃度下降, 需要动态调整.

注意: T+1 制度, T 日买入次日才能卖. 所以策略逻辑:
- T 日 (龙虎榜发布日) 看龙虎榜数据
- T+1 日 开盘买入
- 持有 T+N 日 (默认 5)
- 在 T+N+1 日 开盘卖出 (或止盈/止损)
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.data.china_specific.longhubang import (
    LonghubangRecord, LonghubangSource,
)
from quant_fund.strategies.base import Strategy


class LonghubangFollowStrategy(Strategy):
    """龙虎榜跟随策略.

    拉取最新 T 日龙虎榜数据, 对净买入占比 > 阈值的股票
    在 T+1 日 开盘买入.
    """

    name = "longhubang_follow"
    description = "跟随龙虎榜强势买入"
    version = "0.1.0"

    def __init__(self, net_buy_ratio_threshold: float = 0.05,
                 turnover_rate_min: float = 3.0,
                 turnover_rate_max: float = 30.0,
                 lookback_days: int = 1,
                 **kwargs: Any) -> None:
        super().__init__(
            net_buy_ratio_threshold=net_buy_ratio_threshold,
            turnover_rate_min=turnover_rate_min,
            turnover_rate_max=turnover_rate_max,
            lookback_days=lookback_days, **kwargs,
        )
        self._source = LonghubangSource()
        self._lhb_cache: dict[str, LonghubangRecord] = {}
        self._last_fetch_date: datetime | None = None

    def warmup_period(self) -> int:
        return 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        # 每天拉一次龙虎榜 (T 日)
        if (self._last_fetch_date is None
                or (current_time.date() - self._last_fetch_date.date()).days
                >= self.params["lookback_days"]):
            self._refresh_lhb_cache(current_time)
            self._last_fetch_date = current_time

        signals: list[Signal] = []
        threshold = self.params["net_buy_ratio_threshold"]
        turnover_min = self.params["turnover_rate_min"]
        turnover_max = self.params["turnover_rate_max"]

        for sym, _ in bars_by_symbol.items():
            rec = self._lhb_cache.get(sym)
            if rec is None:
                continue
            if not rec.is_strong_buy(threshold=threshold):
                continue
            if not (turnover_min <= rec.turnover_rate <= turnover_max):
                continue
            # 强度按净买占比缩放
            strength = min(1.0, rec.net_buy_ratio() / 0.10)
            signals.append(Signal(
                symbol=sym, datetime=current_time,
                side=Side.BUY, strength=strength,
                strategy_id=self.strategy_id,
                metadata={"net_buy_amount": rec.net_buy_amount,
                          "reason": rec.reason},
            ))
        return signals

    def _refresh_lhb_cache(self, current_time: datetime) -> None:
        """刷新龙虎榜缓存 (T 日数据, T+1 可用)."""
        end = current_time
        # 龙虎榜 T 日 数据 T+1 日才披露, 但策略是 T+1 用, 所以查前 1 日
        from datetime import timedelta
        fetch_date = end - timedelta(days=1)
        try:
            records = self._source.fetch(
                start=datetime(fetch_date.year, fetch_date.month, fetch_date.day),
                end=datetime(fetch_date.year, fetch_date.month, fetch_date.day),
            )
        except Exception:
            records = []
        self._lhb_cache = {r.symbol: r for r in records}


class LonghubangFollowStrategyLITE(Strategy):
    """龙虎榜跟随策略 (无网络依赖, 接受外部数据注入).

    用于回测/纸盘, 外部通过 set_lhb_records() 注入 T 日数据.
    """

    name = "longhubang_follow_lite"
    description = "龙虎榜跟随 (外部数据)"
    version = "0.1.0"

    def __init__(self, net_buy_ratio_threshold: float = 0.05,
                 turnover_rate_min: float = 3.0,
                 turnover_rate_max: float = 30.0,
                 **kwargs: Any) -> None:
        super().__init__(
            net_buy_ratio_threshold=net_buy_ratio_threshold,
            turnover_rate_min=turnover_rate_min,
            turnover_rate_max=turnover_rate_max,
            **kwargs,
        )
        self._records_by_date: dict[str, dict[str, LonghubangRecord]] = {}

    def set_records(self, records: list[LonghubangRecord]) -> None:
        """注入龙虎榜数据 (按日期组织)."""
        grouped: dict[str, dict[str, LonghubangRecord]] = {}
        for r in records:
            d = r.date.strftime("%Y-%m-%d")
            grouped.setdefault(d, {})[r.symbol] = r
        self._records_by_date.update(grouped)

    def warmup_period(self) -> int:
        return 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        d = current_time.strftime("%Y-%m-%d")
        records = self._records_by_date.get(d, {})
        threshold = self.params["net_buy_ratio_threshold"]
        turnover_min = self.params["turnover_rate_min"]
        turnover_max = self.params["turnover_rate_max"]
        for sym in bars_by_symbol:
            rec = records.get(sym)
            if rec is None:
                continue
            if not rec.is_strong_buy(threshold=threshold):
                continue
            if not (turnover_min <= rec.turnover_rate <= turnover_max):
                continue
            strength = min(1.0, rec.net_buy_ratio() / 0.10)
            signals.append(Signal(
                symbol=sym, datetime=current_time,
                side=Side.BUY, strength=strength,
                strategy_id=self.strategy_id,
                metadata={"net_buy_amount": rec.net_buy_amount},
            ))
        return signals
