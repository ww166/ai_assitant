"""Test market order risk check (缺陷 #5 修复后).

历史: 缺陷 #5 - Market order 在新 symbol 上, pos.last_price=0,
导致 est_price=0, notional 估算为 0, 绕过 max_order_value_cny 检查.

修复: RiskLimits.check_order 加 price_hint 参数 (从调用方传入
next_bar.open 估算), 3 层 fallback (price_hint > order.price > pos.last_price),
仍无则保守拒绝. backtest engine 已经在 _process_pending_order
里传 price_hint=fill_price.

修复日期: 2026-06-21
"""

import pytest
from quant_fund.core.types import Order, Fill
from quant_fund.core.enums import Side, OrderType, TimeInForce
from datetime import datetime
from decimal import Decimal
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.risk.limits import RiskLimits, RiskCheckResult


class TestMarketOrderRiskFixed:
    """[已修复] Market order 必须有 price_hint 或历史价格, 否则拒绝."""

    def test_market_order_no_price_rejected(self) -> None:
        """三层 fallback 都失败 (无 price_hint, order.price=None, pos.last_price=0)
        -> 保守拒绝. 这是修复的核心: 宁可错杀, 不可漏过.
        """
        p = Portfolio(initial_cash=50000)
        o = Order(
            client_order_id="X", symbol="NEW.SH", side=Side.BUY,
            order_type=OrderType.MARKET, quantity=999999,
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=8000)
        results = limits.check_order(o, p, peak_equity=50000)
        rejected = [r for r in results if not r.allowed]
        assert len(rejected) >= 1, \
            "应被拒绝以防止 market order 绕过 max_order_value_cny"
        # 具体 reason 应说明无法估算
        assert any("cannot estimate notional" in r.reason
                   for r in rejected), \
            f"reason 应说明无法估算, 实际: {[r.reason for r in rejected]}"

    def test_market_order_with_price_hint_blocked(self) -> None:
        """传 price_hint=10, quantity=999999 -> 估算 notional=9999990,
        触发 max_order_value (8000) + leverage (1.0x) 拒绝.
        """
        p = Portfolio(initial_cash=50000)
        o = Order(
            client_order_id="X", symbol="NEW.SH", side=Side.BUY,
            order_type=OrderType.MARKET, quantity=999999,
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=8000, max_total_leverage=1.0)
        results = limits.check_order(o, p, peak_equity=50000, price_hint=10.0)
        rejected = [r for r in results if not r.allowed]
        # max_order_value 必触发
        assert any(r.limit_name == "max_order_value" for r in rejected)
        # max_leverage 也必触发 (9999990/50000 = 200x)
        assert any(r.limit_name == "max_leverage" for r in rejected)

    def test_market_order_normal_size_with_hint_accepted(self) -> None:
        """正常 1000 股 @ price_hint=10, notional=10000, 在 8000 限制外
        (会被 max_order_value 拒). 改为 5000 -> 通过.
        """
        p = Portfolio(initial_cash=50000)
        # 先建仓, 让 pos.last_price 有值
        p.apply_fill(Fill(
            order_client_id="F1", symbol="EXIST.SH", side=Side.BUY,
            quantity=100, price=10.0, commission=Decimal(0),
            timestamp=datetime(2024, 1, 1),
        ))
        o = Order(
            client_order_id="X", symbol="EXIST.SH", side=Side.SELL,
            order_type=OrderType.MARKET, quantity=500,  # 5000 元
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=8000, max_total_leverage=1.0)
        # price_hint 可选, 也会用 pos.last_price=10
        results = limits.check_order(o, p, peak_equity=50000, price_hint=10.0)
        rejected = [r for r in results if not r.allowed]
        assert len(rejected) == 0, \
            f"正常大小不应被拒, 实际: {[(r.limit_name, r.reason) for r in rejected]}"

    def test_limit_order_uses_order_price(self) -> None:
        """LIMIT order 的 price 字段存在, 应优先使用, 不需 price_hint."""
        p = Portfolio(initial_cash=50000)
        o = Order(
            client_order_id="X", symbol="NEW.SH", side=Side.BUY,
            order_type=OrderType.LIMIT, quantity=10, price=100.0,
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=8000, max_total_leverage=1.0)
        # 没 price_hint, 但 order.price=100 -> notional=1000 < 8000 通过
        results = limits.check_order(o, p, peak_equity=50000)
        rejected = [r for r in results if not r.allowed]
        assert len(rejected) == 0, \
            f"LIMIT order 应使用 order.price, 实际: {[(r.limit_name, r.reason) for r in rejected]}"

    def test_price_hint_takes_priority_over_position_price(self) -> None:
        """price_hint 优先于 pos.last_price (因为 hint 是预期成交价, 更准确)."""
        p = Portfolio(initial_cash=50000)
        # pos.last_price=100, 但 hint=200 (模拟跳空高开)
        p.apply_fill(Fill(
            order_client_id="F1", symbol="X.SH", side=Side.BUY,
            quantity=100, price=100.0, commission=Decimal(0),
            timestamp=datetime(2024, 1, 1),
        ))
        o = Order(
            client_order_id="X", symbol="X.SH", side=Side.SELL,
            order_type=OrderType.MARKET, quantity=100,  # hint=200 -> 20000
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=15000, max_total_leverage=1.0)
        # 传 hint=200, 估算 notional=20000 > 15000 -> 拒
        results = limits.check_order(o, p, peak_equity=50000, price_hint=200.0)
        rejected = [r for r in results if not r.allowed]
        assert any(r.limit_name == "max_order_value" for r in rejected), \
            "price_hint 应被优先使用"

    def test_fallback_to_position_price(self) -> None:
        """无 price_hint, 但有 pos.last_price, 用之."""
        p = Portfolio(initial_cash=50000)
        p.apply_fill(Fill(
            order_client_id="F1", symbol="X.SH", side=Side.BUY,
            quantity=100, price=10.0, commission=Decimal(0),
            timestamp=datetime(2024, 1, 1),
        ))
        o = Order(
            client_order_id="X", symbol="X.SH", side=Side.SELL,
            order_type=OrderType.MARKET, quantity=1000,  # 估算 10000
            time_in_force=TimeInForce.DAY,
        )
        limits = RiskLimits(max_order_value_cny=8000, max_total_leverage=1.0)
        # 无 hint, 有 pos.last_price=10
        results = limits.check_order(o, p, peak_equity=50000)
        rejected = [r for r in results if not r.allowed]
        # 估算 10000 > 8000 -> 拒
        assert any(r.limit_name == "max_order_value" for r in rejected)


class TestRiskEngineForwardsPriceHint:
    """验证 RiskEngine.check_order 也支持 price_hint."""

    def test_engine_passes_through(self) -> None:
        from quant_fund.risk.engine import RiskEngine
        from quant_fund.risk.kill_switch import KillSwitch
        p = Portfolio(initial_cash=50000)
        o = Order(
            client_order_id="X", symbol="NEW.SH", side=Side.BUY,
            order_type=OrderType.MARKET, quantity=999999,
            time_in_force=TimeInForce.DAY,
        )
        ks = KillSwitch()
        limits = RiskLimits(max_order_value_cny=8000)
        eng = RiskEngine(limits=limits, kill_switch=ks)
        # 不传 price_hint -> 拒
        allowed, results = eng.check_order(o, p)
        assert not allowed
        # 传 price_hint -> 拒 (用估算 notional)
        allowed2, results2 = eng.check_order(o, p, price_hint=10.0)
        assert not allowed2
        # 但失败原因不同
        reasons = [r.reason for r in results if not r.allowed]
        reasons2 = [r.reason for r in results2 if not r.allowed]
        assert any("cannot estimate" in r for r in reasons)
        assert any("9999990" in r for r in reasons2)
