"""ops 模块测试."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from quant_fund.ops.alerter import Alert, AlertSeverity, Alerter, critical, info
from quant_fund.ops.override import (
    AuditEntry, Blacklist, OverrideAction, OverrideController,
)


class TestAlerter:
    def test_basic(self, tmp_path: Path) -> None:
        a = Alerter(log_path=tmp_path / "alerts.log")
        alert = a.alert(AlertSeverity.WARNING, "TEST", "hello", {"k": 1})
        assert alert.severity == AlertSeverity.WARNING
        assert alert.delivered is True
        assert "file" in alert.channels

    def test_min_severity(self, tmp_path: Path) -> None:
        a = Alerter(log_path=tmp_path / "alerts.log",
                     min_severity_console=AlertSeverity.CRITICAL)
        alert = a.alert(AlertSeverity.INFO, "X", "info")
        # 不应输出到 console
        assert "console" not in alert.channels
        # 仍然输出到 file
        assert "file" in alert.channels

    def test_history(self, tmp_path: Path) -> None:
        a = Alerter(log_path=tmp_path / "alerts.log")
        a.alert(AlertSeverity.INFO, "A", "msg1")
        a.alert(AlertSeverity.CRITICAL, "B", "msg2")
        a.alert(AlertSeverity.EMERGENCY, "C", "msg3")
        # 全部
        all_a = a.history()
        assert len(all_a) == 3
        # 仅 critical+
        crit = a.history(min_severity=AlertSeverity.CRITICAL)
        assert len(crit) == 2

    def test_handler(self, tmp_path: Path) -> None:
        a = Alerter(log_path=tmp_path / "alerts.log")
        received: list[Alert] = []
        a.add_handler(lambda x: received.append(x))
        a.alert(AlertSeverity.WARNING, "X", "msg")
        assert len(received) == 1
        assert received[0].code == "X"

    def test_shortcut_functions(self, tmp_path: Path) -> None:
        a = Alerter(log_path=tmp_path / "alerts.log")
        info(a, "I", "info", x=1)
        critical(a, "C", "critical", y=2)
        h = a.history()
        assert h[0].code == "I"
        assert h[0].severity == AlertSeverity.INFO
        assert h[1].code == "C"
        assert h[1].severity == AlertSeverity.CRITICAL

    def test_file_written(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test_alerts.log"
        a = Alerter(log_path=log_file)
        a.alert(AlertSeverity.WARNING, "X", "msg", {"k": 1})
        # 文件应存在并可解析
        assert log_file.exists()
        content = log_file.read_text()
        # JSON 行
        d = json.loads(content.strip().split("\n")[0])
        assert d["code"] == "X"


class TestBlacklist:
    def test_add_and_contains(self) -> None:
        bl = Blacklist()
        bl.add("X.SH", reason="ST")
        assert bl.contains("X.SH")
        assert not bl.contains("Y.SH")

    def test_remove(self) -> None:
        bl = Blacklist()
        bl.add("X.SH")
        assert bl.remove("X.SH")
        assert not bl.contains("X.SH")
        assert not bl.remove("X.SH")  # already removed

    def test_temporary(self) -> None:
        bl = Blacklist()
        past = datetime.now() - timedelta(days=1)
        bl.add("X.SH", until=past)
        # 已过期, 不在黑名单
        assert not bl.contains("X.SH")
        assert "X.SH" not in bl.list_all()

    def test_list_all(self) -> None:
        bl = Blacklist()
        bl.add("A", reason="r1")
        bl.add("B", reason="r2")
        all_b = bl.list_all()
        assert "A" in all_b
        assert "B" in all_b


class TestOverrideController:
    def test_stop(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillReason, KillSwitch
        ks = KillSwitch(enabled=True)
        ctrl = OverrideController(
            kill_switch=ks, audit_log_path=tmp_path / "audit.log",
        )
        ctrl.stop(reason="test")
        assert ks.is_engaged
        assert ks.reason == KillReason.MANUAL
        # 审计日志
        assert (tmp_path / "audit.log").exists()

    def test_pause_resume(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillSwitch
        ks = KillSwitch()
        ctrl = OverrideController(kill_switch=ks,
                                     audit_log_path=tmp_path / "audit.log")
        assert not ctrl.is_paused()
        ctrl.pause()
        assert ctrl.is_paused()
        ctrl.resume()
        assert not ctrl.is_paused()

    def test_blacklist_via_controller(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillSwitch
        ks = KillSwitch()
        ctrl = OverrideController(kill_switch=ks,
                                     audit_log_path=tmp_path / "audit.log")
        ctrl.blacklist_add("X.SH", reason="test")
        assert "X.SH" in ctrl.blacklist_list()
        assert ctrl.blacklist_remove("X.SH")

    def test_flatten_with_handler(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillSwitch
        ks = KillSwitch()
        ctrl = OverrideController(kill_switch=ks,
                                     audit_log_path=tmp_path / "audit.log")
        # 模拟处理函数
        ctrl.register_handlers(
            on_flatten=lambda sym: 3,
            on_cancel_all=lambda: 5,
        )
        n = ctrl.flatten("X.SH")
        assert n == 3
        n = ctrl.flatten()
        assert n == 3
        n = ctrl.cancel_all()
        assert n == 5

    def test_kill_switch_disengage(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillSwitch, KillReason
        ks = KillSwitch(enabled=True)
        ks.engage(KillReason.MANUAL)
        ctrl = OverrideController(kill_switch=ks,
                                     audit_log_path=tmp_path / "audit.log")
        assert ks.is_engaged
        assert ctrl.kill_switch_disengage()
        assert not ks.is_engaged

    def test_audit_log_format(self, tmp_path: Path) -> None:
        from quant_fund.risk.kill_switch import KillSwitch
        ks = KillSwitch()
        ctrl = OverrideController(kill_switch=ks,
                                     audit_log_path=tmp_path / "audit.log")
        ctrl.pause(reason="test")
        lines = (tmp_path / "audit.log").read_text().strip().split("\n")
        assert len(lines) == 1
        entry = json.loads(lines[0])
        assert entry["action"] == "PAUSE"
        assert entry["actor"] == "manual"
        assert entry["params"]["reason"] == "test"
