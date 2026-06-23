"""v7 LLM Client 测试(Mock 模式,无需真实 API key)。"""

from __future__ import annotations

import pytest

from v7_infra.llm import (
    LLMClient,
    LLMConfig,
    LLMProvider,
    LLMRunStats,
    LLMResponse,
)


class TestLLMConfig:
    def test_default_config(self) -> None:
        c = LLMConfig()
        assert c.provider == LLMProvider.ANTHROPIC
        assert c.temperature == 0.0
        assert c.max_retries == 3

    def test_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("V7_LLM_PROVIDER", "openai")
        monkeypatch.setenv("V7_LLM_MODEL", "openai/gpt-4o")
        monkeypatch.setenv("V7_LLM_TEMPERATURE", "0.7")
        c = LLMConfig.from_env()
        assert c.provider == LLMProvider.OPENAI
        assert c.model == "openai/gpt-4o"
        assert c.temperature == 0.7


class TestLLMClientMock:
    @pytest.mark.asyncio
    async def test_complete_in_mock_mode(self) -> None:
        """无 API key 时使用 Mock 模式。"""
        c = LLMConfig(provider=LLMProvider.MOCK, model="mock-model")
        client = LLMClient(c)
        response, stats = await client.complete(
            messages=[{"role": "user", "content": "write hello in python"}]
        )
        assert isinstance(response, LLMResponse)
        assert "hello" in response.content.lower() or "print" in response.content.lower()
        assert isinstance(stats, LLMRunStats)
        assert stats.provider == "mock"

    @pytest.mark.asyncio
    async def test_complete_test_response(self) -> None:
        """test 关键词触发 test response。"""
        client = LLMClient(LLMConfig(provider=LLMProvider.MOCK))
        response, _ = await client.complete(
            messages=[{"role": "user", "content": "write a test for hello"}]
        )
        assert "unittest" in response.content or "assert" in response.content

    @pytest.mark.asyncio
    async def test_complete_generic(self) -> None:
        """通用响应。"""
        client = LLMClient(LLMConfig(provider=LLMProvider.MOCK))
        response, _ = await client.complete(
            messages=[{"role": "user", "content": "what is the weather?"}]
        )
        assert "Mock response" in response.content or len(response.content) > 0


class TestCostEstimation:
    def test_estimate_cost_claude(self) -> None:
        from v7_infra.llm.client import _estimate_cost, LLMTokens

        tokens = LLMTokens(input_tokens=1_000_000, output_tokens=0)
        cost = _estimate_cost("anthropic/claude-sonnet-4-6", tokens)
        assert cost == pytest.approx(3.0, abs=0.01)

    def test_estimate_cost_gpt4(self) -> None:
        from v7_infra.llm.client import _estimate_cost, LLMTokens

        tokens = LLMTokens(input_tokens=0, output_tokens=1_000_000)
        cost = _estimate_cost("openai/gpt-4o", tokens)
        assert cost == pytest.approx(10.0, abs=0.01)

    def test_estimate_cost_unknown(self) -> None:
        from v7_infra.llm.client import _estimate_cost, LLMTokens

        tokens = LLMTokens(input_tokens=1000, output_tokens=1000)
        cost = _estimate_cost("unknown/model", tokens)
        assert cost == 0.0


class TestLLMIntegrationWithKernel:
    @pytest.mark.asyncio
    async def test_llm_planner_with_kernel_loop(self) -> None:
        """LLMPlanner + MockExecutor + KernelLoop 集成。"""
        from v7_core.kernel.llm_planner import LLMPlanner
        from v7_core.kernel.loop import KernelLoop
        from v7_core.kernel.planner import MockCritic, MockExecutor
        from v7_core.kernel.state import KernelState
        from v7_core.primitives import Criterion, Goal
        from v7_infra.llm import LLMClient, LLMConfig, LLMProvider
        from v7_shared.ids import generate_id

        llm = LLMClient(LLMConfig(provider=LLMProvider.MOCK))
        planner = LLMPlanner(llm)
        executor = MockExecutor()

        loop = KernelLoop(
            planner=planner,
            executor=executor,
            critic=MockCritic(),
            max_iterations=3,
        )

        state = KernelState(
            goal=Goal(
                id=generate_id("goal"),
                description="write a hello world python function",
                success_criteria=[Criterion(description="function defined")],
            ),
        )
        final = await loop.run(state)
        # LLM mock 会返回 TOOL_CALL action, executor 会执行
        assert final.iterations_used >= 1
        assert final.status in ("completed", "running")


class TestAllProviders:
    """6 个 provider 全部可创建。"""

    @pytest.mark.parametrize(
        "provider",
        [
            LLMProvider.ANTHROPIC,
            LLMProvider.OPENAI,
            LLMProvider.GOOGLE,
            LLMProvider.AZURE,
            LLMProvider.BEDROCK,
            LLMProvider.COHERE,
            LLMProvider.MOCK,
        ],
    )
    def test_provider_enum(self, provider: LLMProvider) -> None:
        c = LLMConfig(provider=provider)
        assert c.provider == provider
        client = LLMClient(c)
        assert client is not None

