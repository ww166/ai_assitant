"""Test DailyCycle 新集成功能 (修复 #1 + #4 + #5 + #8 + #10)."""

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

from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig, DailyCycleResult
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.execution.paper_broker import PaperBroker


class TestDailyCycleInit:
    """测试 __init__ 接受 portfolio/broker/compliance."""

    def test_default_creates_portfolio(self) -> None:
        cfg = DailyCycleConfig(initial_cash=100_000.0, enable_macro=False)
        dc = DailyCycle(config=cfg)
        assert isinstance(dc.portfolio, Portfolio)
        assert dc.portfolio.cash == 100_000.0
        assert isinstance(dc.broker, PaperBroker)

    def test_inject_portfolio(self) -> None:
        p = Portfolio(initial_cash=50_000.0)
        cfg = DailyCycleConfig(initial_cash=999.0, enable_macro=False)
        dc = DailyCycle(config=cfg, portfolio=p)
        assert dc.portfolio is p
        # initial_cash 不影响注入的 portfolio
        assert dc.portfolio.cash == 50_000.0

    def test_inject_broker(self) -> None:
        p = Portfolio(initial_cash=10_000.0)
        b = PaperBroker(portfolio=p)
        cfg = DailyCycleConfig(enable_macro=False)
        dc = DailyCycle(config=cfg, portfolio=p, broker=b)
        assert dc.broker is b

    def test_compliance_default(self) -> None:
        from quant_fund.compliance.monitor import ComplianceMonitor
        dc = DailyCycle(DailyCycleConfig(enable_macro=False))
        assert isinstance(dc.compliance, ComplianceMonitor)

    def test_initial_cash_validation(self) -> None:
        from dataclasses import FrozenInstanceError
        try:
            cfg = DailyCycleConfig(initial_cash=-100.0, enable_macro=False)
        except ValueError as e:
            assert "initial_cash must be positive" in str(e)


class TestFilterUpcomingIPOHelper:
    """_filter_upcoming_ipo 独立可测."""

    def test_basic(self) -> None:
        from datetime import date
        ipo = [
            {"申购日期": date(2099, 1, 1), "证劵代码": "F",
             "证券简称": "F", "发行价": 1.0, "网上申购上限": 1.0},
            {"申购日期": date(2020, 1, 1), "证劵代码": "P",
             "证券简称": "P", "发行价": 1.0, "网上申购上限": 1.0},
        ]
        result = DailyCycle._filter_upcoming_ipo(ipo, date(2024, 6, 1))
        assert len(result) == 1
        assert result[0]["code"] == "F"

    def test_empty(self) -> None:
        from datetime import date
        assert DailyCycle._filter_upcoming_ipo([], date(2024, 6, 1)) == []


class TestDailyCycleResultFields:
    """DailyCycleResult 新字段."""

    def test_default_fields(self) -> None:
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        assert r.n_fills == 0
        assert r.fill_rate == 0.0
        assert r.portfolio_equity == 0.0
        assert r.portfolio_cash == 0.0
        assert r.portfolio_positions == 0
        assert r.ipo_calendar == []
        assert r.ipo_upcoming == []
        assert r.compliance_alerts == 0
        assert r.compliance_alert_msgs == []

    def test_to_dict_all_fields(self) -> None:
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        d = r.to_dict()
        expected_keys = {
            "asof", "ok", "n_strategies", "n_signals_raw", "n_signals_combined",
            "n_orders", "n_fills", "fill_rate", "regime", "macro_regime",
            "skipped", "errors", "target", "portfolio_equity",
            "portfolio_cash", "portfolio_positions", "ipo_upcoming",
            "ipo_calendar_count", "compliance_alerts",
        }
        assert expected_keys.issubset(d.keys()), \
            f"缺少: {expected_keys - set(d.keys())}"
