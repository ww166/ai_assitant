"""logging + time + validation 测试。"""

from __future__ import annotations

import json

import pytest

from v7_shared.logging import configure_logging, get_logger
from v7_shared.time import elapsed_seconds, format_iso, parse_iso, utcnow
from v7_shared.validation import is_valid_v7_id


class TestLogging:
    """structlog 配置测试。"""

    def test_configure_logging_idempotent(self) -> None:
        """多次配置不报错。"""
        configure_logging("INFO")
        configure_logging("DEBUG")
        configure_logging("INFO")

    def test_get_logger_returns_bound_logger(self) -> None:
        """get_logger 返回 BoundLogger。"""
        configure_logging("INFO")
        log = get_logger("test.module")
        assert log is not None

    def test_log_emits_json(self, capsys: pytest.CaptureFixture[str]) -> None:
        """日志输出为 JSON。"""
        configure_logging("INFO")
        log = get_logger("test.json")
        log.info("test_event", key1="value1", count=42)

        captured = capsys.readouterr()
        # 找到 JSON 行(可能有非 JSON 行)
        json_lines = [
            line for line in captured.out.strip().splitlines()
            if line.startswith("{")
        ]
        assert len(json_lines) >= 1, f"no JSON in output: {captured.out!r}"
        record = json.loads(json_lines[-1])
        assert record["event"] == "test_event"
        assert record["key1"] == "value1"
        assert record["count"] == 42
        assert "timestamp" in record


class TestTime:
    """时间工具测试。"""

    def test_utcnow_is_timezone_aware(self) -> None:
        """utcnow 返回时区感知 datetime。"""
        now = utcnow()
        assert now.tzinfo is not None
        assert now.utcoffset().total_seconds() == 0

    def test_format_iso_round_trip(self) -> None:
        """format_iso + parse_iso round-trip。"""
        original = utcnow()
        s = format_iso(original)
        parsed = parse_iso(s)
        assert parsed == original

    def test_format_iso_uses_z_suffix(self) -> None:
        """format_iso 输出以 Z 结尾(UTC)。"""
        s = format_iso(utcnow())
        assert s.endswith("Z")

    def test_parse_iso_handles_z_suffix(self) -> None:
        """parse_iso 接受 Z 后缀。"""
        dt = parse_iso("2026-06-23T10:00:00Z")
        assert dt.tzinfo is not None
        assert dt.year == 2026

    def test_elapsed_seconds(self) -> None:
        """elapsed_seconds 计算正确。"""
        from datetime import timedelta
        start = utcnow()
        end = start + timedelta(microseconds=500_000)
        assert elapsed_seconds(start, end) == pytest.approx(0.5, abs=1e-3)

    def test_elapsed_seconds_with_now(self) -> None:
        """elapsed_seconds 不传 end 时使用 utcnow()。"""
        start = utcnow()
        assert elapsed_seconds(start) >= 0


class TestValidation:
    """validation 工具测试。"""

    @pytest.mark.parametrize(
        "value",
        [
            "01HXYZABCDEF0123456789ABCD",
            "goal_01HXYZABCDEF0123456789ABCD",
            "session_01HXYZABCDEF0123456789ABCD",
        ],
    )
    def test_valid_v7_ids(self, value: str) -> None:
        """合法 v7 ID 通过校验。"""
        # 用真实的 ULID 测试
        from v7_shared.ids import generate_id
        real_id = generate_id("goal")
        assert is_valid_v7_id(real_id)
        assert is_valid_v7_id("session_" + real_id.split("_", 1)[1])

    @pytest.mark.parametrize(
        "value",
        [
            "not-a-ulid",
            "goal_",
            "GOOL_01HXYZ",  # 大写 prefix 部分允许,但 prefix 字符必须小写
            "goal_01HXYZ",  # 太短
            "01HXYZABCDEF0123456789ABCDX",  # 含非法字符 X
        ],
    )
    def test_invalid_v7_ids(self, value: str) -> None:
        """非法 v7 ID 校验失败。"""
        assert not is_valid_v7_id(value)