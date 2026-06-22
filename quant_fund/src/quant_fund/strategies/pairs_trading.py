"""Statistical arbitrage: pairs trading.

Finds cointegrated pairs and trades the spread using a z-score model.
This is a simplified implementation suitable for backtesting; production
versions should use Kalman filter or rolling cointegration tests.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class PairsTradingStrategy(Strategy):
    """Simple z-score pairs trading.

    The strategy expects a universe of pairs (specified as 'symbol' = base,
    'metadata' contains 'pair' = quote symbol). When the z-score of the
    spread diverges, the strategy emits a signal to long/short the spread.

    params:
        lookback: int = 60  # window for z-score
        entry_z: float = 2.0
        exit_z: float = 0.5
        hedge_ratio_method: str = "rolling_ols"  # or "fixed"
    """

    name = "pairs_trading"
    description = "Statistical arbitrage: pairs z-score"
    version = "0.1.0"

    def __init__(self, lookback: int = 60, entry_z: float = 2.0,
                 exit_z: float = 0.5, **kwargs: Any) -> None:
        super().__init__(lookback=lookback, entry_z=entry_z, exit_z=exit_z,
                         **kwargs)

    def warmup_period(self) -> int:
        return self.params["lookback"] + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        # Pairs trading requires symbol pair metadata; this base
        # implementation works on a pre-set of pairs supplied in self._pairs
        # (call set_pairs() before use). Returns no signals if no pairs set.
        if not getattr(self, "_pairs", None):
            return []
        return self._compute_signals(bars_by_symbol, current_time)

    def set_pairs(self, pairs: list[tuple[str, str]]) -> None:
        """Set the list of (base, quote) pairs to trade."""
        self._pairs = pairs

    def _compute_signals(self, bars_by_symbol: dict[str, pd.DataFrame],
                          current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        p = self.params
        lookback = p["lookback"]
        for base, quote in self._pairs:
            if base not in bars_by_symbol or quote not in bars_by_symbol:
                continue
            df_b = bars_by_symbol[base]
            df_q = bars_by_symbol[quote]
            if df_b is None or df_q is None or len(df_b) < lookback or len(df_q) < lookback:
                continue
            # Align on datetime
            joined = pd.DataFrame({
                "b": df_b["close"].values,
                "q": df_q["close"].values,
            }).dropna()
            if len(joined) < lookback:
                continue
            # Compute hedge ratio via rolling OLS
            x = joined["q"].values
            y = joined["b"].values
            x_mean = x.mean()
            y_mean = y.mean()
            cov = ((x - x_mean) * (y - y_mean)).sum() / len(x)
            var_x = ((x - x_mean) ** 2).sum() / len(x)
            if var_x == 0:
                continue
            beta = cov / var_x
            spread = y - beta * x
            mean_s = spread[-lookback:].mean()
            std_s = spread[-lookback:].std()
            if std_s == 0 or pd.isna(std_s):
                continue
            z = (spread[-1] - mean_s) / std_s

            # Entry: z > entry_z -> short spread (sell base, buy quote)
            #        z < -entry_z -> long spread (buy base, sell quote)
            # Exit: z crosses back through exit_z
            state = self._get_state(base, quote)
            if state == "flat":
                if z > p["entry_z"]:
                    # Spread too high: sell base, buy quote
                    signals.append(Signal(
                        symbol=base, datetime=current_time, side=Side.SELL,
                        strength=-1.0, strategy_id=self.strategy_id,
                        metadata={"pair": quote, "action": "short_spread"},
                    ))
                    signals.append(Signal(
                        symbol=quote, datetime=current_time, side=Side.BUY,
                        strength=1.0, strategy_id=self.strategy_id,
                        metadata={"pair": base, "action": "long_spread"},
                    ))
                    self._set_state(base, quote, "short")
                elif z < -p["entry_z"]:
                    signals.append(Signal(
                        symbol=base, datetime=current_time, side=Side.BUY,
                        strength=1.0, strategy_id=self.strategy_id,
                        metadata={"pair": quote, "action": "long_spread"},
                    ))
                    signals.append(Signal(
                        symbol=quote, datetime=current_time, side=Side.SELL,
                        strength=-1.0, strategy_id=self.strategy_id,
                        metadata={"pair": base, "action": "short_spread"},
                    ))
                    self._set_state(base, quote, "long")
            elif state == "long" and z > -p["exit_z"]:
                self._close_pair(base, quote, signals, current_time)
                self._set_state(base, quote, "flat")
            elif state == "short" and z < p["exit_z"]:
                self._close_pair(base, quote, signals, current_time)
                self._set_state(base, quote, "flat")
        return signals

    def _states(self) -> dict:
        if not hasattr(self, "_pair_states"):
            self._pair_states = {}
        return self._pair_states

    def _get_state(self, base: str, quote: str) -> str:
        return self._states().get((base, quote), "flat")

    def _set_state(self, base: str, quote: str, state: str) -> None:
        self._states()[(base, quote)] = state

    def _close_pair(self, base: str, quote: str, signals: list[Signal],
                    current_time: datetime) -> None:
        state = self._get_state(base, quote)
        if state == "long":
            signals.append(Signal(symbol=base, datetime=current_time,
                                   side=Side.SELL, strength=-1.0,
                                   strategy_id=self.strategy_id))
            signals.append(Signal(symbol=quote, datetime=current_time,
                                   side=Side.BUY, strength=1.0,
                                   strategy_id=self.strategy_id))
        elif state == "short":
            signals.append(Signal(symbol=base, datetime=current_time,
                                   side=Side.BUY, strength=1.0,
                                   strategy_id=self.strategy_id))
            signals.append(Signal(symbol=quote, datetime=current_time,
                                   side=Side.SELL, strength=-1.0,
                                   strategy_id=self.strategy_id))
