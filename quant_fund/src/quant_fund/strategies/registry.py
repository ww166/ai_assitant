"""策略注册表."""

from __future__ import annotations

from typing import Any

from quant_fund.strategies.base import Strategy


class StrategyRegistry:
    _registry: dict[str, type[Strategy]] = {}

    @classmethod
    def register(cls, name: str, strategy_cls: type[Strategy]) -> None:
        cls._registry[name] = strategy_cls

    @classmethod
    def create(cls, name: str, **params: Any) -> Strategy:
        if name not in cls._registry:
            raise KeyError(
                f"unknown strategy '{name}'. Available: {list(cls._registry)}"
            )
        return cls._registry[name](**params)

    @classmethod
    def list_strategies(cls) -> list[str]:
        return sorted(cls._registry)

    @classmethod
    def reset(cls) -> None:
        cls._registry.clear()


def register_default_strategies() -> None:
    from quant_fund.strategies.trend_following import TrendFollowingStrategy
    from quant_fund.strategies.mean_reversion import MeanReversionStrategy
    from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
    from quant_fund.strategies.pairs_trading import PairsTradingStrategy
    from quant_fund.strategies.factor_model import FactorModelStrategy

    StrategyRegistry.register("trend_following", TrendFollowingStrategy)
    StrategyRegistry.register("mean_reversion", MeanReversionStrategy)
    StrategyRegistry.register("momentum", CrossSectionalMomentumStrategy)
    StrategyRegistry.register("pairs_trading", PairsTradingStrategy)
    StrategyRegistry.register("factor_model", FactorModelStrategy)


def register_china_specific() -> None:
    from quant_fund.strategies.china_specific.longhubang_follow import (
        LonghubangFollowStrategyLITE,
    )
    from quant_fund.strategies.china_specific.northbound_follow import (
        NorthboundFlowStrategyLITE,
    )
    from quant_fund.strategies.china_specific.limit_up_follow import (
        LimitUpFollowStrategy,
    )
    from quant_fund.strategies.china_specific.earnings_drive import (
        EarningsDriveStrategy,
    )

    StrategyRegistry.register("longhubang_follow", LonghubangFollowStrategyLITE)
    StrategyRegistry.register("northbound_flow", NorthboundFlowStrategyLITE)
    StrategyRegistry.register("limit_up_follow", LimitUpFollowStrategy)
    StrategyRegistry.register("earnings_drive", EarningsDriveStrategy)


register_default_strategies()
register_china_specific()
