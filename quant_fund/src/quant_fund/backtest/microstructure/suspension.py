"""停牌检测与处理.

A 股停牌原因:
- 重大资产重组 (1 月 - 数年)
- 重大事项公告 (1-2 个交易日)
- 股价异常波动 (1-2 个交易日, 自查)
- 监管问询 (不定)
- 退市风险警示 (不定)
- 股东大会/股权激励 (1 天)
- 澄清公告 (1 天)

复牌特征:
- 当日无涨跌幅限制 (新规)
- 跳空 (补涨/补跌)
- 流动性可能枯竭 (长期停牌后)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Iterable

import pandas as pd

from quant_fund.data.calendar import TradingCalendar
from quant_fund.data.sources.akshare_source import AkshareDataSource
from quant_fund.data.sources.baostock_source import BaostockDataSource


@dataclass(slots=True)
class SuspensionEvent:
    """停牌事件."""

    symbol: str
    start_date: date
    end_date: date | None  # None 表示进行中
    reason: str = "未知"
    source: str = ""  # 来源 (e.g. "交易所公告")


@dataclass(slots=True)
class SuspensionCalendar:
    """停牌日历: 跟踪所有已知停牌事件."""

    events: list[SuspensionEvent] = field(default_factory=list)
    _index: dict[tuple[str, date], SuspensionEvent | None] = field(
        default_factory=dict, init=False,
    )

    def add(self, event: SuspensionEvent) -> None:
        self.events.append(event)
        self._rebuild_index()

    def add_batch(self, events: Iterable[SuspensionEvent]) -> None:
        self.events.extend(events)
        self._rebuild_index()

    def _rebuild_index(self) -> None:
        self._index = {}
        for ev in self.events:
            d = ev.start_date
            end = ev.end_date or date.today()
            while d <= end:
                self._index[(ev.symbol, d)] = ev
                d = d + timedelta(days=1)

    def is_suspended(self, symbol: str, dt: date | datetime) -> bool:
        """判断某股票在某日是否停牌."""
        if isinstance(dt, datetime):
            dt = dt.date()
        return self._index.get((symbol, dt)) is not None

    def get_event(self, symbol: str, dt: date | datetime) -> SuspensionEvent | None:
        if isinstance(dt, datetime):
            dt = dt.date()
        return self._index.get((symbol, dt))

    def fill_missing_dates(self, all_symbols: Iterable[str],
                            all_dates: Iterable[date],
                            bar_data: dict[str, pd.DataFrame]) -> list[SuspensionEvent]:
        """从缺失的 bar 推断停牌.

        逻辑: 如果某日某 symbol 没有 bar 数据 (但相邻日有),
        推断为停牌. 仅作为启发式, 真实数据以交易所公告为准.
        """
        new_events: list[SuspensionEvent] = []
        sym_to_dates: dict[str, set[date]] = {}
        for sym, df in bar_data.items():
            if "datetime" not in df.columns:
                continue
            sym_to_dates[sym] = {d.date() if hasattr(d, "date") else d
                                  for d in df["datetime"]}

        all_date_set = set(all_dates)
        for sym in all_symbols:
            present = sym_to_dates.get(sym, set())
            missing = sorted(all_date_set - present)
            if not missing:
                continue
            # 合并连续缺失为单次停牌
            start = missing[0]
            prev = start
            for d in missing[1:]:
                if (d - prev).days <= 5:  # 容忍 5 天间隔 (周末/节假日)
                    prev = d
                else:
                    if (prev - start).days >= 1:  # 至少 1 天
                        ev = SuspensionEvent(
                            symbol=sym, start_date=start, end_date=prev,
                            reason="推断停牌 (无成交数据)", source="bar_gap",
                        )
                        new_events.append(ev)
                    start = d
                    prev = d
            if (prev - start).days >= 1:
                ev = SuspensionEvent(
                    symbol=sym, start_date=start, end_date=prev,
                    reason="推断停牌 (无成交数据)", source="bar_gap",
                )
                new_events.append(ev)
        return new_events


def load_suspension_events(
    symbol: str,
    start: date,
    end: date,
    source: str = "auto",
) -> list[SuspensionEvent]:
    """从数据源加载某股票的停牌事件.

    source: "akshare" | "baostock" | "auto"
    """
    events: list[SuspensionEvent] = []
    if source in ("baostock", "auto"):
        try:
            bs = BaostockDataSource()
            try:
                # baostock 的 query_history_k_data_plus 返回的 volume=0 或缺失可能为停牌
                # 简化: 用 bar gap 检测
                bars = bs.fetch_bars(
                    symbol, datetime.combine(start, datetime.min.time()),
                    datetime.combine(end, datetime.min.time()),
                    frequency="1D", adjust="qfq",
                )
                from collections import defaultdict
                date_has_bar = {b.datetime.date() for b in bars}
                cal = TradingCalendar()
                all_dates = set(cal.trading_days_between(start, end))
                missing = sorted(all_dates - date_has_bar)
                if missing:
                    s = missing[0]
                    p = s
                    for d in missing[1:]:
                        if (d - p).days <= 5:
                            p = d
                        else:
                            if (p - s).days >= 2:
                                events.append(SuspensionEvent(
                                    symbol=symbol, start_date=s, end_date=p,
                                    reason="baostock 推断", source="baostock",
                                ))
                            s = d
                            p = d
                    if (p - s).days >= 2:
                        events.append(SuspensionEvent(
                            symbol=symbol, start_date=s, end_date=p,
                            reason="baostock 推断", source="baostock",
                        ))
            finally:
                bs.close()
        except Exception:
            pass
    return events
