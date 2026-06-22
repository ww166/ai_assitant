"""Multi-factor model strategy.

Combines multiple factor signals (value, momentum, quality, volatility) into
a composite score. This is a simple equal-weight / weighted combination;
production versions would use regression-based factor weights.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class FactorModelStrategy(Strategy):
    """Multi-factor composite signal.

    Factors:
    - momentum: 12-1 month return (positive = strong)
    - mean_reversion: short-term reversal (negative = buy)
    - volatility: low-vol anomaly (negative vol z-score = buy)

    params:
        momentum_lookback: int = 252
        mr_lookback: int = 5
        vol_lookback: int = 60
        top_pct: float = 0.20
        bottom_pct: float = 0.20
        weights: dict[str, float] = {
            "momentum": 0.5, "mean_reversion": 0.3, "volatility": 0.2,
        }
    """

    name = "factor_model"
    description = "Multi-factor composite (momentum + mean-rev + low-vol)"
    version = "0.1.0"

    def __init__(self, momentum_lookback: int = 252, mr_lookback: int = 5,
                 vol_lookback: int = 60, top_pct: float = 0.20,
                 bottom_pct: float = 0.20,
                 weights: dict[str, float] | None = None,
                 **kwargs: Any) -> None:
        if weights is None:
            weights = {"momentum": 0.5, "mean_reversion": 0.3,
                       "volatility": 0.2}
        super().__init__(
            momentum_lookback=momentum_lookback, mr_lookback=mr_lookback,
            vol_lookback=vol_lookback, top_pct=top_pct, bottom_pct=bottom_pct,
            weights=weights, **kwargs,
        )

    def warmup_period(self) -> int:
        return max(self.params["momentum_lookback"],
                   self.params["vol_lookback"]) + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        p = self.params
        scores: dict[str, float] = {}
        for symbol, df in bars_by_symbol.items():
            if df is None or len(df) < self.warmup_period():
                continue
            close = df["close"]
            # Momentum
            if len(close) < p["momentum_lookback"]:
                continue
            mom = close.iloc[-1] / close.iloc[-p["momentum_lookback"]] - 1
            # Mean reversion (short-term)
            if len(close) < p["mr_lookback"] + 1:
                continue
            mr = -(close.iloc[-1] / close.iloc[-p["mr_lookback"] - 1] - 1)
            # Volatility (z-score of recent vol vs history)
            if len(close) < p["vol_lookback"]:
                continue
            log_ret = np.log(close / close.shift(1))
            recent_vol = log_ret.iloc[-p["vol_lookback"]:].std()
            hist_vol = log_ret.iloc[-252:].std() if len(log_ret) >= 252 else recent_vol
            if hist_vol == 0 or pd.isna(hist_vol):
                continue
            vol_z = (recent_vol - hist_vol) / hist_vol
            # Composite: weighted z-score (each factor cross-sectionally z-scored
            # to be comparable). Here we use simple weighted sum.
            score = (p["weights"]["momentum"] * mom
                     + p["weights"]["mean_reversion"] * mr
                     + p["weights"]["volatility"] * (-vol_z))
            if pd.isna(score):
                continue
            scores[symbol] = float(score)

        if not scores:
            return []

        # Cross-sectional rank
        sorted_syms = sorted(scores.items(), key=lambda x: x[1])
        n = len(sorted_syms)
        n_top = max(1, int(n * p["top_pct"]))
        n_bottom = max(1, int(n * p["bottom_pct"]))

        signals: list[Signal] = []
        for sym, _ in sorted_syms[:n_bottom]:
            signals.append(Signal(
                symbol=sym, datetime=current_time, side=Side.SELL,
                strength=-1.0, strategy_id=self.strategy_id,
            ))
        for sym, _ in sorted_syms[-n_top:]:
            signals.append(Signal(
                symbol=sym, datetime=current_time, side=Side.BUY,
                strength=1.0, strategy_id=self.strategy_id,
            ))
        return signals
