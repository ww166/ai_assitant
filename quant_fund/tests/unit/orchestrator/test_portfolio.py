"""目标组合 + 订单转换测试."""

from __future__ import annotations

from datetime import datetime

import pytest

from quant_fund.core.enums import OrderType, Side, TimeInForce
from quant_fund.core.types import Signal
from quant_fund.orchestrator.portfolio import (
    OrderTranslator, PortfolioConstructor, TargetPosition,
)


def make_signal(symbol: str, strength: float, side: Side = Side.BUY,
                dt: datetime | None = None) -> Signal:
    return Signal(
        symbol=symbol, datetime=dt or datetime(2024, 6, 1),
        side=side, strength=strength, strategy_id="test",
    )


class TestPortfolioConstructor:
    def test_construct_empty(self) -> None:
        pc = PortfolioConstructor()
        t = pc.construct([], 1_000_000.0)
        assert t.positions == []
        assert t.cash_weight == 1.0

    def test_construct_single_position(self) -> None:
        pc = PortfolioConstructor(max_single_weight=1.0)
        sigs = [make_signal("600519.SH", 0.5)]
        t = pc.construct(sigs, 1_000_000.0)
        assert len(t.positions) == 1
        assert t.positions[0].symbol == "600519.SH"
        assert t.positions[0].weight == 0.5
        assert t.cash_weight == 0.5

    def test_max_single_weight_clip(self) -> None:
        pc = PortfolioConstructor(max_single_weight=0.10)
        sigs = [make_signal("600519.SH", 1.0)]
        t = pc.construct(sigs, 1_000_000.0)
        assert t.positions[0].weight == 0.10  # clipped

    def test_min_signal_strength_filter(self) -> None:
        pc = PortfolioConstructor(min_signal_strength=0.10)
        sigs = [
            make_signal("A.SH", 0.5),
            make_signal("B.SH", 0.05),  # too weak
            make_signal("C.SH", 0.04),  # too weak
        ]
        t = pc.construct(sigs, 1_000_000.0)
        assert len(t.positions) == 1
        assert t.positions[0].symbol == "A.SH"

    def test_total_weight_capped(self) -> None:
        pc = PortfolioConstructor(max_single_weight=0.10, max_position_pct=0.50)
        sigs = [make_signal(f"S{i}.SH", 1.0) for i in range(10)]
        t = pc.construct(sigs, 1_000_000.0)
        assert t.total_weight <= 0.50 + 1e-6
        assert t.cash_weight >= 0.50 - 1e-6

    def test_long_only_filters_short(self) -> None:
        pc = PortfolioConstructor(long_only=True)
        sigs = [
            make_signal("A.SH", -0.5, side=Side.SELL),
            make_signal("B.SH", 0.3, side=Side.BUY),
        ]
        t = pc.construct(sigs, 1_000_000.0)
        assert len(t.positions) == 1
        assert t.positions[0].symbol == "B.SH"

    def test_blacklist_blocks_new_positions(self) -> None:
        pc = PortfolioConstructor()
        sigs = [
            make_signal("A.SH", 0.3),
            make_signal("B.SH", 0.4),
        ]
        t = pc.construct(sigs, 1_000_000.0,
                          blacklist={"A.SH"})
        assert len(t.positions) == 1
        assert t.positions[0].symbol == "B.SH"

    def test_blacklist_allows_existing(self) -> None:
        pc = PortfolioConstructor()
        sigs = [make_signal("A.SH", 0.5)]
        t = pc.construct(sigs, 1_000_000.0,
                          blacklist={"A.SH"},
                          existing_holdings={"A.SH"})
        assert len(t.positions) == 1
        assert t.positions[0].symbol == "A.SH"

    def test_aggregate_signals_per_symbol(self) -> None:
        pc = PortfolioConstructor(max_single_weight=1.0)
        sigs = [
            make_signal("A.SH", 0.3),
            make_signal("A.SH", 0.2),
        ]
        t = pc.construct(sigs, 1_000_000.0)
        assert len(t.positions) == 1
        assert t.positions[0].weight == 0.5

    def test_cash_weight_complement(self) -> None:
        pc = PortfolioConstructor(max_single_weight=1.0, max_position_pct=0.30)
        sigs = [make_signal("A.SH", 1.0)]
        t = pc.construct(sigs, 1_000_000.0)
        assert t.cash_weight == pytest.approx(0.70)

    def test_to_dict(self) -> None:
        pc = PortfolioConstructor()
        sigs = [make_signal("A.SH", 0.5)]
        t = pc.construct(sigs, 1_000_000.0)
        d = t.to_dict()
        assert "positions" in d
        assert "cash_weight" in d
        assert "asof" in d
        assert d["n_positions"] == 1


