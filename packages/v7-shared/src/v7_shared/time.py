"""v7 时间工具。"""

from __future__ import annotations

from datetime import datetime, timezone


def utcnow() -> datetime:
    """返回当前 UTC 时间(时区感知)。"""
    return datetime.now(tz=timezone.utc)


def parse_iso(s: str) -> datetime:
    """解析 ISO 8601 字符串为 datetime。"""
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return datetime.fromisoformat(s)


def format_iso(dt: datetime) -> str:
    """格式化为 ISO 8601 字符串(统一 UTC + 末尾 'Z')。"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def elapsed_seconds(start: datetime, end: datetime | None = None) -> float:
    """计算两个时间点之间的秒数(end 默认 now)。"""
    if end is None:
        end = utcnow()
    return (end - start).total_seconds()


__all__ = ["utcnow", "parse_iso", "format_iso", "elapsed_seconds"]