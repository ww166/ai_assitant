"""Base Signal class.

All signals inherit from Signal and implement compute(series) -> Series.
The compute function takes a pandas Series of bar data and returns a
Series of values in [-1, 1].
"""

from __future__ import annotations

import abc
from typing import Any

import numpy as np
import pandas as pd


class Signal(abc.ABC):
    """Abstract base signal."""

    name: str = "base"
    description: str = ""

    def __init__(self, **params: Any) -> None:
        self.params = params

    @abc.abstractmethod
    def compute(self, df: pd.DataFrame) -> pd.Series:
        """Compute signal values from a DataFrame of OHLCV bars.

        df must contain: open, high, low, close, volume.
        Returns a Series of values in [-1, 1] (or raw values that will be
        normalized downstream).
        """

    def normalize(self, values: pd.Series, method: str = "tanh") -> pd.Series:
        """Normalize raw signal values into [-1, 1].

        method: "tanh" (smooth squashing), "clip" (hard clip to [-1, 1]),
        "rank" (cross-sectional rank, requires multi-symbol).
        """
        if method == "tanh":
            return np.tanh(values.fillna(0))
        if method == "clip":
            return values.clip(-1, 1).fillna(0)
        return values.fillna(0)

    def __call__(self, df: pd.DataFrame) -> pd.Series:
        """Convenience: compute and normalize."""
        raw = self.compute(df)
        if self.params.get("normalize", True):
            return self.normalize(raw, method=self.params.get("norm_method", "tanh"))
        return raw

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.params})"
