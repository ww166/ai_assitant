"""异常交易监控 (Compliance Monitor).

A 股高频交易认定 (深交所标准, 2024):
- 单账户每秒申报/撤单笔数 >= 300
- 单日申报/撤单笔数 >= 20,000

监管重点关注行为 (深交所《异常交易行为监管标准》):
- 拉抬打压: 3 分钟内涨跌幅偏离基准 ±2%
- 封涨停: 涨停价买一挂单 > 100 万股 持续 10 分钟
- 虚假申报: 申报后 < 1 秒撤单 累计 100 笔
- 频繁撤单: 单日撤单率 > 99% 且笔数 > 1000
- 自买自卖: 自己账户对倒
- 瞬时申报: > 300 笔/秒
"""

from __future__ import annotations

import threading
from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any


class ComplianceSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class ComplianceCode(StrEnum):
    """合规规则代码."""
    HIGH_CANCEL_RATE = "HIGH_CANCEL_RATE"        # 撤单率过高
    HIGH_SUBMIT_RATE = "HIGH_SUBMIT_RATE"        # 申报频率过高
    HIGH_DAILY_SUBMITS = "HIGH_DAILY_SUBMITS"    # 日申报笔数过多
    SPAMMING = "SPAMMING"                        # 瞬时高频
    PRICE_DEVIATION = "PRICE_DEVIATION"          # 价格偏离
    LIMIT_LOCK_BIDDING = "LIMIT_LOCK_BIDDING"    # 涨停口挂单
    SELF_TRADING = "SELF_TRADING"                # 自买自卖
    ABNORMAL_VOLUME = "ABNORMAL_VOLUME"          # 异常成交量
    RAPID_REVERSAL = "RAPID_REVERSAL"            # 快速反向
    OTHER = "OTHER"


@dataclass(slots=True)
class ComplianceAlert:
    """合规告警."""
    timestamp: datetime
    severity: ComplianceSeverity
    code: ComplianceCode
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "code": self.code.value,
            "message": self.message,
            "details": self.details,
        }


@dataclass(slots=True)
class OrderEvent:
    """订单事件 (用于合规模块追踪)."""
    timestamp: datetime
    symbol: str
    side: str  # "buy" or "sell"
    order_type: str  # "submit" | "cancel" | "fill"
    quantity: int
    price: float


