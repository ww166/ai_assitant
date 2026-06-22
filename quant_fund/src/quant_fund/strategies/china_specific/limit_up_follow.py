"""涨停板预期策略.

A 股涨停 (主板 +10%, 创业板/科创板 +20%) 是重要的情绪指标.
典型主力行为:
- 上午封板 (10:30 前) -> 强势
- 午后封板 -> 一般
- 反复开板 -> 弱势

策略 (T+1 制度下):
- T 日盘中检测某股票接近涨停 (> 9% 涨幅, 未涨停)
- T+1 日开盘买入 (跟随强势)
- 持有 N 日, 止盈止损

简化版: 基于日线 close 涨幅判断 (实际盘中需要分钟线).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class LimitUpFollowStrategy(Strategy):
    """涨停板预期策略 (日线版).

    触发条件 (T 日):
    1. 涨幅 >= 9% (主板) 或 >= 19% (创业板/科创板)
    2. 未触板 (close < upper_limit, 留有空间)
    3. 量能放大 (> 20 日均量 1.5x)

    信号: T+1 日开盘买入 (跟随强势)
    """

    name = "limit_up_follow"
    description = "涨停板预期跟随 (日线版)"
    version = "0.1.0"

    def __init__(self, change_pct_threshold: float = 0.09,
                 max_change_pct: float = 0.099,
                 volume_ratio: float = 1.5,
                 lookback: int = 20,
                 **kwargs: Any) -> None:
        super().__init__(
            change_pct_threshold=change_pct_threshold,
            max_change_pct=max_change_pct,
            volume_ratio=volume_ratio,
            lookback=lookback, **kwargs,
        )

    def warmup_period(self) -> int:
        return self.params["lookback"] + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        p = self.params
        for sym, df in bars_by_symbol.items():
            if df is None or len(df) < self.warmup_period():
                continue
            close = df["close"]
            high = df["high"]
            volume = df["volume"]

            last_close = close.iloc[-1]
            prev_close = close.iloc[-2]
            change_pct = (last_close - prev_close) / prev_close
            if not (p["change_pct_threshold"] <= change_pct < p["max_change_pct"]):
                continue
            # 量能
            recent_vol = volume.iloc[-1]
            avg_vol = volume.iloc[-p["lookback"]:].mean()
            if avg_vol <= 0 or recent_vol < avg_vol * p["volume_ratio"]:
                continue
            # 当日振幅 (high - low) / prev_close
            amplitude = (high.iloc[-1] - df["low"].iloc[-1]) / prev_close
            if amplitude < 0.03:  # 振幅太小, 没交易
                continue
            # 强度按接近涨停的程度
            strength = min(1.0, change_pct / 0.10)
            signals.append(Signal(
                symbol=sym, datetime=current_time, side=Side.BUY,
                strength=strength, strategy_id=self.strategy_id,
                metadata={"change_pct": change_pct,
                          "volume_ratio": recent_vol / avg_vol},
            ))
        return signals
