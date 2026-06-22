"""市场状态检测.

输入: 指数 (默认沪深 300) 日线 OHLCV.
输出: Regime 分类 + 置信度.

指标:
- 趋势: 20/60/250 日均线位置, 趋势强度 (e.g. ADX)
- 动量: 过去 N 日收益率
- 波动率: ATR 或 历史波动率
- 宽度: 站上 20 日均线股票数比例
- 流动性: 成交额

Regime 分类:
- BULL: 强势上升, MA20 > MA60, 20 日动量 > 5%
- BEAR: 强势下降, MA20 < MA60, 20 日动量 < -5%
- SIDEWAYS: 震荡, 趋势弱, 动量弱
- CRASH: 急跌, 20 日动量 < -15% (新国九条: -10% 即警觉)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import numpy as np
import pandas as pd


class MarketRegime(str, Enum):
    BULL = "BULL"
    BEAR = "BEAR"
    SIDEWAYS = "SIDEWAYS"
    CRASH = "CRASH"


@dataclass(slots=True)
class RegimeState:
    """市场状态."""

    regime: MarketRegime
    confidence: float  # 0-1
    trend_strength: float  # ADX-like, 0-100
    momentum_20d: float  # 20 日动量
    volatility_20d: float  # 20 日年化波动率
    breadth: float  # 站上 20 日均线股票数比例 (0-1)
    timestamp: datetime

    def to_dict(self) -> dict[str, str | float]:
        return {
            "regime": self.regime.value,
            "confidence": self.confidence,
            "trend_strength": self.trend_strength,
            "momentum_20d": self.momentum_20d,
            "volatility_20d": self.volatility_20d,
            "breadth": self.breadth,
            "timestamp": self.timestamp.isoformat(),
        }


class RegimeDetector:
    """市场状态检测器.

    简化算法: 单一指数日线 → 趋势/动量/波动率 → 分类.
    """

    def __init__(self, ma_short: int = 20, ma_long: int = 60,
                 momentum_window: int = 20,
                 crash_threshold: float = -0.15,
                 bull_threshold: float = 0.05,
                 bear_threshold: float = -0.05) -> None:
        self.ma_short = ma_short
        self.ma_long = ma_long
        self.momentum_window = momentum_window
        self.crash_threshold = crash_threshold
        self.bull_threshold = bull_threshold
        self.bear_threshold = bear_threshold

    def detect(self, df: pd.DataFrame,
                breadth: float | None = None) -> RegimeState:
        """检测市场状态.

        df: 必须包含 close 列的指数日线.
        breadth: 可选, 站上 20 日均线股票数比例 (0-1).
        """
        if df is None or len(df) < self.ma_long:
            return RegimeState(
                regime=MarketRegime.SIDEWAYS, confidence=0.0,
                trend_strength=0.0, momentum_20d=0.0, volatility_20d=0.0,
                breadth=0.0, timestamp=datetime.now(),
            )
        close = df["close"].dropna()
        ts = close.index[-1]
        if hasattr(ts, "to_pydatetime"):
            ts = ts.to_pydatetime()

        # 均线
        ma_short = close.rolling(self.ma_short).mean().iloc[-1]
        ma_long = close.rolling(self.ma_long).mean().iloc[-1]
        ma_above = 1.0 if ma_short > ma_long else 0.0

        # 20 日动量
        if len(close) > self.momentum_window:
            ret_20d = (close.iloc[-1] / close.iloc[-(self.momentum_window + 1)] - 1)
        else:
            ret_20d = 0.0

        # 波动率
        returns = close.pct_change().dropna()
        vol_20d = (returns.tail(self.momentum_window).std() * np.sqrt(252)
                    if len(returns) > 5 else 0.0)

        # 趋势强度 (ADX 简化)
        trend_strength = self._simple_adx(close)

        # Regime 分类
        if ret_20d <= self.crash_threshold:
            regime = MarketRegime.CRASH
            confidence = min(1.0, abs(ret_20d) / 0.30)
        elif ma_above and ret_20d >= self.bull_threshold:
            regime = MarketRegime.BULL
            confidence = min(1.0, abs(ret_20d) / 0.15)
        elif (not ma_above) and ret_20d <= self.bear_threshold:
            regime = MarketRegime.BEAR
            confidence = min(1.0, abs(ret_20d) / 0.15)
        else:
            regime = MarketRegime.SIDEWAYS
            confidence = 0.5

        # 用 breadth 修正
        if breadth is not None:
            if regime == MarketRegime.BULL and breadth < 0.3:
                regime = MarketRegime.SIDEWAYS
                confidence = 0.6
            elif regime == MarketRegime.BEAR and breadth > 0.5:
                regime = MarketRegime.SIDEWAYS
                confidence = 0.6

        return RegimeState(
            regime=regime, confidence=confidence,
            trend_strength=trend_strength, momentum_20d=ret_20d,
            volatility_20d=vol_20d, breadth=breadth or 0.0,
            timestamp=ts,
        )

    @staticmethod
    def _simple_adx(close: pd.Series, period: int = 14) -> float:
        """简化 ADX: 趋势强度 0-100."""
        if len(close) < period + 1:
            return 0.0
        diff = close.diff().abs()
        # 用绝对值变化率作为代理
        atr = diff.rolling(period).mean()
        avg_price = close.rolling(period).mean()
        if avg_price.iloc[-1] <= 0:
            return 0.0
        return float(min(100.0, atr.iloc[-1] / avg_price.iloc[-1] * 1000))
