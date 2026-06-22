"""业绩驱动策略.

逻辑: 业绩超预期是重要的 alpha 来源.
- 业绩预告/快报: EPS/营收/净利润 同比增长
- 业绩超预期 -> 后续 1-3 月有显著正收益
- 业绩低于预期 -> 后续 1-3 月显著负收益

策略:
- 季度业绩披露后, 按业绩同比增速排名
- 选前 20% 业绩最好的 (净利润同比 > 30% 或营收同比 > 30%)
- 持有 1-3 月
- 季度再平衡
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class EarningsDriveStrategy(Strategy):
    """业绩驱动策略 (LITE, 外部数据注入).

    输入: 每个季度的业绩排名 (前 N, 后 N)
    输出: 多头 (前 N), 空头 (后 N)
    """

    name = "earnings_drive"
    description = "业绩驱动 (横截面多空)"
    version = "0.1.0"

    def __init__(self, top_pct: float = 0.10,
                 bottom_pct: float = 0.10,
                 rebalance_dates: list[str] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(
            top_pct=top_pct, bottom_pct=bottom_pct,
            rebalance_dates=rebalance_dates or [],
            **kwargs,
        )
        self._quarterly_top: dict[str, list[str]] = {}  # quarter -> symbols
        self._quarterly_bottom: dict[str, list[str]] = {}

    def set_quarter_picks(self, quarter: str, top: list[str],
                           bottom: list[str]) -> None:
        """注入每季度的多空名单. e.g. quarter='2024Q4'."""
        self._quarterly_top[quarter] = top
        self._quarterly_bottom[quarter] = bottom

    def warmup_period(self) -> int:
        return 1

    def _current_quarter(self, dt: datetime) -> str:
        return f"{dt.year}Q{(dt.month - 1) // 3 + 1}"

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        q = self._current_quarter(current_time)
        top = set(self._quarterly_top.get(q, []))
        bottom = set(self._quarterly_bottom.get(q, []))
        if not top and not bottom:
            return []
        signals: list[Signal] = []
        for sym in bars_by_symbol:
            if sym in top:
                signals.append(Signal(
                    symbol=sym, datetime=current_time, side=Side.BUY,
                    strength=1.0, strategy_id=self.strategy_id,
                    metadata={"quarter": q, "action": "long"},
                ))
            elif sym in bottom:
                signals.append(Signal(
                    symbol=sym, datetime=current_time, side=Side.SELL,
                    strength=-1.0, strategy_id=self.strategy_id,
                    metadata={"quarter": q, "action": "short"},
                ))
        return signals