class TestOrderTranslator:
    def test_no_changes(self) -> None:
        ot = OrderTranslator()
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_000.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        orders = ot.translate(
            target,
            current_positions={"A.SH": 5000.0},  # 5000 * 100 = 500000
            current_prices={"A.SH": 100.0},
        )
        # 数量已匹配, 无订单
        assert orders == []

    def test_buy_order(self) -> None:
        ot = OrderTranslator()
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_000.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        orders = ot.translate(
            target,
            current_positions={},  # 空仓
            current_prices={"A.SH": 100.0},
        )
        assert len(orders) == 1
        assert orders[0].side == Side.BUY
        assert orders[0].quantity == 5000.0  # 500000/100
        assert orders[0].order_type == OrderType.MARKET

    def test_sell_order(self) -> None:
        ot = OrderTranslator()
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        # 目标空仓, 但当前有 5000 股
        target = TargetPortfolio(positions=[], cash_weight=1.0)
        orders = ot.translate(
            target,
            current_positions={"A.SH": 5000.0},
            current_prices={"A.SH": 100.0},
        )
        assert len(orders) == 1
        assert orders[0].side == Side.SELL
        assert orders[0].quantity == 5000.0

    def test_t1_restriction(self) -> None:
        """当日买入次日才能卖: last_buy == asof 时不卖."""
        ot = OrderTranslator()
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[], cash_weight=1.0)
        asof = datetime(2024, 6, 1)
        orders = ot.translate(
            target,
            current_positions={"A.SH": 5000.0},
            current_prices={"A.SH": 100.0},
            last_buy_dates={"A.SH": asof},  # 今日买入
            asof=asof,
        )
        assert orders == []

    def test_t1_allows_yesterday_buy(self) -> None:
        ot = OrderTranslator()
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[], cash_weight=1.0)
        asof = datetime(2024, 6, 2)
        orders = ot.translate(
            target,
            current_positions={"A.SH": 5000.0},
            current_prices={"A.SH": 100.0},
            last_buy_dates={"A.SH": datetime(2024, 6, 1)},  # 昨日买入
            asof=asof,
        )
        assert len(orders) == 1
        assert orders[0].side == Side.SELL

    def test_blacklist_blocks_new_buy(self) -> None:
        ot = OrderTranslator()
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_000.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        orders = ot.translate(
            target,
            current_positions={},
            current_prices={"A.SH": 100.0},
            blacklist={"A.SH"},
        )
        assert orders == []

    def test_lot_size_rounding(self) -> None:
        """数量取整到 100 的倍数."""
        ot = OrderTranslator()
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_050.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        orders = ot.translate(
            target,
            current_positions={},
            current_prices={"A.SH": 100.0},  # 500050/100 = 5000.5 -> 5000
        )
        assert len(orders) == 1
        assert orders[0].quantity == 5000.0  # 取整

    def test_min_trade_notional_skips_small_diff(self) -> None:
        ot = OrderTranslator(min_trade_notional=10_000.0)
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_000.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        # 已经有 4990 股 -> 差 10 股 = 1000 元 < 10000 -> 跳过
        orders = ot.translate(
            target,
            current_positions={"A.SH": 4990.0},
            current_prices={"A.SH": 100.0},
        )
        assert orders == []

    def test_no_price_skips(self) -> None:
        ot = OrderTranslator()
        target_pos = TargetPosition(
            symbol="A.SH", weight=0.5, side=Side.BUY, notional=500_000.0
        )
        from quant_fund.orchestrator.portfolio import TargetPortfolio
        target = TargetPortfolio(positions=[target_pos], cash_weight=0.5)
        orders = ot.translate(
            target,
            current_positions={},
            current_prices={},  # 没有价格
        )
        assert orders == []
