"""事件驱动回测引擎 (v2, 微观结构保真).

A 股保真特性:
1. 涨跌停拒单: 涨停不能买, 跌停不能卖
2. 集合竞价: 9:25 撮合, 开盘价 != 昨收
3. T+1 严格: 当日买入次日才能卖
4. 停牌跳过: 停牌日不成交
5. 冲击成本: 大单有市场冲击
6. 最低佣金: 5 元/笔
7. 板块差异: 主板 ±10%, 创业板/科创板 ±20%, 北交所 ±30%, ST ±5%

信号 -> 目标仓位 -> 增量订单 -> 风控 -> 执行 (涨跌停/停牌/T+1 检查) -> 成交
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any

import pandas as pd
from loguru import logger

from quant_fund.backtest.metrics import compute_all
from quant_fund.backtest.microstructure.open_auction import AuctionResult, compute_open_auction
from quant_fund.backtest.microstructure.slippage import commission_cny, square_root_slippage_bps
from quant_fund.backtest.microstructure.suspension import SuspensionCalendar, SuspensionEvent
from quant_fund.core.board import Board, LimitRule, classify_board, compute_limit_rule
from quant_fund.core.enums import OrderType, Side
from quant_fund.core.types import Bar, Fill, Order, Signal
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.portfolio.sizing import Sizer
from quant_fund.risk.engine import RiskEngine
from quant_fund.risk.kill_switch import KillSwitch
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.base import Strategy
from quant_fund.utils.misc import generate_client_order_id


@dataclass(slots=True)
class BacktestResult:
    config: dict[str, Any]
    metrics: dict[str, Any]
    equity_curve: pd.DataFrame
    fills: list[Fill] = field(default_factory=list)
    orders: list[Order] = field(default_factory=list)
    daily_returns: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    rejections: dict[str, int] = field(default_factory=dict)
    limit_lock_skips: int = 0
    suspension_skips: int = 0
    t1_blocks: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "config": self.config, "metrics": self.metrics,
            "n_fills": len(self.fills), "n_orders": len(self.orders),
            "rejections": self.rejections,
            "limit_lock_skips": self.limit_lock_skips,
            "suspension_skips": self.suspension_skips,
            "t1_blocks": self.t1_blocks,
        }


@dataclass(slots=True)
class BacktestConfig:
    """回测配置 (可序列化, 易于多场景测试)."""

    initial_capital: float = 1_000_000.0
    commission_rate: float = 0.00025
    commission_min: float = 5.0
    stamp_tax_rate: float = 0.0005
    transfer_fee_rate: float = 0.00001
    slippage_alpha: float = 0.6
    slippage_spread_bps: float = 5.0
    daily_volatility_default: float = 0.02
    t_plus_one: bool = True
    lot_size: int = 100
    target_vol: float | None = 0.10
    position_sizing: str = "weight"  # "weight" | "vol_target" | "fixed_fraction"
    max_position_pct: float = 0.10
    close_on_no_signal: bool = True
    enable_kill_switch: bool = False
    execution_delay_bars: int = 1
    max_order_value_cny: float = 0.0  # 0 = use max_position_pct * equity
    enforce_limit_lock: bool = True
    enforce_suspension: bool = True
    enforce_t_plus_one: bool = True
    enforce_min_commission: bool = True


class BacktestEngine:
    """事件驱动回测引擎 (v2, 微观结构保真)."""

    def __init__(self, config: BacktestConfig | None = None,
                 risk_limits: RiskLimits | None = None,
                 kill_switch: KillSwitch | None = None,
                 suspension_calendar: SuspensionCalendar | None = None) -> None:
        self.config = config or BacktestConfig()
        self.risk_limits = risk_limits or RiskLimits(
            max_position_pct=self.config.max_position_pct,
            max_order_value_cny=(
                self.config.max_order_value_cny
                or self.config.initial_capital * self.config.max_position_pct
            ),
            max_total_leverage=1.0,
        )
        if kill_switch is None:
            self.kill_switch = KillSwitch(enabled=self.config.enable_kill_switch)
        else:
            self.kill_switch = kill_switch
            self.kill_switch.enabled = self.config.enable_kill_switch
        self.suspension_calendar = suspension_calendar or SuspensionCalendar()
        self.portfolio: Portfolio | None = None
        self.broker: PaperBroker | None = None
        self.risk_engine: RiskEngine | None = None
        self._pending_orders: list[Order] = []
        self._t1_buys: dict[str, datetime] = {}  # symbol -> 买入日期
        self.rejections: dict[str, int] = defaultdict(int)
        self.limit_lock_skips = 0
        self.suspension_skips = 0
        self.t1_blocks = 0

    def run(self, strategy: Strategy, bars: list[Bar]) -> BacktestResult:
        if not bars:
            return BacktestResult(
                config={}, metrics={}, equity_curve=pd.DataFrame(),
            )
        bars_by_symbol: dict[str, list[Bar]] = {}
        for b in bars:
            bars_by_symbol.setdefault(b.symbol, []).append(b)
        for sym in bars_by_symbol:
            bars_by_symbol[sym].sort(key=lambda x: x.datetime)

        # 推断停牌 (从 bar gap)
        self._infer_suspensions(bars_by_symbol)

        self.portfolio = Portfolio(initial_cash=self.config.initial_capital)
        self.broker = PaperBroker(
            portfolio=self.portfolio,
            commission_rate=self.config.commission_rate,
            commission_min=self.config.commission_min,
            stamp_tax_rate=self.config.stamp_tax_rate,
            t_plus_one=False,  # 引擎自己处理 T+1
            lot_size=self.config.lot_size,
        )
        self.risk_engine = RiskEngine(
            limits=self.risk_limits, kill_switch=self.kill_switch,
            peak_equity=self.config.initial_capital,
        )
        self._t1_buys = {}

        all_dates = sorted({b.datetime for b in bars})
        warmup = strategy.warmup_period()
        all_orders: list[Order] = []
        all_fills: list[Fill] = []
        prev_close_by_symbol: dict[str, float] = {}

        # 计算每个 symbol 的日均成交额 (用于冲击成本)
        avg_volume_by_symbol = self._compute_avg_volume(bars_by_symbol)

        # 初始快照
        self.portfolio.snapshot(all_dates[0])

        for i, dt in enumerate(all_dates):
            if self.kill_switch.is_engaged:
                logger.warning("kill switch engaged, stopping backtest")
                break

            today_bars = {b.symbol: b for b in bars if b.datetime == dt}
            if not today_bars:
                continue

            prices = {sym: b.close for sym, b in today_bars.items()}
            self.portfolio.update_market_prices(prices)
            equity = float(self.portfolio.equity())
            self.risk_engine.on_equity_update(equity)
            self.portfolio.snapshot(dt)

            history = self._build_history(bars_by_symbol, dt)

            if all(len(h) < warmup for h in history.values()):
                # 更新前收价
                for sym, b in today_bars.items():
                    prev_close_by_symbol[sym] = b.close
                continue

            signals = strategy.on_bars(history, dt)
            signal_by_symbol: dict[str, Signal] = {s.symbol: s for s in signals}
            target_positions: dict[str, tuple[Side, float, str]] = {}
            for s in signals:
                target_positions[s.symbol] = (
                    s.side, s.strength, s.strategy_id or "signal",
                )
            if self.config.close_on_no_signal:
                for sym, pos in self.portfolio.positions.items():
                    if pos.quantity != 0 and sym not in target_positions:
                        target_positions[sym] = (
                            Side.SELL if pos.quantity > 0 else Side.BUY,
                            0.0, "exit",
                        )

            # 生成订单
            for sym, (side, weight, strat_id) in target_positions.items():
                if sym not in history:
                    continue
                order = self._target_to_order(
                    symbol=sym, side=side, weight=weight,
                    strategy_id=strat_id, dt=dt, history=history,
                )
                if order is not None:
                    self._pending_orders.append(order)

            # 在 next bar 的开盘价成交 (用 next bar 的 open 作为成交价基准)
            if i + self.config.execution_delay_bars < len(all_dates):
                next_dt = all_dates[i + self.config.execution_delay_bars]
                next_bars = {b.symbol: b for b in bars if b.datetime == next_dt}
                orders_to_process = self._pending_orders
                self._pending_orders = []
                for order in orders_to_process:
                    fill = self._process_pending_order(
                        order=order, signal_dt=dt, fill_dt=next_dt,
                        today_bars=today_bars, next_bars=next_bars,
                        prev_close_by_symbol=prev_close_by_symbol,
                        avg_volume_by_symbol=avg_volume_by_symbol,
                    )
                    all_orders.append(order)
                    if fill is not None:
                        all_fills.append(fill)

            # 更新前收价
            for sym, b in today_bars.items():
                prev_close_by_symbol[sym] = b.close

        # 结果
        equity_df = self.portfolio.equity_series()
        if equity_df.empty:
            daily_returns = pd.Series(dtype=float)
        else:
            daily_returns = equity_df["equity"].pct_change().fillna(0)
        metrics = compute_all(equity_df["equity"], daily_returns)

        return BacktestResult(
            config={
                "initial_capital": self.config.initial_capital,
                "commission_rate": self.config.commission_rate,
                "commission_min": self.config.commission_min,
                "stamp_tax_rate": self.config.stamp_tax_rate,
                "slippage_alpha": self.config.slippage_alpha,
                "lot_size": self.config.lot_size,
                "target_vol": self.config.target_vol,
                "position_sizing": self.config.position_sizing,
                "max_position_pct": self.config.max_position_pct,
                "strategy": strategy.name,
                "strategy_params": strategy.params,
                "n_bars": len(bars),
                "n_symbols": len(bars_by_symbol),
                "enforce_limit_lock": self.config.enforce_limit_lock,
                "enforce_suspension": self.config.enforce_suspension,
                "enforce_t_plus_one": self.config.enforce_t_plus_one,
            },
            metrics=metrics,
            equity_curve=equity_df,
            fills=all_fills,
            orders=all_orders,
            daily_returns=daily_returns,
            rejections=dict(self.rejections),
            limit_lock_skips=self.limit_lock_skips,
            suspension_skips=self.suspension_skips,
            t1_blocks=self.t1_blocks,
        )

    def _infer_suspensions(
        self, bars_by_symbol: dict[str, list[Bar]]
    ) -> None:
        """从 bar gap 推断停牌."""
        all_dates = sorted({b.datetime for b in sum(bars_by_symbol.values(), [])})
        new_events = self.suspension_calendar.fill_missing_dates(
            bars_by_symbol.keys(), all_dates, {sym: pd.DataFrame({"datetime": [b.datetime for b in bs]}) for sym, bs in bars_by_symbol.items()},
        )
        self.suspension_calendar.add_batch(new_events)

    def _compute_avg_volume(
        self, bars_by_symbol: dict[str, list[Bar]]
    ) -> dict[str, float]:
        """计算每个 symbol 的日均成交量 (用于冲击成本)."""
        avg_vol: dict[str, float] = {}
        for sym, sym_bars in bars_by_symbol.items():
            if sym_bars:
                avg_vol[sym] = sum(b.volume for b in sym_bars) / len(sym_bars)
        return avg_vol

    def _build_history(self, bars_by_symbol: dict[str, list[Bar]],
                       current_dt: datetime) -> dict[str, pd.DataFrame]:
        out: dict[str, pd.DataFrame] = {}
        for sym, sym_bars in bars_by_symbol.items():
            relevant = [b for b in sym_bars if b.datetime <= current_dt]
            if not relevant:
                continue
            data = {
                "datetime": [b.datetime for b in relevant],
                "open": [b.open for b in relevant],
                "high": [b.high for b in relevant],
                "low": [b.low for b in relevant],
                "close": [b.close for b in relevant],
                "volume": [b.volume for b in relevant],
            }
            out[sym] = pd.DataFrame(data).set_index("datetime")
        return out

    def _target_to_order(self, symbol: str, side: Side, weight: float,
                          strategy_id: str, dt: datetime,
                          history: dict[str, pd.DataFrame]) -> Order | None:
        df = history[symbol]
        if df.empty:
            return None
        last_close = float(df["close"].iloc[-1])
        if last_close <= 0:
            return None
        equity = float(self.portfolio.equity()) if self.portfolio else 0
        if equity <= 0:
            return None

        abs_weight = abs(weight)
        # abs_weight (0-1) 是信号强度, 直接乘以 equity 得到目标金额
        # 然后 cap 在 max_position_pct * equity
        # 这才是正确的语义: 信号决定规模, max_position_pct 是上限
        target_notional = min(
            abs_weight * equity,
            self.config.max_position_pct * equity,
        )
        if side == Side.SELL:
            signed_target = -target_notional / last_close
        else:
            signed_target = target_notional / last_close

        current_qty = self.portfolio.position(symbol).quantity
        delta = signed_target - current_qty
        if weight == 0.0 and current_qty != 0:
            delta = -current_qty

        if abs(delta) < 1e-6:
            return None
        # 用整百对齐
        delta_shares = int(abs(delta) // self.config.lot_size) * self.config.lot_size
        if delta_shares <= 0:
            return None
        order_side = Side.BUY if delta > 0 else Side.SELL

        return Order(
            client_order_id=generate_client_order_id(),
            symbol=symbol, side=order_side,
            order_type=OrderType.MARKET, quantity=delta_shares,
            strategy_id=strategy_id, created_at=dt,
        )

    def _process_pending_order(
        self, order: Order, signal_dt: datetime, fill_dt: datetime,
        today_bars: dict[str, Bar], next_bars: dict[str, Bar],
        prev_close_by_symbol: dict[str, float],
        avg_volume_by_symbol: dict[str, float],
    ) -> Fill | None:
        """处理一个 pending order, 返回 Fill (或 None)."""
        if order.symbol not in next_bars:
            return None
        next_bar = next_bars[order.symbol]
        prev_close = prev_close_by_symbol.get(order.symbol, next_bar.open)

        # 1. 停牌检查
        if self.config.enforce_suspension:
            if self.suspension_calendar.is_suspended(order.symbol, fill_dt):
                self.suspension_skips += 1
                self.rejections["suspended"] += 1
                return None

        # 2. T+1 检查 (卖单)
        if (self.config.enforce_t_plus_one and self.config.t_plus_one
                and order.side == Side.SELL):
            last_buy = self._t1_buys.get(order.symbol)
            if last_buy and last_buy.date() == fill_dt.date():
                self.t1_blocks += 1
                self.rejections["t1"] += 1
                return None

        # 3. 涨跌停检查
        board = classify_board(order.symbol)
        limit_rule = compute_limit_rule(prev_close, board)
        # 用今天的 bar 来判断是否触板
        if self.config.enforce_limit_lock:
            if order.side == Side.BUY and limit_rule.is_at_upper(next_bar.high):
                self.limit_lock_skips += 1
                self.rejections["limit_up_buy"] += 1
                return None
            if order.side == Side.SELL and limit_rule.is_at_lower(next_bar.low):
                self.limit_lock_skips += 1
                self.rejections["limit_down_sell"] += 1
                return None

        # 4. 计算成交价 = 下一根 bar 的 open + 滑点
        # 集合竞价: 我们使用 next_bar.open (akshare 等数据源已经包含)
        base_price = next_bar.open
        if base_price <= 0:
            return None

        # 5. 滑点
        avg_vol = avg_volume_by_symbol.get(order.symbol, order.quantity)
        slip_bps = square_root_slippage_bps(
            order_quantity=order.quantity,
            daily_volume=avg_vol,
            daily_volatility=self.config.daily_volatility_default,
            alpha=self.config.slippage_alpha,
            spread_bps=self.config.slippage_spread_bps,
            side=order.side.value,
        )
        if order.side == Side.BUY:
            fill_price = base_price * (1 + abs(slip_bps) / 10000)
        else:
            fill_price = base_price * (1 - abs(slip_bps) / 10000)

        # 6. 重新检查: 成交价不能超过涨跌停
        if self.config.enforce_limit_lock:
            if order.side == Side.BUY and fill_price > limit_rule.upper_limit:
                fill_price = limit_rule.upper_limit
            if order.side == Side.SELL and fill_price < limit_rule.lower_limit:
                fill_price = limit_rule.lower_limit

        # 7. 风控检查
        # 修复缺陷 #5: 把已计算的 fill_price 作为 price_hint 传入,
        # 让 RiskLimits 能准确估算 market order 的 notional, 防止
        # 绕过 max_order_value_cny 检查. fill_price 已含滑点和涨跌停 clamp.
        allowed, _ = self.risk_engine.check_order(
            order, self.portfolio,
            day_pnl_pct=self._daily_pnl_pct(),
            price_hint=float(fill_price),
        )
        if not allowed:
            self.rejections["risk"] += 1
            return None

        # 8. 计算费用
        if self.config.enforce_min_commission:
            fee_cny = commission_cny(
                price=fill_price,
                quantity=order.quantity,
                rate=self.config.commission_rate,
                min_fee=self.config.commission_min,
                transfer_fee_rate=self.config.transfer_fee_rate,
                stamp_tax_rate=self.config.stamp_tax_rate,
                side=order.side.value,
            )
        else:
            notional = fill_price * order.quantity
            fee_cny = notional * self.config.commission_rate
            if order.side == Side.SELL:
                fee_cny += notional * self.config.stamp_tax_rate

        # 9. 构造 Fill
        fill = Fill(
            order_client_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=float(order.quantity),
            price=float(fill_price),
            commission=fee_cny,
            timestamp=fill_dt,
            broker_order_id="BACKTEST",
            slippage_bps=slip_bps if order.side == Side.BUY else -slip_bps,
        )

        # 10. 应用 Fill 到 portfolio
        self.portfolio.apply_fill(fill)
        order.filled_quantity = order.quantity
        order.avg_fill_price = fill_price
        order.filled_at = fill_dt
        order.status = "FILLED"

        # 11. 记录 T+1
        if order.side == Side.BUY:
            self._t1_buys[order.symbol] = fill_dt

        return fill

    def _daily_pnl_pct(self) -> float:
        if not self.portfolio or len(self.portfolio.equity_history) < 2:
            return 0.0
        history = self.portfolio.equity_history
        today_eq = history[-1]["equity"] if history else 0
        if len(history) < 2:
            return 0.0
        yest_eq = history[-2]["equity"]
        if yest_eq <= 0:
            return 0.0
        return (today_eq - yest_eq) / yest_eq
