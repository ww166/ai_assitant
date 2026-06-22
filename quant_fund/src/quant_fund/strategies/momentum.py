"""Cross-sectional momentum strategy.

Ranks universe by 12-1 month return (skip last month) and goes long
top decile, short bottom decile.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class CrossSectionalMomentumStrategy(Strategy):
    """Cross-sectional momentum (long top, short bottom)."""

    name = "momentum"
    description = "Cross-sectional momentum: long top decile, short bottom"
    version = "0.1.0"

    def __init__(self, lookback: int = 252, skip: int = 21,
                 top_pct: float = 0.10, bottom_pct: float = 0.10,
                 **kwargs: Any) -> None:
        super().__init__(lookback=lookback, skip=skip,
                         top_pct=top_pct, bottom_pct=bottom_pct, **kwargs)
        if not 0 < top_pct < 0.5:
            raise ValueError("top_pct must be in (0, 0.5)")
        if not 0 < bottom_pct < 0.5:
            raise ValueError("bottom_pct must be in (0, 0.5)")

    def warmup_period(self) -> int:
        return self.params["lookback"] + self.params["skip"] + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        p = self.params

        # Compute cross-sectional return for each symbol
        returns: dict[str, float] = {}
        for symbol, df in bars_by_symbol.items():
            if df is None or len(df) < self.warmup_period():
                continue
            close = df["close"]
            if len(close) <= p["skip"] + p["lookback"]:
                continue
            # Return from t - skip - lookback to t - skip
            ret_series = close.pct_change(periods=p["lookback"], fill_method=None)
            if len(ret_series) <= p["skip"]:
                continue
            ret = ret_series.iloc[-(p["skip"] + 1)]
            if pd.isna(ret):
                continue
            returns[symbol] = float(ret)

        if not returns:
            return signals

        # Rank
        sorted_symbols = sorted(returns.items(), key=lambda x: x[1])
        n = len(sorted_symbols)
        n_top = max(1, int(n * p["top_pct"]))
        n_bottom = max(1, int(n * p["bottom_pct"]))

        for i, (sym, _) in enumerate(sorted_symbols[:n_bottom]):
            signals.append(Signal(
                symbol=sym, datetime=current_time, side=Side.SELL,
                strength=-1.0, strategy_id=self.strategy_id,
            ))
        for i, (sym, _) in enumerate(sorted_symbols[-n_top:]):
            signals.append(Signal(
                symbol=sym, datetime=current_time, side=Side.BUY,
                strength=1.0, strategy_id=self.strategy_id,
            ))
        return signals
