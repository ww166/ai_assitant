"""Base strategy class.

A strategy consumes bar data and emits trading signals.
Strategies are stateful (they may track indicators across bars) and
deterministic (same input -> same output).
"""

from __future__ import annotations

import abc
from collections.abc import Iterable
from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Bar, Signal


class Strategy(abc.ABC):
    """Abstract base strategy."""

    name: str = "base"
    description: str = ""
    version: str = "0.1.0"

    def __init__(self, **params: Any) -> None:
        self.params = params
        self.strategy_id = f"{self.__class__.__name__}_{self.version}"

    @abc.abstractmethod
    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        """Process the latest bar(s) and return signals to act on.

        bars_by_symbol: {symbol: DataFrame of OHLCV bars up to current_time}
        current_time: timestamp of the bar(s) just received

        Returns a list of signals (one per symbol, max).
        """

    def warmup_period(self) -> int:
        """Number of bars required before the strategy produces valid signals.

        Override in subclass. Used by backtest engine to skip warmup.
        """
        return 0

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.params})"


def default_signal(symbol: str, dt: datetime, side: Side,
                   strength: float = 1.0, confidence: float = 1.0,
                   strategy_id: str = "") -> Signal:
    """Build a Signal with sensible defaults."""
    return Signal(
        symbol=symbol, datetime=dt, side=side,
        strength=strength, confidence=confidence,
        strategy_id=strategy_id,
    )
