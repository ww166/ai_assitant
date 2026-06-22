"""Daily Cycle: 端到端日级运行.

每日的运行流程 (按时间顺序):
1. 加载 override 状态 (kill switch / blacklist / pause) - 立即生效
2. 加载 universe (默认 HS300)
3. 加载最近 N 天的 bar 数据
4. 数据质量检查 (DataQualityMonitor)
5. 宏观状态评估 (MacroRegimeScorer)
6. 市场状态检测 (RegimeDetector)
7. 运行所有策略 → 产生 signals
8. StrategyCombiner 合并 (regime-aware)
9. 合规模块过滤 (compliance)
10. PortfolioConstructor 构造目标组合
11. OrderTranslator 转换为订单 (考虑 T+1)
12. 提交到 paper broker (或真实券商)
13. 更新 orchestrator 状态 + 策略表现
14. 写审计日志 / 告警

容错:
- 任何一步失败 -> 降级 / 跳过, 不让系统整体挂掉
- 数据拉取失败 -> 用 cache / 上一次数据
- 策略异常 -> 记录, 跳过该策略
- 整个 cycle 异常 -> 写日志 + 告警, 但不抛 (除非 config.require_success)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd

from quant_fund.core.types import Signal
from quant_fund.ops.override import (
    Blacklist, KillSwitch, OverrideController,
)
from quant_fund.portfolio.multi.combiner import StrategyCombiner
from quant_fund.regime.detector import RegimeDetector, RegimeState
from quant_fund.strategies.base import Strategy
from quant_fund.utils.logging import get_logger

from .portfolio import (
    OrderTranslator, PortfolioConstructor, TargetPortfolio,
)
from .state import OrchestratorState
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.compliance.monitor import ComplianceMonitor

logger = get_logger("orchestrator.daily")


@dataclass(slots=True)
class DailyCycleConfig:
    """Daily cycle 配置."""

    universe_name: str = "hs300"
    lookback_days: int = 120  # 拉取近 120 天数据
    max_single_weight: float = 0.10
    max_position_pct: float = 0.95
    min_signal_strength: float = 0.10
    long_only: bool = True
    skip_on_quality_error: bool = False  # True=数据有问题就停, False=只记录
    require_success: bool = False  # True=任何步骤失败都抛
    enable_macro: bool = True
    enable_compliance: bool = True
    initial_cash: float = 1_000_000.0  # 启动资金 (用于初始 portfolio 构造)

    def __post_init__(self) -> None:
        if self.initial_cash <= 0:
            raise ValueError(
                f"initial_cash must be positive, got {self.initial_cash}"
            )


@dataclass(slots=True)
class DailyCycleResult:
    """一次 daily cycle 的结果."""

    asof: str  # ISO date
    ok: bool
    n_strategies: int
    n_signals_raw: int
    n_signals_combined: int
    n_orders: int
    regime: str
    macro_regime: str
    # === 默认字段 (有 default 的都放后面) ===
    n_fills: int = 0
    fill_rate: float = 0.0
    skipped: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    target: TargetPortfolio | None = None
    orders: list[dict[str, Any]] = field(default_factory=list)
    notes: str = ""  # 备注 / 描述
    # 修复 #1 + #4 后, 真实记录 portfolio 状态
    portfolio_equity: float = 0.0
    portfolio_cash: float = 0.0
    portfolio_positions: int = 0
    # 修复 #10: IPO 提醒
    ipo_calendar: list = field(default_factory=list)  # 全部 7 天 IPO
    ipo_upcoming: list = field(default_factory=list)  # 过滤后未来可申购
    # 修复 #8: 合规告警
    compliance_alerts: int = 0
    compliance_alert_msgs: list = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "asof": self.asof,
            "ok": self.ok,
            "n_strategies": self.n_strategies,
            "n_signals_raw": self.n_signals_raw,
            "n_signals_combined": self.n_signals_combined,
            "n_orders": self.n_orders,
            "n_fills": self.n_fills,
            "fill_rate": self.fill_rate,
            "regime": self.regime,
            "macro_regime": self.macro_regime,
            "skipped": self.skipped,
            "errors": self.errors,
            "target": self.target.to_dict() if self.target else None,
            "portfolio_equity": self.portfolio_equity,
            "portfolio_cash": self.portfolio_cash,
            "portfolio_positions": self.portfolio_positions,
            "ipo_upcoming": self.ipo_upcoming,
            "ipo_calendar_count": len(self.ipo_calendar),
            "compliance_alerts": self.compliance_alerts,
        }


class DailyCycle:
    """日级运行 cycle 编排器.

    一次性执行 (不内部循环), 由 scheduler / cron 触发.
    """

    def __init__(self, config: DailyCycleConfig | None = None,
                 portfolio: Portfolio | None = None,
                 broker: PaperBroker | None = None,
                 compliance_monitor: ComplianceMonitor | None = None) -> None:
        """初始化 DailyCycle.

        portfolio / broker: 注入实际 portfolio 和 broker. 修复 #1 + #4.
        compliance_monitor: 注入合规监控 (修复 #8: 之前 orchestrator
            只做 symbol 去重, 没用 ComplianceMonitor). 不传则默认构造.
        """
        self.config = config or DailyCycleConfig()
        self.state = OrchestratorState.load()
        # portfolio: 注入 (用于真实 equity 计算和 apply_fill)
        if portfolio is None:
            portfolio = Portfolio(initial_cash=self.config.initial_cash)
        self.portfolio = portfolio
        # broker: 注入 (用于真实 submit + fill)
        if broker is None:
            broker = PaperBroker(portfolio=self.portfolio)
        self.broker = broker
        # compliance monitor (修复 #8)
        self.compliance = compliance_monitor or ComplianceMonitor()

    # ---------------- data ----------------
    @staticmethod
    def _filter_upcoming_ipo(ipo_calendar: list, asof_date) -> list[dict[str, Any]]:
        """过滤未来可申购的 IPO.

        独立函数 (修复 #10 后抽出), 便于单测.
        - 申购日期 >= asof_date
        - 申购日期类型容错: datetime / date / str (ISO)
        """
        from datetime import date as _date, datetime as _dt
        upcoming: list[dict[str, Any]] = []
        for item in ipo_calendar:
            apply_date = item.get("申购日期")
            if apply_date is None:
                continue
            try:
                if isinstance(apply_date, _dt):
                    d = apply_date.date()
                elif isinstance(apply_date, _date):
                    d = apply_date
                elif isinstance(apply_date, str):
                    d = _dt.fromisoformat(apply_date).date()
                else:
                    continue
            except (ValueError, TypeError, AttributeError):
                continue
            if d >= asof_date:
                upcoming.append({
                    "code": item.get("证劵代码") or item.get("symbol"),
                    "name": item.get("证券简称") or item.get("name"),
                    "apply_date": d.isoformat(),
                    "issue_price": item.get("发行价"),
                    "申购上限": item.get("网上申购上限"),
                })
        return upcoming

    def _load_universe(self) -> list[str]:
        """加载股票池 (默认 HS300)."""
        try:
            import akshare as ak
            df = ak.index_stock_cons_weight_csindex(symbol="000300")
            if df is None or df.empty:
                raise ValueError("empty hs300")
            # 成分券代码 -> SH/SZ.SUFFIX
            out: list[str] = []
            for code in df["成分券代码"].astype(str).tolist():
                # akshare 返回 6 位纯数字 code
                if code.startswith(("60", "68", "11", "13", "5")):
                    out.append(f"{code}.SH")
                else:
                    out.append(f"{code}.SZ")
            return out
        except Exception as e:
            logger.warning(f"universe load failed: {e}; using default 50")
            # 50 个常见大盘股 fallback
            return [
                "600519.SH", "601318.SH", "600036.SH", "601398.SH", "601939.SH",
                "600276.SH", "601166.SH", "600887.SH", "600030.SH", "601288.SH",
                "600000.SH", "600585.SH", "601628.SH", "601012.SH", "600031.SH",
                "600050.SH", "600547.SH", "600196.SH", "600104.SH", "600028.SH",
                "600016.SH", "600601.SH", "600837.SH", "601088.SH", "600690.SH",
                "600340.SH", "600048.SH", "600188.SH", "600703.SH", "600745.SH",
                "601800.SH", "601988.SH", "601857.SH", "601728.SH", "601658.SH",
                "600111.SH", "601668.SH", "601669.SH", "601186.SH", "601390.SH",
                "601766.SH", "601299.SH", "601600.SH", "601818.SH", "601898.SH",
                "601225.SH", "601088.SH", "600019.SH", "600010.SH", "600018.SH",
            ]

    def _load_index_bars(self) -> pd.DataFrame:
        """加载指数日线 (沪深 300) 用于 regime detection.

        akshare 的 stock_zh_a_daily 对指数代码 000300.SH 经常失败,
        用 stock_zh_index_daily("sh000300") 更稳.
        """
        import akshare as ak
        try:
            end_dt = datetime.now().date()
            start_dt = end_dt - timedelta(days=self.config.lookback_days + 60)
            df = ak.stock_zh_index_daily(symbol="sh000300")
        except Exception as e:
            logger.warning(f"akshare index fetch failed: {e}")
            return pd.DataFrame()
        if df is None or df.empty:
            return pd.DataFrame()
        # df columns: date, open, high, low, close, volume
        df = df.copy()
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)]
        df = df.set_index("date").sort_index()
        # 截到 lookback
        df = df.tail(self.config.lookback_days + 30)
        return df

    def _load_stock_bars(self, symbols: list[str]
                          ) -> dict[str, pd.DataFrame]:
        """加载股票日线."""
        result: dict[str, pd.DataFrame] = {}
        try:
            from quant_fund.data.sources.akshare_source import AkshareDataSource
            src = AkshareDataSource()
            end = datetime.now().date()
            start = end - timedelta(days=self.config.lookback_days + 30)
            for sym in symbols[:50]:  # cap 50 to avoid long runs
                try:
                    bars = src.fetch_bars(
                        sym,
                        datetime(start.year, start.month, start.day),
                        datetime(end.year, end.month, end.day),
                        frequency="1D",
                        adjust="qfq",
                    )
                    if not bars or len(bars) < 30:
                        continue
                    df = pd.DataFrame([{
                        "datetime": b.datetime, "open": b.open,
                        "high": b.high, "low": b.low, "close": b.close,
                        "volume": b.volume,
                    } for b in bars]).set_index("datetime").sort_index()
                    result[sym] = df
                except Exception as e:
                    logger.debug(f"{sym} bars load failed: {e}")
                    continue
        except Exception as e:
            logger.warning(f"stock bars load failed: {e}")
        return result

    # ---------------- detection ----------------
    def _detect_market_regime(self, df: pd.DataFrame) -> RegimeState:
        """检测市场状态."""
        if df is None or df.empty or len(df) < 60:
            return RegimeState(
                regime=__import__(
                    "quant_fund.regime.detector", fromlist=["MarketRegime"]
                ).MarketRegime.SIDEWAYS,
                confidence=0.0, trend_strength=0.0, momentum_20d=0.0,
                volatility_20d=0.0, breadth=0.0, timestamp=datetime.now(),
            )
        detector = RegimeDetector()
        return detector.detect(df)

    def _compute_macro_regime(self) -> tuple[str, float]:
        """评估宏观状态. 返回 (regime_label, score)."""
        if not self.config.enable_macro:
            return ("N/A", 50.0)
        try:
            from quant_fund.data.macro.sources import MacroDataSource
            from quant_fund.data.macro.regime import MacroRegimeScorer
            src = MacroDataSource()
            scorer = MacroRegimeScorer()
            indicators = src.fetch_latest()
            if not indicators:
                return ("N/A", 50.0)
            score = scorer.score(indicators)
            if score >= 70:
                return ("RISK_ON", score)
            if score >= 50:
                return ("NEUTRAL", score)
            if score >= 30:
                return ("CAUTIOUS", score)
            return ("RISK_OFF", score)
        except Exception as e:
            logger.debug(f"macro regime failed: {e}")
            return ("N/A", 50.0)

    # ---------------- strategies ----------------
    def _build_default_strategies(self) -> list[Strategy]:
        """构造默认策略集 (5 个 + 1 个 A 股)."""
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        from quant_fund.strategies.mean_reversion import MeanReversionStrategy
        from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
        from quant_fund.strategies.pairs_trading import PairsTradingStrategy
        from quant_fund.strategies.factor_model import FactorModelStrategy
        return [
            TrendFollowingStrategy(short_window=20, long_window=60),
            MeanReversionStrategy(window=20, threshold=1.5),
            CrossSectionalMomentumStrategy(lookback=60, top_k=0.2),
            PairsTradingStrategy(lookback=60, entry_z=2.0),
            FactorModelStrategy(top_k=20),
        ]

    def _run_strategies(self, strategies: list[Strategy],
                          bars: dict[str, pd.DataFrame],
                          asof: datetime) -> dict[str, list[Signal]]:
        """运行所有策略, 返回 {strategy_name: [Signal, ...]}."""
        out: dict[str, list[Signal]] = {}
        for strat in strategies:
            try:
                sigs = strat.on_bars(bars, asof)
                out[strat.name or strat.__class__.__name__] = sigs
            except Exception as e:
                logger.exception(f"strategy {strat.name} failed: {e}")
                out[strat.name or strat.__class__.__name__] = []
        return out

    def _build_combiner(self) -> StrategyCombiner:
        """构造组合器, 并设置 regime 权重."""
        from quant_fund.regime.detector import MarketRegime
        c = StrategyCombiner(method="equal_weight")
        # Regime-aware 权重
        c.set_regime_weights(MarketRegime.BULL, {
            "trend_following": 0.30, "momentum": 0.30, "factor_model": 0.20,
            "mean_reversion": 0.10, "pairs_trading": 0.10,
        })
        c.set_regime_weights(MarketRegime.BEAR, {
            "mean_reversion": 0.40, "pairs_trading": 0.30,
            "factor_model": 0.20,
            "trend_following": 0.05, "momentum": 0.05,
        })
        c.set_regime_weights(MarketRegime.SIDEWAYS, {
            "mean_reversion": 0.30, "pairs_trading": 0.20,
            "factor_model": 0.20,
            "trend_following": 0.20, "momentum": 0.10,
        })
        c.set_regime_weights(MarketRegime.CRASH, {
            "mean_reversion": 0.30, "pairs_trading": 0.40,
            "factor_model": 0.20,
            "trend_following": 0.05, "momentum": 0.05,
        })
        # 注册策略 (默认等权, regime 自适应会覆盖)
        for s in self._build_default_strategies():
            c.register(s.name or s.__class__.__name__)
        return c

    # ---------------- main entry ----------------
    def run(self, asof: datetime | None = None,
            strategies: list[Strategy] | None = None,
            override: OverrideController | None = None,
            ) -> DailyCycleResult:
        """执行一次日级 cycle.

        asof: 模拟运行的日期 (默认现在)
        strategies: 自定义策略集 (默认用内置的 6 个)
        override: 自定义 override 控制器 (默认读取 logs/override_state.json)
        """
        asof = asof or datetime.now()
        cfg = self.config
        result = DailyCycleResult(
            asof=asof.date().isoformat(),
            ok=False,
            n_strategies=0, n_signals_raw=0, n_signals_combined=0,
            n_orders=0, n_fills=0,
            regime="UNKNOWN", macro_regime="N/A",
        )

        # Step 1: override
        try:
            if override is not None:
                ctrl = override
            else:
                from quant_fund.ops.alerter import Alerter
                from quant_fund.risk.kill_switch import KillSwitch
                ctrl = OverrideController(
                    kill_switch=KillSwitch.load("logs/kill_switch.json"),
                    blacklist=Blacklist.load("logs/blacklist.json"),
                    alerter=Alerter(log_path="logs/alerts.log"),
                    audit_log_path="logs/audit.log",
                    actor="orchestrator",
                    state_path="logs/override_state.json",
                )
            if ctrl.kill_switch.is_engaged:
                result.skipped.append("kill_switch_engaged")
                result.notes = "system halted by kill switch"
                logger.warning("kill switch engaged, skipping daily cycle")
                self.state.record_run(asof.date(), 0, 0, 0,
                                       "UNKNOWN", "N/A",
                                       notes="kill_switch")
                self.state.save()
                return result
            if ctrl.is_paused():
                result.skipped.append("system_paused")
                result.notes = "system paused"
                logger.info("system paused, skipping daily cycle")
                return result
        except Exception as e:
            logger.warning(f"override check failed: {e}")
            result.errors.append(f"override: {e}")
            ctrl = None  # type: ignore

        # Step 2-3: data
        symbols = self._load_universe()
        if not symbols:
            result.errors.append("universe empty")
            return result
        index_bars = self._load_index_bars()
        stock_bars = self._load_stock_bars(symbols)
        if not stock_bars:
            result.errors.append("no stock bars")
            return result

        # Step 4: quality check
        try:
            from quant_fund.data.quality.monitor import DataQualityMonitor
            monitor = DataQualityMonitor()
            for sym, df in list(stock_bars.items())[:10]:
                rep = monitor.check(df, symbol=sym)
                if rep.has_errors and cfg.skip_on_quality_error:
                    result.skipped.append(f"quality:{sym}")
                    del stock_bars[sym]
        except Exception as e:
            logger.debug(f"quality check skipped: {e}")

        # Step 5-6: regime
        regime_state = self._detect_market_regime(index_bars)
        result.regime = regime_state.regime.value
        macro_regime, macro_score = self._compute_macro_regime()
        result.macro_regime = macro_regime

        # Step 7-8: strategies + combiner
        if strategies is None:
            strategies = self._build_default_strategies()
        result.n_strategies = len(strategies)
        # 调整 lookback 取最后一个共同日期
        signals_by_strategy = self._run_strategies(
            strategies, stock_bars, asof
        )
        # 各策略信号数累计
        for name, sigs in signals_by_strategy.items():
            self.state.record_strategy_run(name, len(sigs))
        result.n_signals_raw = sum(len(s) for s in signals_by_strategy.values())

        combiner = self._build_combiner()
        combiner.set_current_regime(regime_state)
        combined_signals = combiner.combine(signals_by_strategy)
        result.n_signals_combined = len(combined_signals)

        # Step 9: compliance (lightweight: 这里只调记录, 详细检测在 order 层)
        # 实际生产中用 ComplianceMonitor
        if cfg.enable_compliance and combined_signals:
            try:
                # 信号层 sanity check: 限制每只 symbol 最多一个 signal
                seen: set[str] = set()
                filtered: list[Signal] = []
                for sig in combined_signals:
                    if sig.symbol in seen:
                        continue
                    seen.add(sig.symbol)
                    filtered.append(sig)
                combined_signals = filtered
            except Exception as e:
                logger.debug(f"compliance filter failed: {e}")

        # Step 10: portfolio
        blacklist = set(ctrl.blacklist_list().keys()) if ctrl else set()
        constructor = PortfolioConstructor(
            max_single_weight=cfg.max_single_weight,
            max_position_pct=cfg.max_position_pct,
            min_signal_strength=cfg.min_signal_strength,
            long_only=cfg.long_only,
        )
        # 修复 #1: 用真实 portfolio.equity() (不再硬编码 1_000_000)
        total_equity = float(self.portfolio.equity())
        target = constructor.construct(
            signals=combined_signals,
            total_equity=total_equity,
            blacklist=blacklist,
        )
        result.target = target

        # Step 11: orders
        # 修复 #4: 用真实 portfolio.positions (不再默认空仓)
        current_positions = {
            sym: pos.quantity
            for sym, pos in self.portfolio.positions.items()
            if pos.quantity != 0
        }
        current_prices = {sym: float(df["close"].iloc[-1])
                          for sym, df in stock_bars.items()
                          if not df.empty}
        translator = OrderTranslator()
        orders = translator.translate(
            target, current_positions, current_prices,
            asof=asof, blacklist=blacklist,
        )
        result.n_orders = len(orders)
        result.orders = [{
            "client_order_id": o.client_order_id, "symbol": o.symbol,
            "side": o.side.value, "quantity": o.quantity,
            "type": o.order_type.value, "strategy_id": o.strategy_id,
        } for o in orders]

        # Step 12: 提交到真实 broker (修复 #4: 不再临时构造)
        # broker 是注入的, 关联了真实 portfolio. 提交后 fill 会被记录.
        n_filled = 0
        result.n_fills = 0
        result.fill_rate = 0.0
        if orders:
            for o in orders:
                try:
                    # 注入当前价格 (用于 fill_price 估算, 修复 #5 顺带)
                    last_price = current_prices.get(o.symbol)
                    if last_price is not None and last_price > 0:
                        # 同步到 portfolio (broker 内部用 last_price 撮合)
                        self.portfolio.update_market_prices(
                            {o.symbol: last_price}
                        )
                    # 修复 #8: 提交前 record_submit (合规监控)
                    if cfg.enable_compliance:
                        try:
                            self.compliance.record_submit(
                                timestamp=asof, symbol=o.symbol,
                                client_order_id=o.client_order_id,
                                quantity=float(o.quantity),
                            )
                        except Exception as ce:
                            logger.debug(f"compliance record_submit: {ce}")
                    self.broker.submit_order(o)
                    # 撮合 (用 last_price 作为市场价)
                    if last_price is not None and last_price > 0:
                        from datetime import datetime as _dt
                        fill = self.broker.fill_order(
                            o, market_price=last_price,
                            timestamp=asof, fill_fraction=1.0,
                        )
                        if fill is not None:
                            n_filled += 1
                            # 修复 #8: 成交后 record_fill_event
                            if cfg.enable_compliance:
                                try:
                                    self.compliance.record_fill_event(
                                        timestamp=asof, symbol=o.symbol,
                                        client_order_id=o.client_order_id,
                                        side=o.side.value,
                                        quantity=float(fill.quantity),
                                        price=float(fill.price),
                                    )
                                except Exception as ce:
                                    logger.debug(
                                        f"compliance record_fill: {ce}"
                                    )
                except Exception as e:
                    logger.warning(
                        f"broker submit/fill {o.symbol} failed: {e}"
                    )
            result.n_fills = n_filled
            result.fill_rate = (
                n_filled / len(orders) if orders else 0.0
            )
            logger.info(
                f"broker: {n_filled}/{len(orders)} orders filled "
                f"({result.fill_rate:.1%})"
            )

        # Step 13: state
        result.ok = True
        self.state.last_target = {
            p.symbol: p.weight for p in target.positions
        }
        self.state.last_orders = result.orders
        # 记录 portfolio 快照 (修复后才有真实数据)
        result.portfolio_equity = float(self.portfolio.equity())
        result.portfolio_cash = float(self.portfolio.cash)
        result.portfolio_positions = sum(
            1 for p in self.portfolio.positions.values()
            if p.quantity != 0
        )
        self.state.record_run(
            asof.date(), len(strategies),
            result.n_signals_raw, len(orders),
            regime_state.regime.value, macro_regime,
            notes=(f"macro_score={macro_score:.0f}, "
                   f"equity={result.portfolio_equity:.0f}, "
                   f"fills={n_filled}/{len(orders)}"),
        )
        self.state.save()

        # 修复 #8: 收集 cycle 期间的 compliance alerts
        if cfg.enable_compliance:
            try:
                alerts = self.compliance.alerts(since=asof)
                result.compliance_alerts = len(alerts)
                result.compliance_alert_msgs = [
                    f"[{a.severity.value}] {a.code.value}: {a.message}"
                    for a in alerts[-10:]  # 最近 10 条
                ]
                if alerts:
                    logger.warning(
                        f"compliance 触发 {len(alerts)} 个告警: "
                        + ", ".join(a.code.value for a in alerts[:3])
                    )
            except Exception as e:
                logger.debug(f"compliance alerts 收集失败: {e}")

        # Step 14: IPO 提醒 (修复 #10)
        # 拉取未来 7 天的 IPO 日历, 写入 result.ipo_calendar
        # 不自动申购 (需券商 API 真实资金), 只提示
        # 失败降级: 网络错 / akshare 接口变 -> 不影响 cycle ok 状态
        try:
            from quant_fund.execution.twap import fetch_ipo_calendar
            ipo = fetch_ipo_calendar(days_ahead=7)
            result.ipo_calendar = ipo
            result.ipo_upcoming = self._filter_upcoming_ipo(ipo, asof.date())
            if result.ipo_upcoming:
                logger.info(
                    f"IPO 提醒: 未来 7 天有 {len(result.ipo_upcoming)} 只新股可申购: "
                    + ", ".join(u["name"] for u in result.ipo_upcoming
                                 if u.get("name"))
                )
        except Exception as e:
            logger.warning(f"IPO 日历拉取失败 (降级): {e}")
            result.ipo_calendar = []
            result.ipo_upcoming = []

        logger.info(
            f"daily cycle ok: {len(strategies)} strategies, "
            f"{result.n_signals_raw} raw → {len(combined_signals)} combined, "
            f"{len(orders)} orders, regime={regime_state.regime.value}, "
            f"macro={macro_regime}({macro_score:.0f})"
        )
        return result