class ComplianceMonitor:
    """合规监控: 跟踪所有订单事件, 检测异常行为.

    数据流: 每次 submit/cancel/fill 都会调用 record_xxx().
    监控器内部维护 rolling window 用于实时检查阈值.
    """

    # A 股 2024 监管阈值
    SUBMIT_RATE_PER_SEC_LIMIT = 300       # 单账户每秒申报 ≤ 300
    SUBMIT_RATE_PER_DAY_LIMIT = 20000     # 单日申报 ≤ 20,000
    CANCEL_RATE_LIMIT = 0.99              # 撤单率 ≤ 99%
    CANCEL_RATE_MIN_ORDERS = 1000         # 至少 1000 单才评估撤单率
    SELF_TRADE_MIN_QTY = 1               # 自买自卖任何数量都算
    PRICE_DEVIATION_LIMIT = 0.02         # 价格偏离 ±2%
    LIMIT_LOCK_BID_QTY_THRESHOLD = 1_000_000  # 涨停买一挂单 > 100 万股
    LIMIT_LOCK_BID_DURATION = 600        # 持续 10 分钟 = 600 秒

    def __init__(self, max_history: int = 100_000,
                 max_alerts: int = 1000) -> None:
        self._lock = threading.RLock()
        self._events: deque[OrderEvent] = deque(maxlen=max_history)
        self._alerts: deque[ComplianceAlert] = deque(maxlen=max_alerts)
        # 临时状态: 涨停封单开始时间
        self._limit_lock_start: dict[str, datetime] = {}
        # 订单映射: client_id -> 最新状态
        self._order_status: dict[str, dict[str, Any]] = {}

    def record_submit(self, timestamp: datetime, symbol: str,
                       side: str, quantity: int, price: float,
                       client_order_id: str = "") -> list[ComplianceAlert]:
        """记录一笔申报."""
        with self._lock:
            self._events.append(OrderEvent(
                timestamp=timestamp, symbol=symbol, side=side,
                order_type="submit", quantity=quantity, price=price,
            ))
            if client_order_id:
                self._order_status[client_order_id] = {
                    "timestamp": timestamp, "symbol": symbol, "side": side,
                    "quantity": quantity, "price": price, "status": "submitted",
                }
            return self._check_submit_rate(timestamp)

    def record_cancel(self, timestamp: datetime, client_order_id: str = "") -> None:
        """记录一笔撤单."""
        with self._lock:
            order_info = self._order_status.get(client_order_id)
            sym = order_info["symbol"] if order_info else ""
            side = order_info["side"] if order_info else ""
            qty = order_info["quantity"] if order_info else 0
            price = order_info["price"] if order_info else 0.0
            self._events.append(OrderEvent(
                timestamp=timestamp, symbol=sym, side=side,
                order_type="cancel", quantity=qty, price=price,
            ))
            if client_order_id in self._order_status:
                self._order_status[client_order_id]["status"] = "cancelled"

    def record_fill(self, timestamp: datetime, client_order_id: str = "") -> None:
        """记录一笔成交."""
        with self._lock:
            order_info = self._order_status.get(client_order_id)
            sym = order_info["symbol"] if order_info else ""
            side = order_info["side"] if order_info else ""
            qty = order_info["quantity"] if order_info else 0
            price = order_info["price"] if order_info else 0.0
            self._events.append(OrderEvent(
                timestamp=timestamp, symbol=symbol if False else sym,
                side=side, order_type="fill", quantity=qty, price=price,
            ))
            if client_order_id in self._order_status:
                self._order_status[client_order_id]["status"] = "filled"

    def record_fill_event(self, timestamp: datetime, symbol: str,
                           side: str, quantity: int, price: float) -> None:
        """记录成交 (无 client_order_id 时的接口)."""
        with self._lock:
            self._events.append(OrderEvent(
                timestamp=timestamp, symbol=symbol, side=side,
                order_type="fill", quantity=quantity, price=price,
            ))

    def _check_submit_rate(self, now: datetime) -> list[ComplianceAlert]:
        """检查申报频率 (每秒/每日)."""
        alerts: list[ComplianceAlert] = []
        # 1 秒窗口
        one_sec_ago = now - timedelta(seconds=1)
        submits_1s = sum(1 for e in self._events
                         if e.order_type == "submit"
                         and one_sec_ago <= e.timestamp <= now)
        if submits_1s > self.SUBMIT_RATE_PER_SEC_LIMIT:
            alerts.append(self._alert(
                now, ComplianceSeverity.CRITICAL,
                ComplianceCode.HIGH_SUBMIT_RATE,
                f"1 秒内申报 {submits_1s} 笔, 超过 {self.SUBMIT_RATE_PER_SEC_LIMIT} 上限",
                {"submits_per_sec": submits_1s,
                 "limit": self.SUBMIT_RATE_PER_SEC_LIMIT},
            ))
        # 1 日窗口
        one_day_ago = now - timedelta(days=1)
        submits_1d = sum(1 for e in self._events
                         if e.order_type == "submit"
                         and one_day_ago <= e.timestamp <= now)
        if submits_1d > self.SUBMIT_RATE_PER_DAY_LIMIT:
            alerts.append(self._alert(
                now, ComplianceSeverity.CRITICAL,
                ComplianceCode.HIGH_DAILY_SUBMITS,
                f"24 小时内申报 {submits_1d} 笔, 超过 {self.SUBMIT_RATE_PER_DAY_LIMIT} 上限",
                {"submits_per_day": submits_1d,
                 "limit": self.SUBMIT_RATE_PER_DAY_LIMIT},
            ))
        return alerts

    def check_cancel_rate(self, now: datetime,
                            window: timedelta = timedelta(days=1)
                            ) -> ComplianceAlert | None:
        """检查撤单率."""
        with self._lock:
            since = now - window
            submits = sum(1 for e in self._events
                          if e.order_type == "submit" and e.timestamp >= since)
            cancels = sum(1 for e in self._events
                          if e.order_type == "cancel" and e.timestamp >= since)
            if submits < self.CANCEL_RATE_MIN_ORDERS:
                return None
            rate = cancels / submits if submits > 0 else 0.0
            if rate > self.CANCEL_RATE_LIMIT:
                return self._alert(
                    now, ComplianceSeverity.WARNING,
                    ComplianceCode.HIGH_CANCEL_RATE,
                    f"撤单率 {rate:.2%} > {self.CANCEL_RATE_LIMIT:.0%} (窗口 {window})",
                    {"cancel_rate": rate, "submits": submits, "cancels": cancels},
                )
            return None

    def check_price_deviation(self, timestamp: datetime, symbol: str,
                                order_price: float, market_price: float,
                                ) -> ComplianceAlert | None:
        """检查委托价格偏离市场价."""
        if market_price <= 0:
            return None
        deviation = abs(order_price - market_price) / market_price
        if deviation > self.PRICE_DEVIATION_LIMIT:
            return self._alert(
                timestamp, ComplianceSeverity.WARNING,
                ComplianceCode.PRICE_DEVIATION,
                f"价格偏离 {deviation:.2%} > ±{self.PRICE_DEVIATION_LIMIT:.0%}",
                {"symbol": symbol, "order_price": order_price,
                 "market_price": market_price, "deviation": deviation},
            )
        return None

    def check_self_trading(self, now: datetime,
                            window: timedelta = timedelta(seconds=1)
                            ) -> list[ComplianceAlert]:
        """检查自买自卖: 同一时间窗口内, 同一 symbol 有 BUY 和 SELL 申报."""
        alerts: list[ComplianceAlert] = []
        since = now - window
        with self._lock:
            # 收集窗口内每个 symbol 的方向
            symbol_sides: dict[str, set[str]] = defaultdict(set)
            for e in self._events:
                if e.timestamp < since or e.timestamp > now:
                    continue
                if e.order_type not in ("submit", "fill"):
                    continue
                if e.quantity <= 0:
                    continue
                symbol_sides[e.symbol].add(e.side)
        for sym, sides in symbol_sides.items():
            if "buy" in sides and "sell" in sides:
                alerts.append(self._alert(
                    now, ComplianceSeverity.CRITICAL,
                    ComplianceCode.SELF_TRADING,
                    f"疑似自买自卖: {sym} 同时出现 BUY 和 SELL",
                    {"symbol": sym, "sides": list(sides), "window_seconds": window.total_seconds()},
                ))
        return alerts

    def check_limit_lock_bidding(self, now: datetime, symbol: str,
                                  bid_qty: int, is_at_upper: bool,
                                  ) -> ComplianceAlert | None:
        """检查涨停口异常挂单.

        当某 symbol 触板时, 持续监测买一挂单数量.
        阈值: 买一挂单 > 100 万股 持续 10 分钟.
        """
        if not is_at_upper:
            self._limit_lock_start.pop(symbol, None)
            return None
        with self._lock:
            if bid_qty > self.LIMIT_LOCK_BID_QTY_THRESHOLD:
                start = self._limit_lock_start.get(symbol)
                if start is None:
                    self._limit_lock_start[symbol] = now
                    return None
                duration = (now - start).total_seconds()
                if duration > self.LIMIT_LOCK_BID_DURATION:
                    return self._alert(
                        now, ComplianceSeverity.CRITICAL,
                        ComplianceCode.LIMIT_LOCK_BIDDING,
                        f"{symbol} 涨停口买一挂单 {bid_qty} 股 持续 {duration:.0f} 秒",
                        {"symbol": symbol, "bid_qty": bid_qty, "duration_sec": duration},
                    )
            else:
                self._limit_lock_start.pop(symbol, None)
        return None

    def alerts(self, since: datetime | None = None,
                min_severity: ComplianceSeverity | None = None
                ) -> list[ComplianceAlert]:
        """查询告警."""
        sev_order = {
            ComplianceSeverity.INFO: 0,
            ComplianceSeverity.WARNING: 1,
            ComplianceSeverity.CRITICAL: 2,
        }
        min_level = sev_order.get(min_severity, 0) if min_severity else 0
        with self._lock:
            result = []
            for a in self._alerts:
                if since and a.timestamp < since:
                    continue
                if sev_order[a.severity] < min_level:
                    continue
                result.append(a)
            return result

    def statistics(self, window: timedelta = timedelta(days=1)
                   ) -> dict[str, Any]:
        """窗口内统计."""
        now = datetime.now()
        since = now - window
        with self._lock:
            submits = sum(1 for e in self._events
                          if e.order_type == "submit" and e.timestamp >= since)
            cancels = sum(1 for e in self._events
                          if e.order_type == "cancel" and e.timestamp >= since)
            fills = sum(1 for e in self._events
                        if e.order_type == "fill" and e.timestamp >= since)
        return {
            "window_hours": window.total_seconds() / 3600,
            "submits": submits, "cancels": cancels, "fills": fills,
            "cancel_rate": (cancels / submits) if submits > 0 else 0.0,
        }

    def _alert(self, timestamp: datetime, severity: ComplianceSeverity,
               code: ComplianceCode, message: str,
               details: dict[str, Any] | None = None) -> ComplianceAlert:
        alert = ComplianceAlert(
            timestamp=timestamp, severity=severity, code=code,
            message=message, details=details or {},
        )
        with self._lock:
            self._alerts.append(alert)
        return alert
