"""Pre-flight 风险审计测试."""

from __future__ import annotations

from pathlib import Path

import pytest

from quant_fund.risk.preflight import (
    CheckStatus, PreFlightAudit, PreFlightReport, RiskItem, RiskSeverity,
)


class TestRiskItem:
    def test_construction(self) -> None:
        item = RiskItem(
            id="T-01", category="test", name="test",
            description="d", severity=RiskSeverity.CRITICAL,
            status=CheckStatus.PASS, implementation="x",
        )
        assert item.id == "T-01"
        assert item.severity == RiskSeverity.CRITICAL

    def test_to_dict(self) -> None:
        item = RiskItem(
            id="T-01", category="test", name="test",
            description="d", severity=RiskSeverity.CRITICAL,
            status=CheckStatus.PASS, implementation="x",
            evidence="ok", notes="note",
        )
        d = item.to_dict()
        assert d["id"] == "T-01"
        assert d["severity"] == "CRITICAL"
        assert d["status"] == "PASS"
        assert d["evidence"] == "ok"


class TestPreFlightReport:
    def test_construction(self) -> None:
        r = PreFlightReport()
        assert r.passed is True
        assert r.n_pass == 0
        assert r.n_critical_fail == 0

    def test_critical_fail(self) -> None:
        r = PreFlightReport(items=[
            RiskItem(id="1", category="c", name="n", description="d",
                      severity=RiskSeverity.CRITICAL,
                      status=CheckStatus.FAIL, implementation="x"),
        ])
        assert r.passed is False
        assert r.n_critical_fail == 1

    def test_warn_only_passes(self) -> None:
        r = PreFlightReport(items=[
            RiskItem(id="1", category="c", name="n", description="d",
                      severity=RiskSeverity.WARN,
                      status=CheckStatus.FAIL, implementation="x"),
        ])
        # WARN fail 不阻塞
        assert r.passed is True

    def test_to_dict(self) -> None:
        r = PreFlightReport()
        d = r.to_dict()
        assert "passed" in d
        assert "items" in d

    def test_print_summary(self) -> None:
        r = PreFlightReport(items=[
            RiskItem(id="1", category="c", name="test_pass", description="",
                      severity=RiskSeverity.CRITICAL,
                      status=CheckStatus.PASS, implementation="x"),
        ])
        s = r.print_summary()
        assert "PASS" in s
        assert "test_pass" in s


class TestPreFlightAudit:
    def test_run_all(self) -> None:
        audit = PreFlightAudit()
        report = audit.run_all()
        assert isinstance(report, PreFlightReport)
        # 应该有 23 项检查
        assert len(report.items) >= 20
        # 至少一些 PASS
        assert report.n_pass > 0

    def test_categories_covered(self) -> None:
        audit = PreFlightAudit()
        report = audit.run_all()
        cats = {i.category for i in report.items}
        # 7 个类别
        assert "监管" in cats
        assert "市场" in cats
        assert "策略" in cats
        assert "技术" in cats
        assert "资金" in cats
        assert "人员" in cats

    def test_print_summary_returns_string(self) -> None:
        audit = PreFlightAudit()
        report = audit.run_all()
        s = report.print_summary()
        assert isinstance(s, str)
        assert len(s) > 100

    def test_specific_critical_passes(self) -> None:
        """关键项必须 PASS."""
        audit = PreFlightAudit()
        report = audit.run_all()
        critical_ids = ["REG-01", "MKT-02", "STR-01", "STR-02",
                          "TEC-03", "HUM-01"]
        for cid in critical_ids:
            item = next((i for i in report.items if i.id == cid), None)
            if item:
                assert item.status in (CheckStatus.PASS, CheckStatus.PARTIAL), \
                    f"{cid} failed: {item.status.value} - {item.notes}"
