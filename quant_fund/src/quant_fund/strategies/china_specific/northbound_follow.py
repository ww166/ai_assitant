"""北向资金跟随策略.

逻辑: 北向资金 (沪深港通) 是"聪明钱"代理, 连续净流入预示短期上涨.
策略: 当沪股通+深股通 5 日累计净流入 > 阈值 -> 加仓 A 股.
        净流出 -> 减仓 (可降至 0).

应用: 用于择时, 而非选股. 控制整体仓位.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.data.china_specific.northbound import (
    NorthboundFlow, NorthboundSource,
)
from quant_fund.strategies.base import Strategy


class NorthboundFlowStrategy(Strategy):
    """北向资金择时策略 (单一标的 / 指数).

    当北向 5 日累计净流入 > 50 亿: BUY (满仓)
    当北向 5 日累计净流出 > -50 亿: SELL (清仓)
    其他: 持有 (无信号)

    标的: 沪深 300 ETF (510300) 或 创业板 ETF (159915) 等宽基
    """

    name = "northbound_flow"
    description = "北向资金择时"
    version = "0.1.0"

    def __init__(self, target_symbol: str = "510300.SH",
                 strong_inflow: float = 50.0,
                 strong_outflow: float = -50.0,
                 lookback_days: int = 5,
                 **kwargs: Any) -> None:
        super().__init__(
            target_symbol=target_symbol, strong_inflow=strong_inflow,
            strong_outflow=strong_outflow, lookback_days=lookback_days,
            **kwargs,
        )
        self._source = NorthboundSource()
        self._last_total: float = 0.0
        self._last_fetch_date: datetime | None = None

    def warmup_period(self) -> int:
        return 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        if self.params["target_symbol"] not in bars_by_symbol:
            return []
        # 缓存北向数据
        if (self._last_fetch_date is None
                or (current_time.date() - self._last_fetch_date.date()).days
                >= 1):
            try:
                self._last_total = self._source.latest_north_net(
                    days=self.params["lookback_days"],
                )["total"]
            except Exception:
                self._last_total = 0.0
            self._last_fetch_date = current_time

        if self._last_total > self.params["strong_inflow"]:
            return [Signal(
                symbol=self.params["target_symbol"], datetime=current_time,
                side=Side.BUY, strength=1.0,
                strategy_id=self.strategy_id,
                metadata={"north_total_yi": self._last_total},
            )]
        elif self._last_total < self.params["strong_outflow"]:
            return [Signal(
                symbol=self.params["target_symbol"], datetime=current_time,
                side=Side.SELL, strength=-1.0,
                strategy_id=self.strategy_id,
                metadata={"north_total_yi": self._last_total},
            )]
        return []


class NorthboundFlowStrategyLITE(Strategy):
    """北向资金择时 (外部数据注入)."""

    name = "northbound_flow_lite"
    description = "北向资金择时 (外部数据)"
    version = "0.1.0"

    def __init__(self, target_symbol: str = "510300.SH",
                 strong_inflow: float = 50.0,
                 strong_outflow: float = -50.0,
                 **kwargs: Any) -> None:
        super().__init__(
            target_symbol=target_symbol, strong_inflow=strong_inflow,
            strong_outflow=strong_outflow,
            **kwargs,
        )
        self._daily_totals: dict[str, float] = {}  # date -> net total (亿)

    def set_daily_totals(self, daily_totals: dict[str, float]) -> None:
        self._daily_totals.update(daily_totals)

    def warmup_period(self) -> int:
        return 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        if self.params["target_symbol"] not in bars_by_symbol:
            return []
        # 找最近 5 天的合计
        from datetime import timedelta
        end = current_time
        total = 0.0
        for i in range(5):
            d = (end - timedelta(days=i)).strftime("%Y-%m-%d")
            total += self._daily_totals.get(d, 0.0)

        if total > self.params["strong_inflow"]:
            return [Signal(
                symbol=self.params["target_symbol"], datetime=current_time,
                side=Side.BUY, strength=1.0,
                strategy_id=self.strategy_id,
                metadata={"north_total_yi": total},
            )]
        elif total < self.params["strong_outflow"]:
            return [Signal(
                symbol=self.params["target_symbol"], datetime=current_time,
                side=Side.SELL, strength=-1.0,
                strategy_id=self.strategy_id,
                metadata={"north_total_yi": total},
            )]
        return []
