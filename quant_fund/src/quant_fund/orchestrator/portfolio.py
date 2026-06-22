"""目标组合构造.

输入: 合并后的 signal 列表 + 现有持仓 + 现金.
输出: 目标组合 (symbol -> weight) + 订单.

约束:
- 单只最大权重 (default 10%)
- 总持仓 ≤ max_position_pct (default 95%)
- T+1: 当日买入次日才能卖
- 现金不足时, 按比例缩放
- 黑名单: 不开新仓
- 涨跌停: 过滤
- ST: 减半
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from quant_fund.core.enums import Side
from quant_fund.core.types import Order, OrderType, Signal, TimeInForce
from quant_fund.utils.logging import get_logger

logger = get_logger("orchestrator.portfolio")


@dataclass(slots=True)
class TargetPosition:
    """目标持仓单元."""

    symbol: str
    weight: float  # 0-1, 负数代表做空 (A 股不允许, 仅留接口)
    side: Side
    notional: float = 0.0  # 期望金额 (CNY)
    strategy_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol, "weight": self.weight, "side": self.side.value,
            "notional": self.notional, "strategy_id": self.strategy_id,
        }


@dataclass(slots=True)
class TargetPortfolio:
    """目标组合."""

    positions: list[TargetPosition] = field(default_factory=list)
    cash_weight: float = 1.0  # 现金占比
    asof: str = ""  # ISO datetime
    notes: str = ""

    @property
    def total_weight(self) -> float:
        return sum(abs(p.weight) for p in self.positions)

    def to_dict(self) -> dict[str, Any]:
        return {
            "asof": self.asof,
            "cash_weight": self.cash_weight,
            "total_weight": self.total_weight,
            "n_positions": len(self.positions),
            "positions": [p.to_dict() for p in self.positions],
            "notes": self.notes,
        }

    def symbols(self) -> set[str]:
        return {p.symbol for p in self.positions}


class PortfolioConstructor:
    """把 signal 列表转成目标组合.

    简单规则:
    - 按 signal.strength 加权求和, 得到 raw weight
    - clip 到 [-max_single_weight, +max_single_weight]
    - normalize 使 |sum| ≤ max_position_pct
    - 现金 = 1 - sum(weight)
    """

    def __init__(self, max_single_weight: float = 0.10,
                 max_position_pct: float = 0.95,
                 min_signal_strength: float = 0.05,
                 long_only: bool = True) -> None:
        self.max_single_weight = max_single_weight
        self.max_position_pct = max_position_pct
        self.min_signal_strength = min_signal_strength
        self.long_only = long_only

    def construct(self, signals: list[Signal], total_equity: float,
                  blacklist: set[str] | None = None,
                  existing_holdings: set[str] | None = None,
                  asof: datetime | None = None,
                  min_lot_size: dict[str, int] | None = None
                  ) -> TargetPortfolio:
        """构造目标组合.

        signals: 合并后的 signal 列表
        total_equity: 组合总权益
        blacklist: 不可开新仓的 symbol 集合
        existing_holdings: 当前持仓的 symbol 集合 (T+1 约束)
        min_lot_size: 各 symbol 最小买入单位 (默认 100)
        """
        blacklist = blacklist or set()
        existing_holdings = existing_holdings or set()
        min_lot_size = min_lot_size or {}
        asof = asof or datetime.now()

        # Step 1: 收集 raw weight (按 symbol 聚合)
        raw: dict[str, dict[str, Any]] = {}
        for sig in signals:
            if abs(sig.strength) < self.min_signal_strength:
                continue
            if sig.symbol not in raw:
                raw[sig.symbol] = {
                    "strength": 0.0, "side": sig.side, "strategies": [],
                }
            raw[sig.symbol]["strength"] += sig.strength
            raw[sig.symbol]["strategies"].append(sig.strategy_id or "")
            # 多数决定 side
            if sig.strength > 0:
                raw[sig.symbol]["side"] = sig.side

        # Step 2: clip 到单只最大权重
        clipped: list[TargetPosition] = []
        for sym, info in raw.items():
            w = info["strength"]
            if self.long_only and w < 0:
                # A 股不允许做空 -> 反向理解为减仓信号 (转为 0)
                # 但保留原有持仓可以卖出, 这里不新增
                continue
            w = max(-self.max_single_weight, min(self.max_single_weight, w))
            if abs(w) < self.min_signal_strength:
                continue
            side = info["side"]
            # 黑名单: 不开新仓
            if sym in blacklist and sym not in existing_holdings:
                continue
            clipped.append(TargetPosition(
                symbol=sym, weight=w, side=side,
                strategy_id="+".join(s for s in info["strategies"] if s),
                notional=abs(w) * total_equity,
            ))

        # Step 3: normalize 总权重 ≤ max_position_pct
        total_w = sum(abs(p.weight) for p in clipped)
        if total_w > self.max_position_pct:
            scale = self.max_position_pct / total_w
            for p in clipped:
                p.weight *= scale
                p.notional *= scale
            total_w = self.max_position_pct

        cash_w = max(0.0, 1.0 - total_w)

        portfolio = TargetPortfolio(
            positions=clipped, cash_weight=cash_w,
            asof=asof.isoformat(),
            notes=f"signals={len(signals)}, kept={len(clipped)}",
        )
        logger.info(
            f"target portfolio: {len(clipped)} positions, "
            f"total_weight={total_w:.2%}, cash={cash_w:.2%}"
        )
        return portfolio


class OrderTranslator:
    """目标组合 → 订单.

    考虑:
    - 当前持仓 (从 input 传入)
    - T+1 限制: 当日买入次日才能卖
    - 最小 100 股 (A 股)
    - 涨跌停过滤 (调用方负责)
    - 黑名单: 只减不加
    """

    def __init__(self, lot_size_default: int = 100,
                 min_trade_notional: float = 1000.0,
                 buffer_pct: float = 0.005) -> None:
        self.lot_size_default = lot_size_default
        self.min_trade_notional = min_trade_notional
        self.buffer_pct = buffer_pct  # 5 bps buffer 避免来回打

    def translate(self, target: TargetPortfolio,
                   current_positions: dict[str, float],
                   current_prices: dict[str, float],
                   last_buy_dates: dict[str, datetime] | None = None,
                   asof: datetime | None = None,
                   blacklist: set[str] | None = None
                   ) -> list[Order]:
        """生成订单.

        current_positions: {symbol: quantity} 当前持仓
        current_prices: {symbol: last_price} 当前价
        last_buy_dates: {symbol: buy_date} T+1 检查
        blacklist: 只平仓不开仓
        """
        blacklist = blacklist or set()
        last_buy_dates = last_buy_dates or {}
        asof = asof or datetime.now()
        orders: list[Order] = []

        target_map = {p.symbol: p for p in target.positions}

        all_symbols = set(current_positions) | set(target_map)
        for sym in sorted(all_symbols):
            cur_qty = current_positions.get(sym, 0.0)
            tgt = target_map.get(sym)
            tgt_weight = tgt.weight if tgt else 0.0
            cur_price = current_prices.get(sym, 0.0)
            if cur_price <= 0:
                logger.debug(f"skip {sym}: no price")
                continue

            # 计算目标数量
            tgt_notional = tgt.notional if tgt else 0.0
            tgt_qty = tgt_notional / cur_price
            # 取整到 100
            lot = self.lot_size_default
            tgt_qty = math.floor(tgt_qty / lot) * lot

            diff = tgt_qty - cur_qty
            # buffer 容忍, 避免抖动
            if abs(diff) * cur_price < self.min_trade_notional:
                continue
            if tgt_qty > 0 and cur_qty == 0 and abs(diff) < lot:
                continue

            if diff > 0:
                # 买入
                if sym in blacklist:
                    # 黑名单只平仓
                    continue
                if tgt is None:
                    continue
                order = Order(
                    client_order_id=f"ORC_{asof.strftime('%Y%m%d')}_{sym}_BUY",
                    symbol=sym,
                    side=Side.BUY,
                    order_type=OrderType.MARKET,
                    quantity=float(diff),
                    time_in_force=TimeInForce.DAY,
                    strategy_id=tgt.strategy_id,
                )
                orders.append(order)
            elif diff < 0:
                # 卖出
                sell_qty = min(abs(diff), cur_qty)
                if sell_qty < lot and cur_qty >= lot:
                    # 卖出不足 1 手, 但有持仓 -> 全卖
                    sell_qty = math.floor(cur_qty / lot) * lot
                if sell_qty < lot:
                    continue
                # T+1 检查
                last_buy = last_buy_dates.get(sym)
                if last_buy and last_buy.date() >= asof.date():
                    logger.debug(f"skip sell {sym}: T+1 restriction")
                    continue
                order = Order(
                    client_order_id=f"ORC_{asof.strftime('%Y%m%d')}_{sym}_SELL",
                    symbol=sym,
                    side=Side.SELL,
                    order_type=OrderType.MARKET,
                    quantity=float(sell_qty),
                    time_in_force=TimeInForce.DAY,
                    strategy_id="rebalance",
                )
                orders.append(order)
        orders.sort(key=lambda o: (o.side.value, o.symbol))
        return orders
