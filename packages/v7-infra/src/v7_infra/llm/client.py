"""v7 LLMClient(LiteLLM 集成)。

生产环境使用 LiteLLM 统一接口,支持 6+ providers:
- Anthropic (Claude)
- OpenAI (GPT-4)
- Google (Gemini)
- Azure OpenAI
- AWS Bedrock
- Cohere

简化:如果未安装 litellm,使用 MockLLMClient(回退)。
"""

from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from v7_testing.mocks.llm import LLMResponse, MockLLMClient


class LLMProvider(str, Enum):
    """支持的 LLM provider。"""

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    AZURE = "azure"
    BEDROCK = "bedrock"
    COHERE = "cohere"
    MOCK = "mock"


@dataclass
class LLMConfig:
    """LLM 配置。"""

    provider: LLMProvider = LLMProvider.ANTHROPIC
    model: str = "anthropic/claude-sonnet-4-6"
    api_key: str | None = None
    base_url: str | None = None
    timeout_seconds: float = 60.0
    max_retries: int = 3
    temperature: float = 0.0

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """从环境变量加载。"""
        provider_str = os.environ.get("V7_LLM_PROVIDER", "anthropic")
        try:
            provider = LLMProvider(provider_str)
        except ValueError:
            provider = LLMProvider.ANTHROPIC

        return cls(
            provider=provider,
            model=os.environ.get("V7_LLM_MODEL", "anthropic/claude-sonnet-4-6"),
            api_key=os.environ.get("V7_LLM_API_KEY") or os.environ.get("ANTHROPIC_API_KEY"),
            base_url=os.environ.get("V7_LLM_BASE_URL"),
            timeout_seconds=float(os.environ.get("V7_LLM_TIMEOUT", "60")),
            max_retries=int(os.environ.get("V7_LLM_MAX_RETRIES", "3")),
            temperature=float(os.environ.get("V7_LLM_TEMPERATURE", "0")),
        )


@dataclass
class LLMTokens:
    """Token 使用统计。"""

    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class LLMRunStats:
    """单次 LLM 调用的统计。"""

    total_tokens: LLMTokens = field(default_factory=LLMTokens)
    cost_usd: float = 0.0
    duration_ms: int = 0
    model: str = ""
    provider: str = ""


# Claude / GPT-4 价格(每 1M tokens,USD)
_PRICING = {
    "anthropic/claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
    "anthropic/claude-haiku-4-5": {"input": 0.25, "output": 1.25},
    "openai/gpt-4o": {"input": 2.5, "output": 10.0},
    "openai/gpt-4o-mini": {"input": 0.15, "output": 0.6},
    "google/gemini-2.0-flash": {"input": 0.075, "output": 0.3},
}


def _estimate_cost(model: str, tokens: LLMTokens) -> float:
    """估算成本。"""
    pricing = _PRICING.get(model, {"input": 0, "output": 0})
    cost = (
        tokens.input_tokens * pricing["input"] / 1_000_000
        + tokens.output_tokens * pricing["output"] / 1_000_000
    )
    return round(cost, 6)


