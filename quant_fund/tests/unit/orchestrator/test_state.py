"""Orchestrator state 单元测试."""

from __future__ import annotations

import json
import tempfile
from datetime import date, datetime
from pathlib import Path

import pytest

from quant_fund.orchestrator.state import (
    OrchestratorState, RunRecord, StrategyRecord, state_path_default,
)


class TestStrategyRecord:
    def test_construction(self) -> None:
        rec = StrategyRecord(name="trend_following")
        assert rec.name == "trend_following"
        assert rec.cum_signals == 0
        assert rec.daily_returns == []

    def test_to_from_dict(self) -> None:
        rec = StrategyRecord(
            name="x", last_signal_count=10, cum_signals=100,
            daily_returns=[0.01, -0.02, 0.03], sharpe=1.5, max_drawdown=0.1,
            last_update="2024-06-01T00:00:00",
        )
        d = rec.to_dict()
        rec2 = StrategyRecord.from_dict(d)
        assert rec2.name == rec.name
        assert rec2.cum_signals == rec.cum_signals
        assert rec2.sharpe == pytest.approx(rec.sharpe)


class TestRunRecord:
    def test_roundtrip(self) -> None:
        r = RunRecord(
            run_date="2024-06-01", run_at="2024-06-01T10:00:00",
            n_strategies=5, n_signals=50, n_orders=10,
            regime="BULL", macro_regime="RISK_ON", notes="ok",
        )
        d = r.to_dict()
        r2 = RunRecord.from_dict(d)
        assert r2.regime == "BULL"
        assert r2.macro_regime == "RISK_ON"


class TestOrchestratorState:
    def test_default_state(self) -> None:
        s = OrchestratorState()
        assert s.last_run_date == ""
        assert s.total_runs == 0
        assert s.strategies == {}

    def test_record_strategy_run(self) -> None:
        s = OrchestratorState()
        s.record_strategy_run("strat_a", signal_count=5, daily_return=0.01)
        assert "strat_a" in s.strategies
        assert s.strategies["strat_a"].last_signal_count == 5
        assert s.strategies["strat_a"].cum_signals == 5
        # Sharpe 需要 ≥ 5 个样本
        for r in [0.02, -0.01, 0.03, -0.02, 0.01]:
            s.record_strategy_run("strat_a", signal_count=0, daily_return=r)
        assert len(s.strategies["strat_a"].daily_returns) == 6
        # 至少被计算过
        assert s.strategies["strat_a"].max_drawdown >= 0

    def test_record_run(self) -> None:
        s = OrchestratorState()
        s.record_run(
            date(2024, 6, 1), n_strategies=5, n_signals=50, n_orders=10,
            regime="BULL", macro_regime="RISK_ON",
        )
        assert s.last_run_date == "2024-06-01"
        assert s.total_runs == 1
        assert len(s.history) == 1
        assert s.history[0].regime == "BULL"

    def test_save_and_load(self, tmp_path: Path) -> None:
        p = tmp_path / "state.json"
        s = OrchestratorState()
        s.record_strategy_run("a", 5)
        s.record_run(date(2024, 6, 1), 5, 50, 10, "BULL", "RISK_ON")
        s.last_target = {"600519.SH": 0.1}
        s.last_orders = [{"symbol": "600519.SH", "side": "BUY", "quantity": 100}]
        s.save(p)

        assert p.exists()
        s2 = OrchestratorState.load(p)
        assert s2.total_runs == 1
        assert "a" in s2.strategies
        assert s2.last_target == {"600519.SH": 0.1}
        assert len(s2.last_orders) == 1

    def test_load_missing_returns_empty(self, tmp_path: Path) -> None:
        s = OrchestratorState.load(tmp_path / "nonexistent.json")
        assert s.total_runs == 0

    def test_load_corrupted_returns_empty(self, tmp_path: Path) -> None:
        p = tmp_path / "corrupt.json"
        p.write_text("{ not valid json")
        s = OrchestratorState.load(p)
        assert s.total_runs == 0
        # 应备份
        bak = p.with_suffix(p.suffix + ".bak")
        assert bak.exists()

    def test_history_capped_at_200(self) -> None:
        s = OrchestratorState()
        for i in range(250):
            s.record_run(date(2024, 1, 1), 1, 1, 1, "X", "Y")
        assert len(s.history) == 200

    def test_state_path_default(self) -> None:
        p = state_path_default()
        assert p.name == "orchestrator_state.json"
