"""Tests for portfolio, risk, execution, and backtest components."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest

from quant_fund.core.enums import OrderType, Side
from quant_fund.core.types import Bar, Fill, Order
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.portfolio.sizing import (
    annual_vol, clip_lot_size, equal_weight_size, fixed_fraction_size,
    fractional_kelly, kelly_fraction, vol_target_size,
)
from quant_fund.risk.engine import RiskEngine
from quant_fund.risk.kill_switch import KillReason, KillSwitch
from quant_fund.risk.limits import RiskLimits, RiskCheckResult


def _dt(year: int = 2024, month: int = 1, day: int = 2,
        hour: int = 0) -> datetime:
    return datetime(year, month, day, hour)


def _market_order(symbol: str, qty: int, side: Side = Side.BUY,
                  dt: datetime | None = None) -> Order:
    return Order(
        client_order_id=f"C-{symbol}-{qty}",
        symbol=symbol, side=side, order_type=OrderType.MARKET, quantity=qty,
        created_at=dt or _dt(),
    )


def _limit_order(symbol: str, qty: int, price: float, side: Side = Side.BUY,
                 dt: datetime | None = None) -> Order:
    return Order(
        client_order_id=f"C-{symbol}-{qty}-{price}",
        symbol=symbol, side=side, order_type=OrderType.LIMIT,
        quantity=qty, price=price,
        created_at=dt or _dt(),
    )


class TestSizing:
    def test_kelly_basic(self) -> None:
        f = kelly_fraction(0.6, 2.0)
        assert f == pytest.approx(0.4, abs=1e-6)

    def test_kelly_zero_winrate(self) -> None:
        assert kelly_fraction(0, 2.0) == 0.0

    def test_kelly_negative_returns(self) -> None:
        assert kelly_fraction(0.3, 1.0) == 0.0

    def test_fractional_kelly(self) -> None:
        f = fractional_kelly(0.6, 2.0, fraction=0.25)
        assert f == pytest.approx(0.1, abs=1e-6)

    def test_vol_target_size(self) -> None:
        size = vol_target_size(0.20, 0.40, 1_000_000, 10)
        assert size == pytest.approx(10_000, abs=1)  # capped at 10% (default max_position_pct)

    def test_vol_target_size_zero_vol(self) -> None:
        assert vol_target_size(0.20, 0, 1_000_000, 10) == 0.0

    def test_equal_weight(self) -> None:
        size = equal_weight_size(10, 1_000_000, 50)
        assert size == pytest.approx(2_000, abs=1)

    def test_fixed_fraction(self) -> None:
        size = fixed_fraction_size(1_000_000, 0.10, 50)
        assert size == pytest.approx(2_000, abs=1)

    def test_clip_lot_size(self) -> None:
        assert clip_lot_size(250) == 200
        assert clip_lot_size(100) == 100
        assert clip_lot_size(99) == 0
        assert clip_lot_size(100.5) == 100


class TestPortfolio:
    def test_initial_state(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        assert p.cash == Decimal("1000000")
        assert p.equity() == Decimal("1000000")
        assert p.total_pnl() == Decimal(0)
        assert p.market_value() == Decimal(0)

    def test_buy_creates_position(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        fill = Fill("C1", "X.SH", Side.BUY, 100, 10.0, Decimal(5.0), _dt())
        p.apply_fill(fill)
        assert p.cash == Decimal("1000000") - Decimal("1000") - Decimal("5")
        assert "X.SH" in p.positions
        assert p.positions["X.SH"].quantity == 100

    def test_sell_closes_position(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        p.apply_fill(Fill("C1", "X.SH", Side.BUY, 100, 10.0, Decimal(5.0), _dt()))
        p.apply_fill(Fill("C2", "X.SH", Side.SELL, 100, 11.0, Decimal(5.0), _dt()))
        assert not p.has_position("X.SH")
        assert p.realized_pnl() == Decimal("100")

    def test_equity_with_unrealized(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        p.apply_fill(Fill("C1", "X.SH", Side.BUY, 100, 10.0, Decimal(0), _dt()))
        p.update_market_prices({"X.SH": 11.0})
        assert p.equity() == Decimal("1000000") + Decimal("100")

    def test_snapshot(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        p.snapshot(_dt(2024, 1, 1))
        p.snapshot(_dt(2024, 1, 2))
        eq = p.equity_series()
        assert len(eq) == 2

    def test_exposure(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        p.apply_fill(Fill("C1", "X.SH", Side.BUY, 100, 10.0, Decimal(0), _dt()))
        p.apply_fill(Fill("C2", "Y.SH", Side.SELL, 100, 20.0, Decimal(0), _dt()))
        p.update_market_prices({"X.SH": 10.0, "Y.SH": 20.0})
        assert p.total_exposure() == Decimal("3000")
        assert p.net_exposure() == Decimal("-1000")

    def test_to_dict(self) -> None:
        p = Portfolio(initial_cash=1_000_000)
        d = p.to_dict()
        assert d["initial_cash"] == 1_000_000
        assert d["n_positions"] == 0


class TestPaperBroker:
    def _make_portfolio(self) -> Portfolio:
        return Portfolio(initial_cash=1_000_000)

    def test_submit_market_order(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, slippage_bps=0, slippage_random_bps=0)
        order = _market_order("X.SH", 100)
        broker.submit_order(order)
        fill = broker.fill_order(order, 10.0, _dt())
        assert fill is not None
        assert fill.price == 10.0
        assert pf.position("X.SH").quantity == 100

    def test_slippage_buy_increases_price(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, slippage_bps=10, slippage_random_bps=0)
        order = _market_order("X.SH", 100)
        broker.submit_order(order)
        fill = broker.fill_order(order, 10.0, _dt())
        assert fill is not None
        assert fill.price > 10.0

    def test_limit_not_marketable(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf)
        # BUY LIMIT at 9.0 with market 10.0: not marketable
        order = _limit_order("X.SH", 100, 9.0)
        broker.submit_order(order)
        fill = broker.fill_order(order, 10.0, _dt())
        assert fill is None

    def test_limit_marketable(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, slippage_bps=0, slippage_random_bps=0)
        # BUY LIMIT at 10.5 with market 10.0: marketable, fill at 10.5
        order = _limit_order("X.SH", 100, 10.5)
        broker.submit_order(order)
        fill = broker.fill_order(order, 10.0, _dt())
        assert fill is not None
        assert fill.price == 10.5

    def test_lot_size_validation(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf)
        order = _market_order("X.SH", 150)
        with pytest.raises(Exception, match="multiple of"):
            broker.submit_order(order)

    def test_t_plus_one(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, t_plus_one=True, slippage_bps=0,
                             slippage_random_bps=0)
        dt = _dt()
        order1 = _market_order("X.SH", 100, dt=dt)
        broker.submit_order(order1)
        broker.fill_order(order1, 10.0, dt)
        order2 = _market_order("X.SH", 100, Side.SELL, dt=dt)
        with pytest.raises(Exception, match="T\\+1"):
            broker.submit_order(order2)

    def test_commission_min(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, commission_rate=0.0001, commission_min=5.0,
                              slippage_bps=0, slippage_random_bps=0)
        order = _market_order("X.SH", 100)
        broker.submit_order(order)
        fill = broker.fill_order(order, 10.0, _dt())
        assert fill is not None
        assert fill.commission == Decimal("5")

    def test_stamp_tax_on_sell(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf, commission_min=0, slippage_bps=0,
                              slippage_random_bps=0, stamp_tax_rate=0.001)
        dt1 = _dt(2024, 1, 2)
        order1 = _market_order("X.SH", 100, dt=dt1)
        broker.submit_order(order1)
        broker.fill_order(order1, 10.0, dt1)
        dt2 = _dt(2024, 1, 3)
        order2 = _market_order("X.SH", 100, Side.SELL, dt=dt2)
        broker.submit_order(order2)
        fill = broker.fill_order(order2, 11.0, dt2)
        assert fill is not None
        # 11 * 100 = 1100, stamp = 1.1
        assert fill.commission == Decimal("1.43")  # 1.1 stamp + 0.33 commission

    def test_cancel(self) -> None:
        pf = self._make_portfolio()
        broker = PaperBroker(pf)
        order = _market_order("X.SH", 100)
        broker.submit_order(order)
        assert broker.cancel_order(order.client_order_id)
        assert order.status.value == "CANCELLED"


class TestRiskLimits:
    def test_pass_basic_order(self) -> None:
        limits = RiskLimits(max_position_pct=0.5, max_order_value_cny=1_000_000)
        pf = Portfolio(initial_cash=1_000_000)
        order = _limit_order("X.SH", 100, 10.0)
        results = limits.check_order(order, pf, peak_equity=1_000_000)
        assert all(r.allowed for r in results)

    def test_reject_large_order(self) -> None:
        limits = RiskLimits(max_order_value_cny=10_000)
        pf = Portfolio(initial_cash=1_000_000)
        order = _limit_order("X.SH", 100, 200.0)  # 20K notional
        results = limits.check_order(order, pf, peak_equity=1_000_000)
        assert any(not r.allowed for r in results)
        reject = next(r for r in results if not r.allowed)
        assert "max_order_value" in reject.limit_name

    def test_reject_position_too_large(self) -> None:
        limits = RiskLimits(max_position_pct=0.10, max_order_value_cny=10_000_000)
        pf = Portfolio(initial_cash=1_000_000)
        order = _limit_order("X.SH", 100, 2000.0)  # 200K, 20% of equity
        results = limits.check_order(order, pf, peak_equity=1_000_000)
        assert any(not r.allowed for r in results)
        reject = next(r for r in results if not r.allowed)
        assert "max_position_pct" in reject.limit_name

    def test_reject_drawdown(self) -> None:
        limits = RiskLimits(max_drawdown_pct=0.10)
        pf = Portfolio(initial_cash=1_000_000)
        # Force a drawdown by buying and dropping 50%
        pf.apply_fill(Fill("C1", "X.SH", Side.BUY, 10000, 100.0, Decimal(0), _dt()))
        pf.update_market_prices({"X.SH": 50.0})  # 50% drop on 1M = 500K loss
        order = _limit_order("X.SH", 100, 10.0)
        results = limits.check_order(order, pf, peak_equity=1_000_000)
        assert any(not r.allowed for r in results)
        reject = next(r for r in results if not r.allowed)
        assert "drawdown" in reject.limit_name or "position" in reject.limit_name


class TestKillSwitch:
    def test_engages_on_drawdown(self) -> None:
        ks = KillSwitch(drawdown_threshold=0.10)
        assert not ks.is_engaged
        ks.check_and_maybe_engage(current_drawdown=0.15)
        assert ks.is_engaged
        assert ks.reason == KillReason.DRAWDOWN

    def test_consecutive_violations(self) -> None:
        ks = KillSwitch(consecutive_violations_threshold=3)
        ks.record_violation()
        ks.record_violation()
        assert not ks.is_engaged
        ks.record_violation()
        assert ks.is_engaged
        assert ks.reason == KillReason.CONSECUTIVE_VIOLATIONS

    def test_disengage(self) -> None:
        ks = KillSwitch()
        ks.engage(KillReason.MANUAL, "test")
        assert ks.is_engaged
        ks.disengage()
        assert not ks.is_engaged

    def test_assert_not_engaged(self) -> None:
        from quant_fund.core.exceptions import KillSwitchTriggered
        ks = KillSwitch()
        ks.engage(KillReason.MANUAL)
        with pytest.raises(KillSwitchTriggered):
            ks.assert_not_engaged()


class TestRiskEngine:
    def test_basic_pass(self) -> None:
        limits = RiskLimits()
        ks = KillSwitch(enabled=False)
        eng = RiskEngine(limits, ks, peak_equity=1_000_000)
        pf = Portfolio(initial_cash=1_000_000)
        order = _limit_order("X.SH", 100, 10.0)
        allowed, _ = eng.check_order(order, pf)
        assert allowed

    def test_kill_switch_blocks(self) -> None:
        limits = RiskLimits()
        ks = KillSwitch()
        ks.engage(KillReason.MANUAL)
        eng = RiskEngine(limits, ks, peak_equity=1_000_000)
        pf = Portfolio(initial_cash=1_000_000)
        order = _limit_order("X.SH", 100, 10.0)
        allowed, results = eng.check_order(order, pf)
        assert not allowed
        assert results[0].limit_name == "kill_switch"
