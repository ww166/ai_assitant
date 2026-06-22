"""Test 修复 #10: IPO 提醒集成到 orchestrator."""

import os
import sys
sys.path.insert(0, 'src')
os.environ['LOGURU_LEVEL'] = 'ERROR'
from loguru import logger
logger.remove()
import logging
logging.disable(logging.CRITICAL)
from datetime import datetime, date
from unittest.mock import MagicMock, patch

from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig


class TestIPOIntegration:
    """修复 #10: orchestrator.run() 集成 IPO 提醒."""

    def test_result_has_ipo_fields(self) -> None:
        """DailyCycleResult 加 ipo 字段."""
        from quant_fund.orchestrator.daily import DailyCycleResult
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        assert hasattr(r, "ipo_calendar")
        assert hasattr(r, "ipo_upcoming")
        assert r.ipo_calendar == []
        assert r.ipo_upcoming == []

    def test_to_dict_includes_ipo(self) -> None:
        """to_dict 输出包含 ipo 信息."""
        from quant_fund.orchestrator.daily import DailyCycleResult
        r = DailyCycleResult(
            asof="2024-06-01", ok=True, n_strategies=0,
            n_signals_raw=0, n_signals_combined=0, n_orders=0,
            regime="UNKNOWN", macro_regime="N/A",
        )
        d = r.to_dict()
        assert "ipo_upcoming" in d
        assert "ipo_calendar_count" in d

    def test_ipo_failure_does_not_break_cycle(self) -> None:
        """IPO 拉取失败 -> 降级, cycle 仍 ok=True."""
        # 模拟 fetch_ipo_calendar 抛异常
        with patch("quant_fund.execution.twap.fetch_ipo_calendar",
                    side_effect=Exception("network error")):
            # 直接调 run 应该 ok=True (即使 IPO 失败)
            dc = DailyCycle(DailyCycleConfig(enable_macro=False))
            res = dc.run(asof=datetime(2024, 6, 1))
            # cycle 仍 ok
            assert res.ok
            # ipo 字段为空 (降级)
            assert res.ipo_calendar == []
            assert res.ipo_upcoming == []

    def test_ipo_success_populates_upcoming(self) -> None:
        """IPO 拉取成功, upcoming 过滤为 asof 之后的."""
        mock_data = [
            {
                "证劵代码": "001248",
                "证券简称": "华润新能源",
                "申购日期": date(2099, 1, 1),  # 未来, 必被选
                "发行价": 10.11,
                "网上申购上限": 63.2,
            },
            {
                "证劵代码": "999999",
                "证券简称": "已过期",
                "申购日期": date(2020, 1, 1),  # 过去, 被过滤
                "发行价": 5.0,
                "网上申购上限": 100.0,
            },
        ]
        with patch("quant_fund.execution.twap.fetch_ipo_calendar",
                    return_value=mock_data):
            dc = DailyCycle(DailyCycleConfig(enable_macro=False))
            res = dc.run(asof=datetime(2024, 6, 1))
            assert res.ok
            assert len(res.ipo_calendar) == 2
            # upcoming 只含未来 1 个
            assert len(res.ipo_upcoming) == 1
            assert res.ipo_upcoming[0]["code"] == "001248"
            assert res.ipo_upcoming[0]["name"] == "华润新能源"
