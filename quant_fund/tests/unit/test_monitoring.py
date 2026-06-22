"""Tests for the monitoring system."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from quant_fund.monitoring.dashboard.app import create_app
from quant_fund.monitoring.state import (AppState, get_state, reset_state)
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.risk.kill_switch import KillSwitch


@pytest.fixture
def state() -> AppState:
    reset_state()
    return get_state()


@pytest.fixture
def client(state: AppState) -> TestClient:
    app = create_app(state)
    return TestClient(app)


class TestAppState:
    def test_initial_state(self, state: AppState) -> None:
        s = state.summary()
        assert s["equity"] == 0
        assert s["cash"] == 0
        assert s["n_positions"] == 0

    def test_set_portfolio(self, state: AppState) -> None:
        p = Portfolio(initial_cash=1_000_000)
        state.set_portfolio(p)
        s = state.summary()
        assert s["cash"] == 1_000_000
        assert s["equity"] == 1_000_000

    def test_set_kill_switch(self, state: AppState) -> None:
        ks = KillSwitch()
        state.set_kill_switch(ks)
        assert state.summary()["kill_switch_engaged"] is False
        ks.engage(__import__("quant_fund.risk.kill_switch",
                              fromlist=["KillReason"]).KillReason.MANUAL)
        assert state.summary()["kill_switch_engaged"] is True

    def test_add_alert(self, state: AppState) -> None:
        state.add_alert("WARNING", "TEST", "test alert", {"k": 1})
        alerts = state.alerts_recent()
        assert len(alerts) == 1
        assert alerts[0]["code"] == "TEST"

    def test_alerts_capped(self, state: AppState) -> None:
        state._max_alerts = 5
        for i in range(10):
            state.add_alert("INFO", f"A{i}", "msg")
        assert len(state.alerts) == 5

    def test_equity_snapshot(self, state: AppState) -> None:
        state.add_equity_snapshot({"datetime": "2024-01-01", "equity": 1_000_000})
        state.add_equity_snapshot({"datetime": "2024-01-02", "equity": 1_010_000})
        assert len(state.equity_curve()) == 2

    def test_positions(self, state: AppState) -> None:
        from datetime import datetime
        from decimal import Decimal
        from quant_fund.core.types import Fill
        from quant_fund.core.enums import Side
        p = Portfolio(initial_cash=1_000_000)
        p.apply_fill(Fill("C1", "X.SH", Side.BUY, 100, 10.0, Decimal(0), datetime.now()))
        state.set_portfolio(p)
        positions = state.positions()
        assert len(positions) == 1
        assert positions[0]["symbol"] == "X.SH"

    def test_recent_fills(self, state: AppState) -> None:
        for i in range(10):
            state.add_fill({"id": i, "qty": 100 * i})
        fills = state.recent_fills(n=5)
        assert len(fills) == 5


class TestDashboard:
    def test_health(self, client: TestClient) -> None:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    def test_summary(self, client: TestClient) -> None:
        r = client.get("/api/summary")
        assert r.status_code == 200
        d = r.json()
        assert "equity" in d
        assert "cash" in d

    def test_positions_empty(self, client: TestClient) -> None:
        r = client.get("/api/positions")
        assert r.status_code == 200
        assert r.json() == []

    def test_equity_empty(self, client: TestClient) -> None:
        r = client.get("/api/equity")
        assert r.status_code == 200
        assert r.json() == []

    def test_fills(self, client: TestClient) -> None:
        r = client.get("/api/fills")
        assert r.status_code == 200
        assert r.json() == []

    def test_alerts(self, client: TestClient) -> None:
        r = client.get("/api/alerts")
        assert r.status_code == 200
        assert r.json() == []

    def test_backtests_empty(self, client: TestClient) -> None:
        r = client.get("/api/backtests")
        assert r.status_code == 200
        assert r.json() == {}

    def test_backtest_not_found(self, client: TestClient) -> None:
        r = client.get("/api/backtest/nonexistent")
        assert r.status_code == 404

    def test_reset_kill_switch(self, client: TestClient) -> None:
        r = client.post("/api/reset_kill_switch")
        assert r.status_code == 200
        assert r.json()["ok"] is True

    def test_index_html(self, client: TestClient) -> None:
        r = client.get("/")
        assert r.status_code == 200
        assert "Quant Fund Dashboard" in r.text


class TestScheduler:
    def test_scheduler_lifecycle(self) -> None:
        from quant_fund.scheduling.scheduler import JobScheduler
        from unittest.mock import MagicMock
        pipeline = MagicMock()
        sch = JobScheduler(pipeline)
        sch.start()
        sch.add_cron_job("test", lambda: 1, cron="0 0 * * *")
        jobs = sch.list_jobs()
        assert any(j["name"] == "test" for j in jobs)
        sch.shutdown()

    def test_invalid_cron(self) -> None:
        from quant_fund.scheduling.scheduler import JobScheduler
        from unittest.mock import MagicMock
        pipeline = MagicMock()
        sch = JobScheduler(pipeline)
        with pytest.raises(ValueError, match="5 fields"):
            sch.add_cron_job("bad", lambda: 1, cron="* * *")

    def test_interval_job(self) -> None:
        from quant_fund.scheduling.scheduler import JobScheduler
        from unittest.mock import MagicMock
        pipeline = MagicMock()
        sch = JobScheduler(pipeline)
        sch.add_interval_job("tick", lambda: 1, seconds=30)
        jobs = sch.list_jobs()
        assert any(j["name"] == "tick" for j in jobs)


class TestCalendar:
    def test_n_trading_days_2024(self) -> None:
        from quant_fund.data.calendar import TradingCalendar
        cal = TradingCalendar()
        n = cal.n_trading_days(__import__("datetime").date(2024, 1, 1),
                                __import__("datetime").date(2024, 12, 31))
        # 2024 had 245 trading days in mainland China
        assert 240 <= n <= 250


class TestOrchestratorAPI:
    """Orchestrator + Override HTTP endpoints."""

    def test_orchestrator_status(self, client: TestClient) -> None:
        r = client.get("/api/orchestrator/status")
        assert r.status_code == 200
        d = r.json()
        assert "last_run_date" in d
        assert "strategies" in d
        assert "regime_history" in d
        assert "total_runs" in d

    def test_orchestrator_strategies(self, client: TestClient) -> None:
        r = client.get("/api/orchestrator/strategies")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_orchestrator_history(self, client: TestClient) -> None:
        r = client.get("/api/orchestrator/history?n=5")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_override_status(self, client: TestClient) -> None:
        r = client.get("/api/override/status")
        assert r.status_code == 200
        d = r.json()
        assert "kill_switch_engaged" in d
        assert "paused" in d
        assert "blacklist_size" in d
        assert d["kill_switch_engaged"] is False  # default

    def test_override_pause_resume(self, client: TestClient) -> None:
        r = client.post("/api/override/pause?reason=test_pause")
        assert r.status_code == 200
        assert r.json()["paused"] is True
        # 检查 status
        r = client.get("/api/override/status")
        assert r.json()["paused"] is True
        # 恢复
        r = client.post("/api/override/resume")
        assert r.status_code == 200
        assert r.json()["paused"] is False

    def test_override_blacklist_add_remove(self, client: TestClient) -> None:
        r = client.post("/api/override/blacklist",
                          json={"symbol": "TEST.SH", "reason": "test", "days": 1})
        assert r.status_code == 200
        assert r.json()["ok"] is True
        # 查看
        r = client.get("/api/override/blacklist")
        assert r.status_code == 200
        d = r.json()
        assert "TEST.SH" in d
        # 移除
        r = client.delete("/api/override/blacklist/TEST.SH")
        assert r.status_code == 200
        r = client.get("/api/override/blacklist")
        assert "TEST.SH" not in r.json()

    def test_override_blacklist_permanent(self, client: TestClient) -> None:
        """days=0 表示永不过期."""
        r = client.post("/api/override/blacklist",
                          json={"symbol": "PERM.SH", "reason": "permanent", "days": 0})
        assert r.status_code == 200
        d = r.json()
        assert d["until"] is None  # 永不过期
        # 清理
        client.delete("/api/override/blacklist/PERM.SH")

    def test_override_stop_disengage(self, client: TestClient) -> None:
        # 触发 stop
        r = client.post("/api/override/stop?reason=test_stop")
        assert r.status_code == 200
        assert r.json()["engaged"] is True
        # 检查 status
        r = client.get("/api/override/status")
        assert r.json()["kill_switch_engaged"] is True
        # 解除
        r = client.post("/api/override/kill_switch/disengage")
        assert r.status_code == 200
        assert r.json()["engaged"] is False
        # 再次检查
        r = client.get("/api/override/status")
        assert r.json()["kill_switch_engaged"] is False


class TestHealthAPI:
    """Health + Recovery HTTP endpoints."""

    def test_health_overall(self, client: TestClient) -> None:
        r = client.get("/api/health/overall")
        assert r.status_code == 200
        d = r.json()
        assert "status" in d
        assert "is_healthy" in d
        assert "components" in d

    def test_health_all(self, client: TestClient) -> None:
        r = client.get("/api/health/all")
        assert r.status_code == 200
        d = r.json()
        # 至少有 akshare + state_file + kill_switch 等
        assert "akshare" in d or "state_file" in d

    def test_health_one(self, client: TestClient) -> None:
        r = client.get("/api/health/state_file")
        assert r.status_code == 200
        d = r.json()
        assert d["name"] == "state_file"

    def test_health_one_not_found(self, client: TestClient) -> None:
        r = client.get("/api/health/nonexistent_check_xyz")
        assert r.status_code == 404

    def test_health_alerts(self, client: TestClient) -> None:
        r = client.get("/api/health/alerts")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_recovery_status(self, client: TestClient) -> None:
        r = client.get("/api/recovery/status")
        assert r.status_code == 200
        d = r.json()
        assert "reload_state" in d
        assert "rotate_logs" in d

    def test_recovery_run(self, client: TestClient) -> None:
        r = client.post("/api/recovery/run/reload_state")
        assert r.status_code == 200
        d = r.json()
        assert d["name"] == "reload_state"
        assert d["ok"] is True  # 状态文件存在

    def test_recovery_run_unknown(self, client: TestClient) -> None:
        r = client.post("/api/recovery/run/nonexistent")
        assert r.status_code == 404

    def test_recovery_run_all(self, client: TestClient) -> None:
        r = client.post("/api/recovery/run_all")
        assert r.status_code == 200
        assert isinstance(r.json(), dict)
