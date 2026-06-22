"""Signal registry - pluggable signal factory."""

from __future__ import annotations

from typing import Any

from quant_fund.signals.base import Signal


class SignalRegistry:
    """Registry of available signals by name."""

    _registry: dict[str, type[Signal]] = {}

    @classmethod
    def register(cls, name: str, signal_cls: type[Signal]) -> None:
        cls._registry[name] = signal_cls

    @classmethod
    def create(cls, name: str, **params: Any) -> Signal:
        if name not in cls._registry:
            raise KeyError(
                f"unknown signal '{name}'. Available: {list(cls._registry)}"
            )
        return cls._registry[name](**params)

    @classmethod
    def list_signals(cls) -> list[str]:
        return sorted(cls._registry)

    @classmethod
    def reset(cls) -> None:
        cls._registry.clear()


def register_default_signals() -> None:
    """Register the built-in technical signals."""
    from quant_fund.signals.technical import (
        ATRBreakoutSignal, BollingerBandSignal, MACDSignal,
        MovingAverageCrossSignal, MomentumSignal, RSISignal, ZScoreSignal,
    )
    SignalRegistry.register("ma_cross", MovingAverageCrossSignal)
    SignalRegistry.register("rsi", RSISignal)
    SignalRegistry.register("macd", MACDSignal)
    SignalRegistry.register("bollinger", BollingerBandSignal)
    SignalRegistry.register("atr_breakout", ATRBreakoutSignal)
    SignalRegistry.register("momentum", MomentumSignal)
    SignalRegistry.register("zscore", ZScoreSignal)
