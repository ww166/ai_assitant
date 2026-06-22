"""DailyCycle 单元测试 (mock 数据, 不需要网络)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
from quant_fund.orchestrator.portfolio import TargetPortfolio


def _make_index_df(n: int = 100) -> pd.DataFrame:
    """构造模拟指数日线 (默认 100 天横盘)."""
    import numpy as np
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = 3000 + np.cumsum(np.random.randn(n) * 5)
    return pd.DataFrame({
        "open": prices, "high": prices + 10,
        "low": prices - 10, "close": prices,
        "volume": [1e8] * n,
    }, index=dates)


def _make_stock_df(n: int = 100) -> pd.DataFrame:
    import numpy as np
    np.random.seed(7)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = 100 + np.cumsum(np.random.randn(n) * 1)
    return pd.DataFrame({
        "open": prices, "high": prices + 1,
        "low": prices - 1, "close": prices,
        "volume": [1e6] * n,
    }, index=dates)


class TestDailyCycleUnit:
    def test_construct(self) -> None:
        dc = DailyCycle()
        assert dc.config is not None
        assert dc.state.total_runs >= 0

    def test_run_skips_on_kill_switch(self, tmp_path, monkeypatch) -> None:
        from quant_fund.ops.override import (
            Blacklist, KillSwitch, OverrideController,
        )
        from quant_fund.risk.kill_switch import KillSwitch as RealKS
        # 强制 kill switch engaged
        ks = RealKS(is_engaged=True, reason=__import__("quant_fund.risk.kill_switch", fromlist=["KillReason"]).KillReason.MANUAL, message="test")
        # mock 一下 load, 让它返回 engaged 的
        def fake_load(path):
            return ks
        monkeypatch.setattr(RealKS, "load", classmethod(lambda cls, path: ks))

        # override state 要让 is_paused 返回 False
        bl = Blacklist()
        from quant_fund.ops.alerter import Alerter
        ctrl = OverrideController(
            kill_switch=ks, blacklist=bl, alerter=Alerter(),
            audit_log_path=str(tmp_path / "audit.log"),
        )
        dc = DailyCycle()
        res = dc.run(asof=datetime(2024, 6, 1), override=ctrl)
        assert res.ok is False
        assert "kill_switch_engaged" in res.skipped

    def test_run_with_mocks(self, monkeypatch) -> None:
        """完全 mock 数据源, 跑通整个 cycle."""
        # mock index bars
        idx_df = _make_index_df(100)
        stock_df = _make_stock_df(100)
        symbols = ["600519.SH", "000001.SZ"]
        stock_bars = {sym: stock_df.copy() for sym in symbols}

        dc = DailyCycle(DailyCycleConfig(
            universe_name="hs300",
            enable_macro=False,
            enable_compliance=True,
        ))

        # mock data loaders
        dc._load_universe = lambda: symbols  # type: ignore
        dc._load_index_bars = lambda: idx_df  # type: ignore
        dc._load_stock_bars = lambda syms: stock_bars  # type: ignore
        # 简化策略: 全部产出 1 个 BUY signal
        from quant_fund.strategies.base import Strategy

        class MockStrat(Strategy):
            def __init__(self, name="mock_strat", sig_sym="600519.SH"):
                super().__init__()
                self.name = name
                self.sig_sym = sig_sym
            def on_bars(self, bars_by_symbol, current_time):
                return [Signal(
                    symbol=self.sig_sym, datetime=current_time,
                    side=Side.BUY, strength=0.3, strategy_id=self.name,
                )]

        strats = [
            MockStrat(name="mock_a"),
            MockStrat(name="mock_b"),
            MockStrat(name="mock_c"),
        ]
        res = dc.run(asof=datetime(2024, 6, 1), strategies=strats)
        assert res.ok
        assert res.n_strategies == 3
        # 3 个策略都 signal 600519.SH -> combiner 后 1 个 combined signal
        assert res.n_signals_combined >= 1
        assert res.regime in ("BULL", "BEAR", "SIDEWAYS", "CRASH")
        assert res.target is not None
        # 至少生成 1 个订单
        assert res.n_orders >= 1

    def test_run_records_state(self, monkeypatch, tmp_path) -> None:
        """Cycle 完成后 state 被持久化."""
        idx_df = _make_index_df(100)
        stock_df = _make_stock_df(100)
        symbols = ["600519.SH"]
        stock_bars = {"600519.SH": stock_df.copy()}

        dc = DailyCycle(DailyCycleConfig(
            enable_macro=False, enable_compliance=False,
        ))

        dc._load_universe = lambda: symbols
        dc._load_index_bars = lambda: idx_df
        dc._load_stock_bars = lambda syms: stock_bars

        from quant_fund.strategies.base import Strategy
        class MockStrat(Strategy):
            name = "mock_a"
            def on_bars(self, bars_by_symbol, current_time):
                return []
        res = dc.run(asof=datetime(2024, 6, 1), strategies=[MockStrat()])
        assert res.ok
        # state 应该被更新
        assert dc.state.last_run_date == "2024-06-01"
        assert dc.state.total_runs >= 1
        assert "mock_a" in dc.state.strategies

    def test_pause_short_circuits(self, tmp_path) -> None:
        from quant_fund.ops.override import (
            Blacklist, KillSwitch, OverrideController,
        )
        from quant_fund.ops.alerter import Alerter
        from quant_fund.risk.kill_switch import KillSwitch
        # kill switch OK, 但 pause=True
        ks = KillSwitch()
        bl = Blacklist()
        ctrl = OverrideController(
            kill_switch=ks, blacklist=bl, alerter=Alerter(),
            audit_log_path=str(tmp_path / "audit.log"),
        )
        ctrl.pause(reason="test pause")

        dc = DailyCycle()
        res = dc.run(asof=datetime(2024, 6, 1), override=ctrl)
        assert res.ok is False
        assert "system_paused" in res.skipped


@pytest.mark.integration
class TestDailyCycleRealData:
    """真实网络拉取的端到端测试 (需要网络)."""

    def test_run_end_to_end(self) -> None:
        """完整真实数据 cycle."""
        dc = DailyCycle(DailyCycleConfig(
            skip_on_quality_error=True,
            enable_macro=False,  # macro 需要另外的源, 暂关
            enable_compliance=True,
        ))
        res = dc.run(asof=datetime(2024, 6, 1))
        # 端到端应该成功
        assert res.ok
        assert res.n_strategies > 0
        assert res.regime != "UNKNOWN"
        assert res.target is not None
        # state 持久化
        assert dc.state.last_run_date == "2024-06-01"
