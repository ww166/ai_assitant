"""v7 结构化错误基类与子类目录。

设计原则(I-7):
- 所有 v7 错误必须继承 V7Error
- 错误是 class,不是字符串或 dict
- 包含 code / severity / retryable / details / timestamp
- 可序列化(to_dict),便于日志与跨进程传递
- 支持 exception chain(`raise ... from e`)
"""

from __future__ import annotations

from abc import ABC
from datetime import datetime, timezone
from typing import Any, ClassVar


class V7Error(ABC, Exception):
    """v7 错误基类(所有 v7 错误必须继承)。

    Attributes:
        code: 全局唯一错误码(大写 + 下划线),用于机器识别。
        severity: 严重级别 — info / warning / error / critical。
        retryable: 是否可安全重试(配合 Recovery Engine)。
    """

    code: ClassVar[str] = "V7_ERROR"
    severity: ClassVar[str] = "error"
    retryable: ClassVar[bool] = False

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
        dev: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict[str, Any] = details or {}
        self.dev = dev  # 面向开发者的技术细节(不暴露给用户)
        self.timestamp = datetime.now(tz=timezone.utc)

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code!r}, message={self.message!r})"

    def to_dict(self) -> dict[str, Any]:
        """序列化为 dict(便于日志与跨进程传递)。"""
        return {
            "type": type(self).__name__,
            "code": self.code,
            "severity": self.severity,
            "retryable": self.retryable,
            "message": self.message,
            "details": self.details,
            "dev": self.dev,
            "timestamp": self.timestamp.isoformat(),
        }


__all__ = ["V7Error"]