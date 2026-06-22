"""冲击成本与滑点模型。

A 股市场冲击成本主要来源:
1. 流动性成本: 大单需要等待撮合
2. 价差成本: 买一卖一价差
3. 冲击成本: 大单消耗盘口深度, 推动价格不利变动
4. 涨跌停口: 封板时无法成交

主流模型:
- Square-root model (Almgren-Chriss): Impact = α * σ * sqrt(Q / V)
- Linear model: Impact = β * (Q / V)
- Constant bps: 简单假设固定 bps
"""

from __future__ import annotations

import math


def constant_slippage_bps(
    side: str,
    base_bps: float = 5.0,
    random_bps: float = 0.0,
    seed: int | None = None,
) -> float:
    """常数滑点 (单位: bps).

    这是最简单模型, 也是当前 quant_fund 使用的模型.
    适用: 流动性好、订单小的场景.
    """
    import random
    rng = random.Random(seed)
    sign = 1.0 if side == "buy" else -1.0
    return sign * (base_bps + (rng.uniform(0, random_bps) if random_bps else 0))


def square_root_slippage_bps(
    order_quantity: float,
    daily_volume: float,
    daily_volatility: float = 0.02,
    alpha: float = 0.6,
    spread_bps: float = 5.0,
    side: str = "buy",
) -> float:
    """Square-root 冲击成本模型 (Almgren-Chriss 简化版).

    Impact (bps) = spread_bps/2 + alpha * sigma * sqrt(Q / ADV)

    Args:
        order_quantity: 订单数量 (股)
        daily_volume: 日均成交量 (股)
        daily_volatility: 日波动率 (默认 2%)
        alpha: 冲击系数 (默认 0.6, 经验值)
        spread_bps: 买卖价差 (bps, 默认 5)
        side: "buy" or "sell"

    Returns:
        滑点 (bps, 正数表示不利方向)
        对于买单: 正数 = 价格上移 (不利)
        对于卖单: 正数 = 价格下移 (不利)
    """
    if daily_volume <= 0:
        # 无量股票, 滑点无穷大
        return 1e6
    participation_rate = order_quantity / daily_volume
    if participation_rate <= 0:
        return 0.0
    impact_bps = spread_bps / 2 + alpha * daily_volatility * 10000 * math.sqrt(participation_rate)
    return abs(impact_bps)


def commission_cny(
    price: float,
    quantity: int,
    rate: float = 0.00025,        # 0.025% 双向 (券商默认)
    min_fee: float = 5.0,         # 最低 5 元
    transfer_fee_rate: float = 0.00001,  # 过户费 0.001% 双向
    stamp_tax_rate: float = 0.0005,    # 印花税 0.05% 仅卖出 (2023-08 后)
    side: str = "buy",
) -> float:
    """计算交易费用 (CNY).

    A 股费用结构 (2026 现状):
    - 佣金: 最高 0.025% (实际可谈), 最低 5 元
    - 过户费: 0.001% 双向
    - 印花税: 0.05% 仅卖出

    Args:
        price: 成交价格
        quantity: 成交数量
        rate: 佣金费率
        min_fee: 最低佣金
        transfer_fee_rate: 过户费费率
        stamp_tax_rate: 印花税费率
        side: "buy" or "sell"

    Returns:
        总费用 (CNY), >= 0
    """
    notional = price * quantity
    commission = max(notional * rate, min_fee)
    transfer_fee = notional * transfer_fee_rate
    stamp_tax = notional * stamp_tax_rate if side == "sell" else 0.0
    from decimal import Decimal as _D
    return _D(str(commission + transfer_fee + stamp_tax))


def total_cost_bps(
    price: float,
    quantity: int,
    daily_volume: float,
    side: str = "buy",
    daily_volatility: float = 0.02,
    commission_rate: float = 0.00025,
    commission_min: float = 5.0,
    slippage_alpha: float = 0.6,
    spread_bps: float = 5.0,
) -> float:
    """总成本 (滑点 + 佣金 + 印花税), 单位: bps.

    用于回测和实盘的成本估算.
    """
    slip = square_root_slippage_bps(
        quantity, daily_volume, daily_volatility,
        slippage_alpha, spread_bps, side,
    )
    fee_cny = commission_cny(
        price, quantity, commission_rate, commission_min,
        side=side,
    )
    fee_bps = float(fee_cny) / (price * quantity) * 10000 if quantity > 0 and price > 0 else 0
    return abs(slip) + fee_bps
