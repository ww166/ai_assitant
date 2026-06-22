"""合规模块测试."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quant_fund.compliance.monitor import (
    ComplianceCode, ComplianceMonitor, ComplianceSeverity, OrderEvent,
)
from quant_fund.compliance.report import (
    AccountInfo, AccountType, ContingencyPlan, ProgrammaticReport,
    ProgrammaticReportGenerator, ReportType, StrategyInfo,
    TechnicalSystem,
)


class TestComplianceMonitor:
    def test_record_submit_basic(self) -> None:
        m = ComplianceMonitor()
        alerts = m.record_submit(
            datetime.now(),
            symbol="600000.SH", side="buy", quantity=100, price=10.0,
        )
        assert alerts == []  # 不超过阈值
        assert m.statistics()["submits"] == 1

    def test_high_submit_rate_per_second(self) -> None:
        m = ComplianceMonitor()
        ts = datetime.now()
        alerts = []
        for i in range(305):
            alerts.extend(m.record_submit(
                ts + timedelta(milliseconds=i),
                symbol="X.SH", side="buy", quantity=100, price=10.0,
            ))
        # 至少有一个 critical 告警
        assert any(a.severity == ComplianceSeverity.CRITICAL
                   and a.code == ComplianceCode.HIGH_SUBMIT_RATE
                   for a in alerts)

    def test_high_daily_submits(self) -> None:
        m = ComplianceMonitor()
        ts = datetime.now()
        # 提交 20,001 笔, 每次间隔 < 1 秒, 全部落在 1 天窗口内
        for i in range(20_001):
            m.record_submit(
                ts + timedelta(milliseconds=i % 86_400_000),
                symbol="X.SH", side="buy", quantity=100, price=10.0,
            )
        # 最后一次应该触发
        alerts = m.record_submit(
            ts + timedelta(milliseconds=25_000),
            symbol="X.SH", side="buy", quantity=100, price=10.0,
        )
        assert any(a.code == ComplianceCode.HIGH_DAILY_SUBMITS for a in alerts)

    def test_cancel_rate_check(self) -> None:
        m = ComplianceMonitor()
        ts = datetime.now()
        # 1000 submit + 999 cancel (99.9% cancel rate)
        for i in range(1000):
            m.record_submit(ts + timedelta(seconds=i),
                            symbol="X", side="buy", quantity=100,
                            price=10.0, client_order_id=f"c{i}")
        for i in range(999):
            m.record_cancel(ts + timedelta(seconds=i),
                            client_order_id=f"c{i}")
        alert = m.check_cancel_rate(ts + timedelta(seconds=2000))
        assert alert is not None
        assert alert.code == ComplianceCode.HIGH_CANCEL_RATE
        assert alert.severity == ComplianceSeverity.WARNING

    def test_cancel_rate_too_few_orders(self) -> None:
        m = ComplianceMonitor()
        # 100 单, 90% cancel rate, 但订单数不够
        for i in range(100):
            m.record_submit(datetime.now() + timedelta(milliseconds=i),
                            symbol="X", side="buy", quantity=100,
                            price=10.0, client_order_id=f"c{i}")
        for i in range(90):
            m.record_cancel(datetime.now() + timedelta(milliseconds=i),
                            client_order_id=f"c{i}")
        alert = m.check_cancel_rate(datetime(2024, 1, 2, 9, 31))
        # 订单数 < CANCEL_RATE_MIN_ORDERS, 不评估
        assert alert is None

    def test_price_deviation(self) -> None:
        m = ComplianceMonitor()
        # 价格偏离 5%
        alert = m.check_price_deviation(
            datetime.now(),
            symbol="X", order_price=10.5, market_price=10.0,
        )
        assert alert is not None
        assert alert.code == ComplianceCode.PRICE_DEVIATION

    def test_price_deviation_within_limit(self) -> None:
        m = ComplianceMonitor()
        alert = m.check_price_deviation(
            datetime.now(),
            symbol="X", order_price=10.1, market_price=10.0,
        )
        assert alert is None

    def test_self_trading_detection(self) -> None:
        m = ComplianceMonitor()
        ts = datetime.now()
        m.record_submit(ts, symbol="X", side="buy", quantity=100, price=10.0)
        m.record_submit(ts, symbol="X", side="sell", quantity=100, price=10.0)
        alerts = m.check_self_trading(ts)
        assert any(a.code == ComplianceCode.SELF_TRADING for a in alerts)

    def test_limit_lock_bidding(self) -> None:
        m = ComplianceMonitor()
        sym = "X.SH"
        ts = datetime.now()
        # 大于 100 万股挂单
        alert1 = m.check_limit_lock_bidding(
            ts, sym, bid_qty=2_000_000, is_at_upper=True,
        )
        assert alert1 is None  # 刚开始, 未达 10 分钟
        # 11 分钟后
        alert2 = m.check_limit_lock_bidding(
            ts + timedelta(minutes=11), sym,
            bid_qty=2_000_000, is_at_upper=True,
        )
        assert alert2 is not None
        assert alert2.code == ComplianceCode.LIMIT_LOCK_BIDDING

    def test_alerts_filter_by_severity(self) -> None:
        m = ComplianceMonitor()
        ts = datetime.now()
        # 触发一个 warning
        m.check_price_deviation(ts, "X", 10.5, 10.0)
        # 触发一个 critical
        for i in range(305):
            m.record_submit(ts + timedelta(milliseconds=i),
                            symbol="X", side="buy", quantity=100, price=10.0)
        warnings = m.alerts(min_severity=ComplianceSeverity.WARNING)
        assert any(a.severity == ComplianceSeverity.CRITICAL for a in warnings)
        criticals = m.alerts(min_severity=ComplianceSeverity.CRITICAL)
        assert all(a.severity == ComplianceSeverity.CRITICAL
                   for a in criticals)


class TestProgrammaticReport:
    def test_build_and_to_dict(self) -> None:
        gen = ProgrammaticReportGenerator()
        report = gen.build_report(
            report_type=ReportType.INITIAL,
            account=AccountInfo(
                account_id="A1", account_name="Test",
                account_type=AccountType.INDIVIDUAL,
                controller="张三", id_number="110101199001011234",
                capital_source="自有资金", initial_capital=1_000_000,
                broker="华泰证券",
            ),
            strategies=[
                StrategyInfo(
                    name="trend_following", version="0.1.0",
                    description="MA cross + Donchian",
                    instruments=["600000.SH", "600519.SH"],
                    target_capital=1_000_000, max_position_pct=0.10,
                    frequency="1D", is_high_frequency=False,
                ),
            ],
            technical_system=TechnicalSystem(
                language="Python", framework="quant_fund",
                server_location="阿里云 上海",
                latency_ms=5.0, has_drill=True, has_failover=True,
                monitoring="Prometheus + Grafana",
                test_environment="Paper trading 30 天",
            ),
            contingency=ContingencyPlan(
                kill_switch_procedure="CLI: quant emergency stop",
                data_loss_recovery="每日异地备份, < 1 小时 RPO",
                broker_disconnect="切换备用券商, 暂停自动交易",
                abnormal_behavior_response="自动暂停 + Telegram 告警 + 人工 review",
            ),
        )
        d = gen.to_dict(report)
        assert d["report_type"] == "INITIAL"
        assert d["account"]["account_id"] == "A1"
        assert d["account"]["account_type"] == "INDIVIDUAL"
        assert len(d["strategies"]) == 1
        assert d["strategies"][0]["name"] == "trend_following"
        assert d["technical_system"]["language"] == "Python"
        assert d["technical_system"]["has_drill"] is True

    def test_to_text(self) -> None:
        gen = ProgrammaticReportGenerator()
        report = gen.build_report(
            report_type=ReportType.INITIAL,
            account=AccountInfo(
                account_id="A1", account_name="Test",
                account_type=AccountType.INDIVIDUAL,
                controller="张三", id_number="110101199001011234",
                initial_capital=1_000_000, broker="华泰证券",
            ),
            strategies=[StrategyInfo(
                name="test", version="0.1.0",
                description="测试", instruments=["X.SH"],
                target_capital=1_000_000, max_position_pct=0.10,
            )],
            technical_system=TechnicalSystem(language="Python"),
            contingency=ContingencyPlan(
                kill_switch_procedure="CLI stop",
            ),
        )
        text = gen.to_text(report)
        assert "程序化交易报告" in text
        assert "张三" in text
        assert "华泰证券" in text
        assert "CLI stop" in text

    def test_save(self, tmp_path) -> None:
        gen = ProgrammaticReportGenerator()
        report = gen.build_report(
            report_type=ReportType.INITIAL,
            account=AccountInfo(
                account_id="A1", account_name="Test",
                account_type=AccountType.INDIVIDUAL,
                controller="张三", id_number="X",
            ),
            strategies=[],
            technical_system=TechnicalSystem(),
            contingency=ContingencyPlan(),
        )
        json_path = tmp_path / "report.json"
        gen.save(report, json_path, format="json")
        assert json_path.exists()
        text_path = tmp_path / "report.txt"
        gen.save(report, text_path, format="text")
        assert text_path.exists()

    def test_with_monitor(self) -> None:
        m = ComplianceMonitor()
        m.record_submit(datetime.now(),
                        symbol="X", side="buy", quantity=100, price=10.0)
        gen = ProgrammaticReportGenerator(monitor=m)
        report = gen.build_report(
            report_type=ReportType.PERIODIC,
            account=AccountInfo(
                account_id="A1", account_name="T",
                account_type=AccountType.INDIVIDUAL,
                controller="X", id_number="Y",
            ),
            strategies=[],
            technical_system=TechnicalSystem(),
            contingency=ContingencyPlan(),
            period_start=datetime(2024, 1, 1),
            period_end=datetime(2024, 1, 31),
        )
        assert "monitor_window" in report.trade_statistics
        assert report.trade_statistics["monitor_window"]["submits"] == 1
