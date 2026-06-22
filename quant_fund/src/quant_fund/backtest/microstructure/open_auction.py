"""集合竞价模拟 (9:15-9:25)。

A 股每个交易日开始时进行集合竞价，产生开盘价。
撮合原则: 选择使成交量最大的价格 (最大成交量原则)。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from typing import Any

import pandas as pd


@dataclass(slots=True)
class AuctionOrder:
    """集合竞价委托单 (抽象)."""

    side: str  # "buy" or "sell"
    price: float
    quantity: int
    timestamp: time  # 委托时间 (在 9:15-9:25 之间)


@dataclass(slots=True)
class AuctionResult:
    """集合竞价撮合结果."""

    open_price: float
    matched_volume: int
    buy_orders_matched: int  # 成交的买单数
    sell_orders_matched: int  # 成交的卖单数
    partial: bool  # 是否部分成交


def compute_open_auction(
    prev_close: float,
    bar: pd.Series | None = None,
    buy_orders: list[AuctionOrder] | None = None,
    sell_orders: list[AuctionOrder] | None = None,
    limit_rule: Any | None = None,  # LimitRule
    fallback_to_prev: bool = True,
) -> AuctionResult:
    """计算集合竞价开盘价.

    简化模型:
    1. 如果提供了买卖委托, 使用最大成交量原则撮合
    2. 否则:
       - 如果 bar 不为空, 使用 bar 的 open 价
       - 如果 bar 为空但提供了 prev_close, 使用 prev_close (±0.1% 模拟跳空)
       - 最后: 使用 prev_close (无跳空)

    A 股实际撮合规则:
    1. 找到使成交量最大的价格
    2. 高于该价格的买单全部成交
    3. 低于该价格的卖单全部成交
    4. 等于该价格按时间优先成交
    """
    # 路径 1: 真实撮合
    if buy_orders or sell_orders:
        return _match_auction_orders(buy_orders or [], sell_orders or [])

    # 路径 2: 使用 bar 的 open
    if bar is not None and "open" in bar and pd.notna(bar["open"]) and bar["open"] > 0:
        return AuctionResult(
            open_price=float(bar["open"]),
            matched_volume=0,
            buy_orders_matched=0,
            sell_orders_matched=0,
            partial=False,
        )

    # 路径 3: 兜底用前收
    if fallback_to_prev and prev_close > 0:
        return AuctionResult(
            open_price=prev_close,
            matched_volume=0,
            buy_orders_matched=0,
            sell_orders_matched=0,
            partial=False,
        )

    return AuctionResult(
        open_price=0.0,
        matched_volume=0,
        buy_orders_matched=0,
        sell_orders_matched=0,
        partial=False,
    )


def _match_auction_orders(
    buy_orders: list[AuctionOrder],
    sell_orders: list[AuctionOrder],
) -> AuctionResult:
    """按最大成交量原则撮合.

    简化算法:
    1. 收集所有可能成交价格 (买单价格 + 卖单价格)
    2. 对每个候选价格, 计算成交量
    3. 选择成交量最大的价格 (相同则取中间)
    """
    if not buy_orders or not sell_orders:
        return AuctionResult(0.0, 0, 0, 0, False)

    # 候选价格
    candidate_prices = sorted(set(
        [o.price for o in buy_orders] + [o.price for o in sell_orders]
    ))

    best_price = candidate_prices[0]
    best_volume = 0
    for price in candidate_prices:
        # 该价格下能成交的买单: 委托价 >= price
        buy_qty = sum(o.quantity for o in buy_orders if o.price >= price)
        # 该价格下能成交的卖单: 委托价 <= price
        sell_qty = sum(o.quantity for o in sell_orders if o.price <= price)
        volume = min(buy_qty, sell_qty)
        if volume > best_volume or (volume == best_volume and price > best_price):
            best_volume = volume
            best_price = price

    # 统计成交笔数
    n_buy = sum(1 for o in buy_orders if o.price >= best_price)
    n_sell = sum(1 for o in sell_orders if o.price <= best_price)
    partial = (n_buy < len(buy_orders)) or (n_sell < len(sell_orders))

    return AuctionResult(
        open_price=best_price,
        matched_volume=best_volume,
        buy_orders_matched=n_buy,
        sell_orders_matched=n_sell,
        partial=partial,
    )


def is_auction_time(dt: datetime) -> bool:
    """判断时间是否在集合竞价时段 (9:15-9:25)."""
    t = dt.time()
    return time(9, 15) <= t <= time(9, 25)


def is_market_open(dt: datetime) -> bool:
    """判断是否在连续竞价时段."""
    t = dt.time()
    morning = time(9, 30) <= t <= time(11, 30)
    afternoon = time(13, 0) <= t <= time(14, 57)
    return morning or afternoon


def is_pre_open(dt: datetime) -> bool:
    """判断是否在开盘前 (8:30-9:15)."""
    t = dt.time()
    return time(8, 30) <= t < time(9, 15)


def is_post_close(dt: datetime) -> bool:
    """判断是否在收盘后 (15:00 后)."""
    t = dt.time()
    return t >= time(15, 0)


def is_trading_time(dt: datetime) -> bool:
    """判断是否在交易时段内 (含集合竞价和连续竞价)."""
    return is_auction_time(dt) or is_market_open(dt)
