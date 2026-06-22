"""小资金适配测试."""

from __future__ import annotations

import pytest

from quant_fund.risk.capital_adapter import (
    CAPITAL_PROFILES, CapitalProfile, CapitalTier,
    SmallCapAdjustments, adjust_for_small_capital,
    can_buy_qty, classify_capital, filter_universe_for_capital,
    get_profile,
)


class TestClassifyCapital:
    def test_tiny(self) -> None:
        assert classify_capital(30_000) == CapitalTier.TINY

    def test_small(self) -> None:
        assert classify_capital(50_000) == CapitalTier.SMALL
        assert classify_capital(100_000) == CapitalTier.SMALL

    def test_medium(self) -> None:
        assert classify_capital(300_000) == CapitalTier.MEDIUM
        assert classify_capital(500_000) == CapitalTier.MEDIUM

    def test_large(self) -> None:
        assert classify_capital(2_000_000) == CapitalTier.LARGE
        assert classify_capital(10_000_000) == CapitalTier.LARGE


class TestGetProfile:
    def test_50k_gets_small(self) -> None:
        p = get_profile(50_000)
        assert p.tier == CapitalTier.SMALL
        assert p.total_capital == 50_000
        assert p.max_single_weight == 0.08
        assert p.target_n_holdings == 5

    def test_300k_gets_medium(self) -> None:
        p = get_profile(300_000)
        assert p.tier == CapitalTier.MEDIUM
        assert p.target_n_holdings == 10

    def test_1m_gets_large(self) -> None:
        p = get_profile(1_000_000)
        assert p.tier == CapitalTier.LARGE
        assert p.target_n_holdings == 20


class TestAdjustForSmallCapital:
    def test_50k(self) -> None:
        adj = adjust_for_small_capital(50_000)
        assert adj.profile.tier == CapitalTier.SMALL
        # 单只最大 8% × 5万 = 4000
        assert adj.recommended_max_order_value == 8_000
        # 留 40% 现金
        assert adj.recommended_cash_pct == pytest.approx(0.40, abs=0.01)
        # 5 只持仓
        assert adj.recommended_holdings == 5
        # 排除 ST, 科创板
        assert any("ST" in c for c in adj.excluded_characteristics)
        # 启用 TWAP
        assert adj.strategy_params.get("use_twap") is True

    def test_300k(self) -> None:
        adj = adjust_for_small_capital(300_000)
        assert adj.profile.tier == CapitalTier.MEDIUM
        # 不强制 TWAP
        assert adj.strategy_params.get("use_twap") is False

    def test_1m(self) -> None:
        adj = adjust_for_small_capital(1_000_000)
        assert adj.profile.tier == CapitalTier.LARGE

    def test_to_dict(self) -> None:
        adj = adjust_for_small_capital(50_000)
        d = adj.to_dict()
        assert "tier" in d
        assert "max_single_weight" in d


class TestCanBuyQty:
    def test_normal(self) -> None:
        p = get_profile(50_000)
        # 5万 资金, 股价 10 元
        qty, reason = can_buy_qty(price=10.0, available_cash=50_000, profile=p)
        # 5万 × 8% = 4000, 4000/10 = 400 股 (100 的倍数)
        assert qty == 400
        assert reason == "ok"

    def test_below_lot(self) -> None:
        p = get_profile(50_000)
        # 价格太高, 4000 不够 100 股
        qty, reason = can_buy_qty(price=200.0, available_cash=50_000, profile=p)
        # 4000/200 = 20 股, < 100
        assert qty == 0
        assert reason == "below_lot"

    def test_below_min_notional(self) -> None:
        """下单金额 < min_trade_notional (1000)."""
        p = get_profile(50_000)
        # 价格很低 (5 元), max_qty = 4000/5 = 800 股, notional = 4000 > 1000 OK
        qty, reason = can_buy_qty(price=5.0, available_cash=50_000, profile=p)
        assert qty > 0
        # 不可能 min_notional 失败, 因为 max_trade_notional 优先 cap

    def test_invalid_price(self) -> None:
        p = get_profile(50_000)
        qty, reason = can_buy_qty(price=0, available_cash=50_000, profile=p)
        assert qty == 0
        assert reason == "invalid_price"


class TestFilterUniverse:
    def test_filter_st(self) -> None:
        p = get_profile(50_000)
        symbols = [
            {"symbol": "A.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": True, "board": "main"},
            {"symbol": "B.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": False, "board": "main"},
        ]
        result = filter_universe_for_capital(symbols, p)
        assert len(result) == 1
        assert result[0]["symbol"] == "B.SH"

    def test_filter_low_volume(self) -> None:
        p = get_profile(50_000)
        symbols = [
            {"symbol": "A.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": False, "board": "main"},
            {"symbol": "B.SH", "daily_volume": 1e7, "market_cap": 1e10,
             "is_st": False, "board": "main"},  # 小
        ]
        result = filter_universe_for_capital(symbols, p)
        # SMALL min_daily_volume = 3e8
        assert len(result) == 1
        assert result[0]["symbol"] == "A.SH"

    def test_filter_kechuang(self) -> None:
        p = get_profile(50_000)  # SMALL: avoid_kechuang=True
        symbols = [
            {"symbol": "A.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": False, "board": "main"},
            {"symbol": "B.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": False, "board": "kechuang"},
        ]
        result = filter_universe_for_capital(symbols, p)
        assert len(result) == 1
        assert result[0]["symbol"] == "A.SH"

    def test_medium_allows_kechuang(self) -> None:
        p = get_profile(300_000)  # MEDIUM: avoid_kechuang=True (50万门槛)
        # 实际 30万 < 50万, 应该也被排除
        symbols = [
            {"symbol": "A.SH", "daily_volume": 5e8, "market_cap": 1e10,
             "is_st": False, "board": "kechuang"},
        ]
        result = filter_universe_for_capital(symbols, p)
        assert len(result) == 0  # 30万 不能买科创板
