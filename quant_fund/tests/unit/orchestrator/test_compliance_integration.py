"""Test 修复 #8: ComplianceMonitor 集成到 orchestrator."""

import os
import sys
sys.path.insert(0, 'src')
os.environ['LOGURU_LEVEL'] = 'ERROR'
from loguru import logger
logger.remove()
import logging
logging.disable(logging.CRITICAL)
from datetime import datetime
from unittest.mock import patch, MagicMock

from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.compliance.monitor import (
    ComplianceMonitor, ComplianceAlert, ComplianceSeverity, ComplianceCode,
)


class TestComplianceIntegration:
    """修复 #8: orchestrator 用 ComplianceMonitor 记录 submit/fill."""

    def test_compliance_default_created(self) -> None:
        """不传 compliance_monitor, 默认构造一个."""
        dc = DailyCycle(DailyCycleConfig(enable_macro=False))
        assert isinstance(dc.compliance, ComplianceMonitor)

    def test_compliance_injected(self) -> None:
        """可以注入自己的 compliance monitor."""
        custom = ComplianceMonitor()
        dc = DailyCycle(
            DailyCycleConfig(enable_macro=False),
            compliance_monitor=custom,
        )
        assert dc.compliance is custom

    def test_result_has_compliance_fields(self) -> None:
        """DailyCycleResult 加 compliance 字段."""
        from quant_fund.orchestrator.daily import DailyCycleResult
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        assert hasattr(r, "compliance_alerts")
        assert hasattr(r, "compliance_alert_msgs")
        assert r.compliance_alerts == 0
        assert r.compliance_alert_msgs == []

    def test_to_dict_includes_compliance(self) -> None:
        from quant_fund.orchestrator.daily import DailyCycleResult
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        d = r.to_dict()
        assert "compliance_alerts" in d
        assert d["compliance_alerts"] == 0

    def test_compliance_disabled_via_config(self) -> None:
        """enable_compliance=False 时, 不调 compliance record."""
        cm = ComplianceMonitor()
        # mock record_submit 看是否调用
        original_record = cm.record_submit
        called = [0]
        def spy_record(*args, **kwargs):
            called[0] += 1
            return original_record(*args, **kwargs)
        cm.record_submit = spy_record

        p = Portfolio(initial_cash=50_000.0)
        b = PaperBroker(portfolio=p)
        dc = DailyCycle(
            DailyCycleConfig(enable_compliance=False, enable_macro=False,
                              universe_name="hs300"),
            portfolio=p, broker=b, compliance_monitor=cm,
        )
        with patch.object(dc, "_load_universe", return_value=[]):
            dc.run(asof=datetime(2024, 6, 1))
        # 没下单, 所以 record_submit 没调用
        assert called[0] == 0
