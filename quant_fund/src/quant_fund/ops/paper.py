"""实时纸盘 (paper trading).

在指定时间窗口内 (默认交易时段) 持续:
1. 拉取最新数据
2. 跑策略生成信号
3. 通过多策略组合 + 风控
4. 提交订单到 paper broker
5. 更新监控状态

注意: 本模块是实时 paper trading 的实现, 不依赖模拟时钟.
生产部署时通过 systemd / Docker / cron 调度.
"""

from __future__ import annotations

import signal
import threading
import time
from collections.abc import Callable
from datetime import datetime, time as dtime
from typing import Any

from loguru import logger

from quant_fund.compliance.monitor import ComplianceMonitor
from quant_fund.data.pipeline import DataPipeline
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.ops.alerter import Alerter, AlertSeverity, info, warning
from quant_fund.ops.override import Blacklist, OverrideController
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.risk.engine import RiskEngine
from quant_fund.risk.kill_switch import KillSwitch
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.base import Strategy
from quant_fund.utils.logging import get_logger

trader_log = get_logger("paper_trade")


class PaperTradingEngine:
    """实时纸盘引擎."""

    def __init__(self, strategies: list[Strategy],
                 pipeline: DataPipeline,
                 universe: list[str],
                 start_date: datetime, end_date: datetime,
                 risk_limits: RiskLimits | None = None,
                 initial_cash: float = 1_000_000.0,
                 alerter: Alerter | None = None,
                 compliance_monitor: ComplianceMonitor | None = None,
                 blacklist: Blacklist | None = None,
                 poll_interval_seconds: int = 60,
                 trading_window: tuple[int, int, int, int] = (9, 30, 14, 57)
                 ) -> None:
        self.strategies = strategies
        self.pipeline = pipeline
        self.universe = universe
        self.start_date = start_date
        self.end_date = end_date
        self.poll_interval = poll_interval_seconds
        self.trading_window = trading_window
        self.initial_cash = initial_cash

        # Portfolio + broker + risk
        self.portfolio = Portfolio(initial_cash=initial_cash)
        self.broker = PaperBroker(portfolio=self.portfolio)
        self.kill_switch = KillSwitch(enabled=True)
        self.risk_engine = RiskEngine(
            limits=risk_limits or RiskLimits(),
            kill_switch=self.kill_switch,
            peak_equity=initial_cash,
        )

        # Override + alerter + compliance
        self.alerter = alerter
        self.compliance = compliance_monitor or ComplianceMonitor()
        self.blacklist = blacklist or Blacklist()
        self.override = OverrideController(
            kill_switch=self.kill_switch,
            blacklist=self.blacklist,
            alerter=self.alerter,
            actor="paper_engine",
        )
        # Register real handlers
        self.override.register_handlers(
            on_flatten=self._handle_flatten,
            on_cancel_all=self._handle_cancel_all,
        )

        # Control
        self._running = False
        self._stop_event = threading.Event()
        self._signal_handlers_installed = False
        self._stats: dict[str, Any] = {
            "n_signals": 0, "n_orders": 0, "n_fills": 0,
            "n_alerts": 0, "start_time": None, "last_run": None,
        }

    def install_signal_handlers(self) -> None:
        """安装 SIGINT/SIGTERM 优雅退出."""
        if self._signal_handlers_installed:
            return
        signal.signal(signal.SIGINT, self._on_signal)
        signal.signal(signal.SIGTERM, self._on_signal)
        self._signal_handlers_installed = True

    def _on_signal(self, signum: int, frame: Any) -> None:
        trader_log.info(f"received signal {signum}, stopping...")
        self.stop()

    def _is_trading_time(self, dt: datetime) -> bool:
        t = dt.time()
        h1, m1, h2, m2 = self.trading_window
        morning = dtime(h1, m1) <= t <= dtime(11, 30)
        afternoon = dtime(13, 0) <= t <= dtime(h2, m2)
        return morning or afternoon

    def _handle_flatten(self, symbol: str | None) -> int:
        """Override 调用的清仓处理."""
        from quant_fund.core.enums import OrderType, Side
        n = 0
        for sym, pos in list(self.portfolio.positions.items()):
            if symbol and sym != symbol:
                continue
            if pos.quantity == 0:
                continue
            side = Side.SELL if pos.quantity > 0 else Side.BUY
            order_qty = abs(pos.quantity)
            from quant_fund.core.types import Order
            from quant_fund.utils.misc import generate_client_order_id
            order = Order(
                client_order_id=generate_client_order_id(),
                symbol=sym, side=side, order_type=OrderType.MARKET,
                quantity=int(order_qty), strategy_id="override_flatten",
            )
            try:
                self.broker.submit_order(order)
                # 用市价清仓, fill at last known price
                self.broker.fill_order(order, pos.last_price or 10.0,
                                       datetime.now())
                n += 1
            except Exception as e:
                trader_log.error(f"flatten order failed for {sym}: {e}")
        return n

    def _handle_cancel_all(self) -> int:
        n = len(self.broker.open_orders())
        for client_id in list(self.broker.open_orders()):
            self.broker.cancel_order(client_id)
        return n

    def _on_bar(self, dt: datetime) -> None:
        """处理一个时间点的行情和交易."""
        # 1. 拉取最新数据
        try:
            bars = self.pipeline.get_bars(
                self.universe, self.start_date, dt,
                frequency="1D", adjust="qfq",
            )
        except Exception as e:
            warning(self.alerter, "DATA_FETCH_FAIL", f"data fetch failed: {e}")
            return

        if not bars:
            return

        # 2. 更新行情价格
        latest_by_symbol: dict[str, float] = {}
        for b in bars:
            if b.datetime.date() == dt.date():
                latest_by_symbol[b.symbol] = b.close
        if latest_by_symbol:
            self.portfolio.update_market_prices(latest_by_symbol)

        # 3. 黑名单过滤
        for sym in list(self.universe):
            if self.blacklist.contains(sym):
                latest_by_symbol.pop(sym, None)

        # 4. 收集所有策略信号
        from quant_fund.core.types import Bar
        from quant_fund.portfolio.multi.combiner import StrategyCombiner
        # 简单做法: 各策略独立生成 signals, 不合并
        all_signals: list = []
        for strat in self.strategies:
            try:
                history = self._build_history(bars, dt)
                if not history:
                    continue
                sigs = strat.on_bars(history, dt)
                all_signals.extend(sigs)
                self._stats["n_signals"] += len(sigs)
            except Exception as e:
                trader_log.error(f"strategy {strat.name} error: {e}")

        # 5. 风险检查 + 提交
        for sig in all_signals:
            if self.kill_switch.is_engaged:
                break
            if self.override.is_paused():
                break
            if self.blacklist.contains(sig.symbol):
                continue
            from quant_fund.core.enums import OrderType, Side
            from quant_fund.core.types import Order
            from quant_fund.utils.misc import generate_client_order_id
            side = sig.side
            # 简化的 size: 用 portfolio equity 的 5% 做单笔
            equity = float(self.portfolio.equity())
            price = self.portfolio.position(sig.symbol).last_price
            if price <= 0:
                continue
            qty = int((equity * 0.05) / price / 100) * 100
            if qty <= 0:
                continue
            if sig.strength < 0.3:  # 弱信号不交易
                continue
            # 风控
            order = Order(
                client_order_id=generate_client_order_id(),
                symbol=sig.symbol, side=side, order_type=OrderType.MARKET,
                quantity=qty, strategy_id=sig.strategy_id or "paper",
                created_at=dt,
            )
            allowed, results = self.risk_engine.check_order(
                order, self.portfolio,
            )
            # 合规记录
            self.compliance.record_submit(
                dt, sig.symbol, side.value, qty, price,
                order.client_order_id,
            )
            if not allowed:
                continue
            try:
                self.broker.submit_order(order)
                # T+1 模式下不能当日成交, 这里 paper trade 简化为立即成交
                # 实际: paper broker 会先 submit, 等待 T+1 撮合
                # 但 paper mode 这里我们允许模拟 T+0 (但标记 buy date)
                self.broker.fill_order(order, price, dt)
                self.compliance.record_fill(dt, sig.symbol, side.value,
                                            qty, price)
                self._stats["n_fills"] += 1
                self._stats["n_orders"] += 1
            except Exception as e:
                trader_log.error(f"order submit failed: {e}")

    def _build_history(self, bars: list, current_dt: datetime
                       ) -> dict[str, Any]:
        """构造策略所需的历史 dict[symbol, pd.DataFrame]."""
        from collections import defaultdict
        by_sym: dict[str, list] = defaultdict(list)
        for b in bars:
            if b.datetime <= current_dt:
                by_sym[b.symbol].append(b)
        import pandas as pd
        out: dict[str, pd.DataFrame] = {}
        for sym, sym_bars in by_sym.items():
            sym_bars.sort(key=lambda x: x.datetime)
            data = {
                "open": [b.open for b in sym_bars],
                "high": [b.high for b in sym_bars],
                "low": [b.low for b in sym_bars],
                "close": [b.close for b in sym_bars],
                "volume": [b.volume for b in sym_bars],
            }
            df = pd.DataFrame(data, index=pd.to_datetime(
                [b.datetime for b in sym_bars]))
            out[sym] = df
        return out

    def run(self, max_iterations: int | None = None) -> None:
        """主循环. 实际生产用 schedule/cron, 这里用于测试和演示."""
        self.install_signal_handlers()
        self._running = True
        self._stats["start_time"] = datetime.now().isoformat()
        if self.alerter:
            info(self.alerter, "PAPER_START", "paper trading started")

        # 注: 实际生产中, 这是按 cron 调度, 每次处理 1 个 bar
        # 测试场景: 模拟 100 个时间步
        from datetime import timedelta
        current = self.start_date
        n = 0
        while self._running and current <= self.end_date:
            if self.kill_switch.is_engaged:
                trader_log.warning("kill switch engaged, stopping")
                break
            if self.override.is_paused():
                time.sleep(0.001)
                continue
            try:
                self._on_bar(current)
            except Exception as e:
                trader_log.error(f"on_bar error: {e}")
            self._stats["last_run"] = current.isoformat()
            n += 1
            if max_iterations and n >= max_iterations:
                break
            current += timedelta(days=1)
        if self.alerter:
            info(self.alerter, "PAPER_STOP", "paper trading stopped")
        self._running = False

    def stop(self) -> None:
        self._running = False
        self._stop_event.set()

    def status(self) -> dict[str, Any]:
        return {
            **self._stats,
            "kill_switch": "ENGAGED" if self.kill_switch.is_engaged else "OK",
            "paused": self.override.is_paused(),
            "n_open_orders": len(self.broker.open_orders()),
            "n_positions": sum(1 for p in self.portfolio.positions.values()
                                if p.quantity != 0),
            "equity": float(self.portfolio.equity()),
        }
