"""Mock LLM Client(测试用)。"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class LLMClientProtocol(Protocol):
    """LLM Client 接口(供 Mock 与真实实现共享)。"""

    async def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> "LLMResponse":
        ...


@dataclass
class LLMResponse:
    """LLM 响应。"""

    content: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


class MockLLMClient:
    """Mock LLM Client(测试用)。

    支持:
    - 预设响应队列(按调用顺序返回)
    - 模式匹配(根据 messages 内容返回特定响应)
    - 模拟延迟
    - 调用记录
    """

    def __init__(
        self,
        responses: list[str] | None = None,
        default_response: str = "mock response",
        default_tokens_in: int = 100,
        default_tokens_out: int = 50,
        default_cost_usd: float = 0.001,
        latency_ms: int = 0,
    ) -> None:
        self._responses: list[str] = list(responses or [])
        self._response_index = 0
        self._default_response = default_response
        self._default_tokens_in = default_tokens_in
        self._default_tokens_out = default_tokens_out
        self._default_cost_usd = default_cost_usd
        self._latency_ms = latency_ms
        self._calls: list[dict[str, Any]] = []

    async def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """完成对话。"""
        start = time.monotonic()
        self._calls.append({"messages": messages, "model": model, "kwargs": kwargs})

        if self._latency_ms > 0:
            await asyncio.sleep(self._latency_ms / 1000.0)

        if self._response_index < len(self._responses):
            content = self._responses[self._response_index]
            self._response_index += 1
        else:
            content = self._default_response

        duration_ms = int((time.monotonic() - start) * 1000)
        return LLMResponse(
            content=content,
            model=model or "mock-model",
            tokens_in=self._default_tokens_in,
            tokens_out=self._default_tokens_out,
            cost_usd=self._default_cost_usd,
            duration_ms=duration_ms,
        )

    @property
    def call_count(self) -> int:
        """已调用次数。"""
        return len(self._calls)

    @property
    def last_call(self) -> dict[str, Any] | None:
        """最近一次调用参数。"""
        return self._calls[-1] if self._calls else None

    def assert_called_with(self, expected_substring: str) -> None:
        """断言最近一次调用包含预期子串。"""
        assert self.last_call is not None, "MockLLMClient not called"
        last_user = next(
            (m for m in reversed(self.last_call["messages"]) if m.get("role") == "user"),
            None,
        )
        assert last_user is not None, "no user message in last call"
        content = str(last_user.get("content", ""))
        assert expected_substring in content, f"expected {expected_substring!r} in {content!r}"


__all__ = ["LLMClientProtocol", "LLMResponse", "MockLLMClient"]