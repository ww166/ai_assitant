"""小资金适配 (5万元起, 工业级 A 股实盘标准).

为 5 万元资金量身定做:
- 单只最大 8% (4000 元) - 避免单只过重
- 持仓 5-8 只 - 分散风险
- 总仓位 40-60% - 留足现金应对极端行情
- 排除小盘股 - 5万 买 1000 股, 需要 0.5% 日均成交额 (= 200万 日均)
- 单笔最小 1000 元 - 避免 5元佣金浪费
- 单笔最大 8000 元 - 避免单只过重

为什么需要专门的适配:
- 50万 资金的策略在 5万 上跑会:
  1. 单只 10% = 5000 元 -> 很多股票买不到 1 手 (茅台 1 手 18万)
  2. 持仓 10+ 只 -> 5万 不够分散
  3. 流动性 -> 5万 占 1000 万 日均成交 = 0.05% 没问题, 占 100 万 = 5% 大单
  4. 佣金 5元保底 -> 5万 × 0.025% = 12.5, 但 1000 元单笔 × 0.025% = 0.25 -> 5元保底
  5. 印花税 0.05% -> 5万 25元, 1万 5元 (A 股印花税最低 1 元)

References:
- 雪球 / 同花顺 / 米筐 小资金策略库
- 行业经验: 5万以下 散户最优策略是"打新 + ETF + 蓝筹"
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from quant_fund.utils.logging import get_logger

logger = get_logger("risk.capital_adapter")


class CapitalTier(str, Enum):
    """资金档位."""

    TINY = "tiny"  # < 5万
    SMALL = "small"  # 5-20万
    MEDIUM = "medium"  # 20-100万
    LARGE = "large"  # 100万+


@dataclass(slots=True)
class CapitalProfile:
    """资金档位配置."""

    tier: CapitalTier
    total_capital: float
    max_single_weight: float
    max_position_pct: float  # 总仓位
    min_position_pct: float
    target_n_holdings: int
    min_n_holdings: int
    max_n_holdings: int
    min_trade_notional: float
    max_trade_notional: float
    min_daily_volume: float  # 最小日均成交额 (元)
    min_issue_market_cap: float  # 最小市值 (元)
    avoid_st: bool = True
    avoid_kechuang: bool = False  # 科创板 50万门槛
    avoid_chinext: bool = False  # 创业板无门槛
    require_liquidity_ratio: float = 0.005  # 持仓 ≤ 0.5% 日均成交


# 工业级 4 档配置
CAPITAL_PROFILES: dict[CapitalTier, CapitalProfile] = {
    CapitalTier.TINY: CapitalProfile(
        tier=CapitalTier.TINY, total_capital=0,
        max_single_weight=0.10, max_position_pct=0.50,
        min_position_pct=0.05, target_n_holdings=3, min_n_holdings=2,
        max_n_holdings=5, min_trade_notional=2000.0, max_trade_notional=8000.0,
        min_daily_volume=5e8, min_issue_market_cap=1e10,
        avoid_st=True, avoid_kechuang=True, avoid_chinext=False,
        require_liquidity_ratio=0.002,
    ),
    CapitalTier.SMALL: CapitalProfile(
        tier=CapitalTier.SMALL, total_capital=0,
        max_single_weight=0.08, max_position_pct=0.60,
        min_position_pct=0.05, target_n_holdings=5, min_n_holdings=3,
        max_n_holdings=8, min_trade_notional=1000.0, max_trade_notional=8000.0,
        min_daily_volume=3e8, min_issue_market_cap=5e9,
        avoid_st=True, avoid_kechuang=True, avoid_chinext=False,
        require_liquidity_ratio=0.005,
    ),
    CapitalTier.MEDIUM: CapitalProfile(
        tier=CapitalTier.MEDIUM, total_capital=0,
        max_single_weight=0.10, max_position_pct=0.80,
        min_position_pct=0.03, target_n_holdings=10, min_n_holdings=5,
        max_n_holdings=15, min_trade_notional=1000.0, max_trade_notional=20000.0,
        min_daily_volume=1e8, min_issue_market_cap=2e9,
        avoid_st=False, avoid_kechuang=True, avoid_chinext=False,
        require_liquidity_ratio=0.01,
    ),
    CapitalTier.LARGE: CapitalProfile(
        tier=CapitalTier.LARGE, total_capital=0,
        max_single_weight=0.15, max_position_pct=0.95,
        min_position_pct=0.02, target_n_holdings=20, min_n_holdings=10,
        max_n_holdings=30, min_trade_notional=1000.0, max_trade_notional=100000.0,
        min_daily_volume=5e7, min_issue_market_cap=1e9,
        avoid_st=False, avoid_kechuang=False, avoid_chinext=False,
        require_liquidity_ratio=0.02,
    ),
}


def classify_capital(total_capital: float) -> CapitalTier:
    """根据资金分类."""
    if total_capital < 50_000:
        return CapitalTier.TINY
    elif total_capital < 200_000:
        return CapitalTier.SMALL
    elif total_capital < 1_000_000:
        return CapitalTier.MEDIUM
    else:
        return CapitalTier.LARGE


def get_profile(total_capital: float) -> CapitalProfile:
    """获取指定资金的 profile."""
    tier = classify_capital(total_capital)
    profile = CAPITAL_PROFILES[tier]
    # 复制并设置资金
    import copy
    p = copy.deepcopy(profile)
    p.total_capital = total_capital
    return p


@dataclass(slots=True)
class SmallCapAdjustments:
    """小资金调整项."""

    profile: CapitalProfile
    # 推荐 trade plan
    recommended_holdings: int
    recommended_cash_pct: float
    recommended_max_order_value: float
    # 排除条件
    excluded_sectors: list[str] = field(default_factory=list)
    excluded_characteristics: list[str] = field(default_factory=list)
    # 调整后的策略参数
    strategy_params: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tier": self.profile.tier.value,
            "total_capital": self.profile.total_capital,
            "max_single_weight": self.profile.max_single_weight,
            "max_position_pct": self.profile.max_position_pct,
            "recommended_holdings": self.recommended_holdings,
            "recommended_cash_pct": self.recommended_cash_pct,
            "recommended_max_order_value": self.recommended_max_order_value,
            "excluded_characteristics": self.excluded_characteristics,
            "strategy_params": self.strategy_params,
            "notes": self.notes,
        }


def adjust_for_small_capital(total_capital: float = 50_000.0
                                ) -> SmallCapAdjustments:
    """为小资金量身调整 (核心入口).

    默认 5 万元.
    """
    p = get_profile(total_capital)
    adj = SmallCapAdjustments(
        profile=p,
        recommended_holdings=p.target_n_holdings,
        recommended_cash_pct=1.0 - p.max_position_pct,
        recommended_max_order_value=p.max_trade_notional,
    )

    if p.tier in (CapitalTier.TINY, CapitalTier.SMALL):
        # 小资金特殊处理
        adj.excluded_characteristics = [
            "ST/*ST (流动性差, 涨跌停±5%, 5万 难以快速清仓)",
            "北交所 (30% 涨跌幅, 流动性差)",
            "科创板 (50万 资金门槛, 不能买)",
            "小盘股 (日均成交额 < 3亿, 大单冲击)",
            "高 Beta 题材股 (波动率 > 5%/日)",
        ]
        adj.notes = [
            f"5万资金: 单只最大 {p.max_single_weight:.0%} = ¥{total_capital * p.max_single_weight:,.0f}",
            f"持仓 {p.target_n_holdings} 只, 留 {adj.recommended_cash_pct:.0%} 现金",
            f"单笔最大 ¥{p.max_trade_notional:,.0f}, 最小 ¥{p.min_trade_notional:,.0f} (避免 5元佣金浪费)",
            "排除 ST/北交所/科创板/小盘股",
            "推荐标的: 沪深 300 + 大盘蓝筹 + 流动性好的 ETF",
        ]
        # 策略参数调整 (更保守)
        adj.strategy_params = {
            "min_signal_strength": 0.15,  # 弱信号不开仓
            "max_position_pct": p.max_position_pct,
            "max_single_weight": p.max_single_weight,
            "n_holdings": p.target_n_holdings,
            "rebalance_freq_days": 5,  # 每周 rebalance
            "use_twap": True,  # TWAP 拆单
            "twap_min_slices": 2,  # 至少拆 2 笔
            "use_limit_orders": True,  # 限价单
        }
    else:
        # 中大资金 - 标准配置
        adj.excluded_characteristics = [
            "ST/*ST (专业户做, 我们不参与)",
        ]
        adj.notes = [
            f"{total_capital:,.0f} 元: 单只最大 {p.max_single_weight:.0%}",
            f"持仓 {p.target_n_holdings} 只, 留 {adj.recommended_cash_pct:.0%} 现金",
            "标准配置, 所有策略可用",
        ]
        adj.strategy_params = {
            "min_signal_strength": 0.10,
            "max_position_pct": p.max_position_pct,
            "max_single_weight": p.max_single_weight,
            "n_holdings": p.target_n_holdings,
            "rebalance_freq_days": 5,
            "use_twap": False,
        }
    return adj


def filter_universe_for_capital(symbols: list[dict[str, Any]],
                                   profile: CapitalProfile) -> list[dict[str, Any]]:
    """根据 profile 过滤 universe.

    symbols: [{symbol, daily_volume, market_cap, is_st, board}, ...]
    """
    out: list[dict[str, Any]] = []
    for s in symbols:
        if profile.avoid_st and s.get("is_st"):
            continue
        if profile.avoid_kechuang and s.get("board") == "kechuang":
            continue
        if profile.avoid_chinext and s.get("board") == "chinext":
            continue
        if s.get("daily_volume", 0) < profile.min_daily_volume:
            continue
        if s.get("market_cap", 0) < profile.min_issue_market_cap:
            continue
        out.append(s)
    return out


def can_buy_qty(price: float, available_cash: float,
                  profile: CapitalProfile) -> tuple[int, str]:
    """决定可买数量.

    返回: (quantity, reason)
    quantity = 0 表示不能买
    """
    if price <= 0:
        return 0, "invalid_price"
    # 100 股起
    lot = 100
    max_qty_by_capital = int(available_cash * profile.max_single_weight / price // lot) * lot
    max_qty_by_notional = int(profile.max_trade_notional / price // lot) * lot
    max_qty = min(max_qty_by_capital, max_qty_by_notional)
    if max_qty < lot:
        return 0, "below_lot"
    # 最小单笔检查
    if max_qty * price < profile.min_trade_notional:
        return 0, "below_min_notional"
    return max_qty, "ok"
