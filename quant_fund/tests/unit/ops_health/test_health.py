"""健康监控 + 自动恢复 单元测试."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from quant_fund.ops.health import (
    HealthCheck, HealthMonitor, HealthStatus, ComponentHealth,
    RecoveryAction, RecoveryManager,
)
from quant_fund.ops.health.monitor import (
    check_disk_space, check_kill_switch, check_state_file,
    default_recovery_manager, _status_rank,
)


class TestHealthCheck:
    def test_construction(self) -> None:
        ck = HealthCheck(name="x", status=HealthStatus.OK)
        assert ck.name == "x"
        assert ck.status == HealthStatus.OK
        assert ck.latency_ms == 0.0
        assert ck.n_consecutive_failures == 0

    def test_to_dict(self) -> None:
        ck = HealthCheck(
            name="x", status=HealthStatus.WARN,
            latency_ms=100.0, message="slow",
            last_ok=datetime(2024, 6, 1, 10, 0, 0),
        )
        d = ck.to_dict()
        assert d["name"] == "x"
        assert d["status"] == "WARN"
        assert d["latency_ms"] == 100.0
        assert d["last_ok"] == "2024-06-01T10:00:00"

    def test_to_dict_no_last_ok(self) -> None:
        ck = HealthCheck(name="x", status=HealthStatus.OK)
        d = ck.to_dict()
        assert d["last_ok"] is None


class TestStatusRank:
    def test_ranking(self) -> None:
        assert _status_rank(HealthStatus.OK) < _status_rank(HealthStatus.WARN)
        assert _status_rank(HealthStatus.WARN) < _status_rank(HealthStatus.ERROR)
        assert _status_rank(HealthStatus.ERROR) < _status_rank(HealthStatus.OFFLINE)


class TestCheckFunctions:
    def test_check_kill_switch_no_file(self, tmp_path: Path) -> None:
        ck = check_kill_switch(tmp_path / "nonexistent.json")
        assert ck.status == HealthStatus.OK
        assert "not engaged" in ck.message.lower() or "default" in ck.message.lower()

    def test_check_kill_switch_engaged(self, tmp_path: Path) -> None:
        p = tmp_path / "ks.json"
        p.write_text(json.dumps({"is_engaged": True, "reason": "TEST"}))
        ck = check_kill_switch(p)
        assert ck.status == HealthStatus.WARN
        assert "ENGAGED" in ck.message

    def test_check_kill_switch_ok(self, tmp_path: Path) -> None:
        p = tmp_path / "ks.json"
        p.write_text(json.dumps({"is_engaged": False, "reason": None}))
        ck = check_kill_switch(p)
        assert ck.status == HealthStatus.OK

    def test_check_state_file_missing(self, tmp_path: Path) -> None:
        ck = check_state_file(tmp_path / "no.json")
        assert ck.status == HealthStatus.WARN
        assert "not found" in ck.message.lower()

    def test_check_state_file_ok(self, tmp_path: Path) -> None:
        p = tmp_path / "state.json"
        p.write_text(json.dumps({
            "schema_version": 1, "total_runs": 5,
            "strategies": {}, "last_target": {},
            "last_orders": [], "history": [],
        }))
        ck = check_state_file(p)
        assert ck.status == HealthStatus.OK

    def test_check_state_file_corrupted(self, tmp_path: Path) -> None:
        p = tmp_path / "state.json"
        p.write_text("{not valid")
        ck = check_state_file(p)
        assert ck.status == HealthStatus.ERROR
        assert "corrupt" in ck.message.lower()

    def test_check_state_file_no_schema(self, tmp_path: Path) -> None:
        p = tmp_path / "state.json"
        p.write_text(json.dumps({"foo": "bar"}))
        ck = check_state_file(p)
        assert ck.status == HealthStatus.WARN
        assert "schema" in ck.message.lower()

    def test_check_disk_space_ok(self, tmp_path: Path) -> None:
        ck = check_disk_space(tmp_path, min_free_mb=1.0)
        assert ck.status in (HealthStatus.OK, HealthStatus.WARN)

    def test_check_disk_space_too_low(self, tmp_path: Path) -> None:
        # 1PB minimum -> 一定不满足
        ck = check_disk_space(tmp_path, min_free_mb=1024 * 1024 * 1024)
        assert ck.status in (HealthStatus.WARN, HealthStatus.ERROR)


class TestHealthMonitor:
    def test_construct(self) -> None:
        m = HealthMonitor()
        assert m is not None
        assert m.overall_status() == HealthStatus.WARN  # empty

    def test_run_all(self) -> None:
        m = HealthMonitor(checks={
            "ok_check": lambda: HealthCheck(name="ok_check",
                                              status=HealthStatus.OK),
            "warn_check": lambda: HealthCheck(name="warn_check",
                                                status=HealthStatus.WARN),
        })
        results = m.run()
        assert "ok_check" in results
        assert "warn_check" in results
        assert results["ok_check"].status == HealthStatus.OK
        assert results["warn_check"].status == HealthStatus.WARN

    def test_run_single(self) -> None:
        m = HealthMonitor(checks={
            "a": lambda: HealthCheck(name="a", status=HealthStatus.OK),
            "b": lambda: HealthCheck(name="b", status=HealthStatus.ERROR),
        })
        results = m.run("a")
        assert "a" in results
        assert "b" not in results

    def test_run_unknown_check(self) -> None:
        m = HealthMonitor(checks={})
        results = m.run("nonexistent")
        assert results == {}

    def test_consecutive_failure_tracking(self) -> None:
        m = HealthMonitor(checks={
            "flaky": lambda: HealthCheck(name="flaky",
                                           status=HealthStatus.ERROR),
        })
        m.run()  # 1st
        m.run()  # 2nd
        results = m.run()  # 3rd
        assert results["flaky"].n_consecutive_failures == 3
        assert results["flaky"].n_total_failures == 3

    def test_consecutive_failure_reset(self) -> None:
        m = HealthMonitor()
        # 1st: error
        m.run_one = lambda: None  # not used
        # Manually inject
        m._last_results["x"] = HealthCheck(
            name="x", status=HealthStatus.ERROR,
            n_consecutive_failures=2, n_total_failures=2,
        )
        # Now OK
        m._check_fns = {"x": lambda: HealthCheck(
            name="x", status=HealthStatus.OK)}
        results = m.run()
        assert results["x"].n_consecutive_failures == 0

    def test_overall_status_worst_of(self) -> None:
        m = HealthMonitor()
        m._last_results = {
            "a": HealthCheck(name="a", status=HealthStatus.OK),
            "b": HealthCheck(name="b", status=HealthStatus.ERROR),
        }
        assert m.overall_status() == HealthStatus.ERROR

    def test_overall_status_offline(self) -> None:
        m = HealthMonitor()
        m._last_results = {
            "a": HealthCheck(name="a", status=HealthStatus.OK),
            "b": HealthCheck(name="b", status=HealthStatus.OFFLINE),
        }
        assert m.overall_status() == HealthStatus.OFFLINE

    def test_should_alert(self) -> None:
        m = HealthMonitor(alert_threshold_failures=2)
        m._last_results = {
            "x": HealthCheck(name="x", status=HealthStatus.ERROR,
                              n_consecutive_failures=3),
            "y": HealthCheck(name="y", status=HealthStatus.ERROR,
                              n_consecutive_failures=1),
        }
        alerts = m.should_alert()
        assert len(alerts) == 1
        assert alerts[0].name == "x"

    def test_summary(self) -> None:
        m = HealthMonitor()
        m._last_results = {
            "a": HealthCheck(name="a", status=HealthStatus.OK),
            "b": HealthCheck(name="b", status=HealthStatus.ERROR),
        }
        s = m.summary()
        # 每个 check 自成一个 component
        assert "a" in s or "b" in s

    def test_check_failure_handled(self) -> None:
        """check 函数本身抛异常 -> HealthCheck.ERROR."""
        def bad_check() -> HealthCheck:
            raise RuntimeError("boom")
        m = HealthMonitor(checks={"bad": bad_check})
        results = m.run()
        assert results["bad"].status == HealthStatus.ERROR
        assert "boom" in results["bad"].message

    def test_history_capped(self) -> None:
        m = HealthMonitor(checks={
            "a": lambda: HealthCheck(name="a", status=HealthStatus.OK),
        })
        for _ in range(150):
            m.run()
        assert len(m._history["a"]) <= 100


class TestRecoveryAction:
    def test_construction(self) -> None:
        a = RecoveryAction(name="x", action=lambda: True)
        assert a.can_run() is True
        assert a.n_success == 0

    def test_run_success(self) -> None:
        a = RecoveryAction(name="x", action=lambda: True)
        assert a.run_with_tracking() is True
        assert a.n_success == 1
        assert a.last_run is not None

    def test_run_failure(self) -> None:
        a = RecoveryAction(name="x", action=lambda: False)
        assert a.run_with_tracking() is False
        assert a.n_fail == 1

    def test_run_exception(self) -> None:
        a = RecoveryAction(name="x", action=lambda: 1/0)
        assert a.run_with_tracking() is False
        assert a.n_fail == 1

    def test_cooldown(self) -> None:
        a = RecoveryAction(name="x", action=lambda: True, cooldown_seconds=60)
        a.run_with_tracking()  # 1st
        assert a.run_with_tracking() is False  # 2nd within cooldown

    def test_cooldown_elapsed(self) -> None:
        a = RecoveryAction(name="x", action=lambda: True, cooldown_seconds=0)
        a.run_with_tracking()
        a.run_with_tracking()  # 0s cooldown, should work
        assert a.n_success == 2


class TestRecoveryManager:
    def test_register(self) -> None:
        rm = RecoveryManager()
        a = RecoveryAction(name="x", action=lambda: True)
        rm.register(a)
        assert "x" in rm._actions

    def test_run(self) -> None:
        rm = RecoveryManager()
        rm.register(RecoveryAction(name="x", action=lambda: True))
        assert rm.run("x") is True

    def test_run_unknown_raises(self) -> None:
        rm = RecoveryManager()
        with pytest.raises(KeyError):
            rm.run("nonexistent")

    def test_run_all_available(self) -> None:
        rm = RecoveryManager()
        rm.register(RecoveryAction(name="a", action=lambda: True))
        rm.register(RecoveryAction(name="b", action=lambda: False,
                                     cooldown_seconds=60))
        results = rm.run_all_available()
        assert len(results) == 2
        assert ("a", True) in results
        assert ("b", False) in results

    def test_status(self) -> None:
        rm = RecoveryManager()
        rm.register(RecoveryAction(name="a", action=lambda: True))
        s = rm.status()
        assert "a" in s
        assert s["a"]["can_run"] is True
        assert s["a"]["n_success"] == 0

    def test_default_manager(self) -> None:
        rm = default_recovery_manager()
        assert "reload_state" in rm._actions
        assert "rotate_logs" in rm._actions
        assert "reconnect_paper_broker" in rm._actions