class LLMClient:
    """v7 LLM Client(LiteLLM 统一接口)。"""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self._config = config or LLMConfig.from_env()
        self._client: Any = None
        self._initialized = False
        self._use_litellm = False

    async def _ensure_initialized(self) -> None:
        """惰性初始化 litellm client。"""
        if self._initialized:
            return

        try:
            import litellm  # type: ignore[import-untyped]

            self._use_litellm = True
            # 设置 API key
            if self._config.api_key:
                if self._config.provider == LLMProvider.ANTHROPIC:
                    os.environ["ANTHROPIC_API_KEY"] = self._config.api_key
                elif self._config.provider == LLMProvider.OPENAI:
                    os.environ["OPENAI_API_KEY"] = self._config.api_key
                # ... 其他 provider
        except ImportError:
            self._use_litellm = False

        self._initialized = True

    async def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> tuple[LLMResponse, LLMRunStats]:
        """调用 LLM。"""
        await self._ensure_initialized()

        use_model = model or self._config.model
        use_temp = temperature if temperature is not None else self._config.temperature
        start = time.monotonic()

        if not self._use_litellm or self._config.provider == LLMProvider.MOCK:
            return await self._mock_complete(
                messages, use_model, use_temp, max_tokens, start
            )

        try:
            import litellm  # type: ignore[import-untyped]

            response = await asyncio.wait_for(
                asyncio.to_thread(
                    litellm.completion,
                    model=use_model,
                    messages=messages,
                    temperature=use_temp,
                    max_tokens=max_tokens or 4096,
                    **kwargs,
                ),
                timeout=self._config.timeout_seconds,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
            return self._parse_litellm_response(response, use_model, duration_ms)
        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            return LLMResponse(
                content="",
                model=use_model,
                duration_ms=duration_ms,
            ), LLMRunStats(
                total_tokens=LLMTokens(),
                duration_ms=duration_ms,
                model=use_model,
                provider="timeout",
            )

    async def _mock_complete(
        self,
        messages: list[dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: int | None,
        start: float,
    ) -> tuple[LLMResponse, LLMRunStats]:
        """Mock 实现(无 litellm 或强制 mock)。"""
        # 简化:返回 heuristic response
        user_msg = next(
            (m["content"] for m in reversed(messages) if m.get("role") == "user"),
            "",
        )

        await asyncio.sleep(0.01)  # 模拟延迟

        if "python" in user_msg.lower():
            content = '{"action_type": "TOOL_CALL", "risk_level": "READ", "specification": {"tool": "Write", "args": {"path": "hello.py", "content": "def hello():\\n    print(\'Hello, World!\')"}}, "rationale": "create hello.py"}'
        elif "test" in user_msg.lower():
            content = '{"action_type": "TOOL_CALL", "risk_level": "READ", "specification": {"tool": "Write", "args": {"path": "test_x.py", "content": "import unittest\\n\\nclass TestX(unittest.TestCase):\\n    def test_y(self):\\n        self.assertEqual(1+1, 2)"}}, "rationale": "create test"}'
        else:
            content = '{"action_type": "OBSERVE_ONLY", "specification": {}, "rationale": "Mock generic"}'

        duration_ms = int((time.monotonic() - start) * 1000)

        tokens = LLMTokens(
            input_tokens=len(user_msg.split()) * 2,
            output_tokens=len(content.split()) * 2,
        )
        cost = _estimate_cost(model, tokens)

        return LLMResponse(
            content=content,
            model=model,
            tokens_in=tokens.input_tokens,
            tokens_out=tokens.output_tokens,
            cost_usd=cost,
            duration_ms=duration_ms,
        ), LLMRunStats(
            total_tokens=tokens,
            cost_usd=cost,
            duration_ms=duration_ms,
            model=model,
            provider="mock",
        )

    def _parse_litellm_response(
        self,
        response: Any,
        model: str,
        duration_ms: int,
    ) -> tuple[LLMResponse, LLMRunStats]:
        """解析 litellm 响应。"""
        try:
            content = response.choices[0].message.content or ""
            usage = response.usage
            tokens = LLMTokens(
                input_tokens=getattr(usage, "prompt_tokens", 0),
                output_tokens=getattr(usage, "completion_tokens", 0),
            )
            cost = _estimate_cost(model, tokens)
            return LLMResponse(
                content=content,
                model=model,
                tokens_in=tokens.input_tokens,
                tokens_out=tokens.output_tokens,
                cost_usd=cost,
                duration_ms=duration_ms,
            ), LLMRunStats(
                total_tokens=tokens,
                cost_usd=cost,
                duration_ms=duration_ms,
                model=model,
                provider="litellm",
            )
        except Exception:
            return LLMResponse(content="", model=model, duration_ms=duration_ms), LLMRunStats(
                duration_ms=duration_ms,
                model=model,
            )


class MockLLMClientWrapper:
    """LLMClient 的 Mock 包装(向后兼容 v7-testing)。"""

    def __init__(self, responses: list[str] | None = None) -> None:
        self._mock = MockLLMClient(responses=responses or [])

    async def complete(self, messages: list[dict[str, Any]], **kwargs: Any) -> LLMResponse:
        return await self._mock.complete(messages, **kwargs)


__all__ = [
    "LLMProvider",
    "LLMConfig",
    "LLMClient",
    "LLMResponse",
    "LLMTokens",
    "LLMRunStats",
    "MockLLMClientWrapper",
]

