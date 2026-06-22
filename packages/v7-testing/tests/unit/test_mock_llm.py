"""MockLLMClient 测试。"""

from __future__ import annotations

import pytest

from v7_testing.mocks.llm import LLMClientProtocol, MockLLMClient


class TestMockLLMClient:
    """MockLLMClient 行为。"""

    @pytest.mark.asyncio
    async def test_default_response(self) -> None:
        """未设预设响应时返回默认值。"""
        client = MockLLMClient(default_response="hello")
        resp = await client.complete([{"role": "user", "content": "hi"}])
        assert resp.content == "hello"
        assert resp.model == "mock-model"

    @pytest.mark.asyncio
    async def test_preset_responses_in_order(self) -> None:
        """预设响应按顺序消费。"""
        client = MockLLMClient(responses=["r1", "r2", "r3"])
        assert (await client.complete([])).content == "r1"
        assert (await client.complete([])).content == "r2"
        assert (await client.complete([])).content == "r3"
        # 用完后回到默认值
        assert (await client.complete([])).content == "mock response"

    @pytest.mark.asyncio
    async def test_call_count(self) -> None:
        """call_count 正确。"""
        client = MockLLMClient()
        assert client.call_count == 0
        await client.complete([{"role": "user", "content": "a"}])
        await client.complete([{"role": "user", "content": "b"}])
        assert client.call_count == 2

    @pytest.mark.asyncio
    async def test_last_call_recorded(self) -> None:
        """last_call 记录最近调用。"""
        client = MockLLMClient()
        await client.complete([{"role": "user", "content": "hello"}], model="gpt-4")
        last = client.last_call
        assert last is not None
        assert last["model"] == "gpt-4"

    @pytest.mark.asyncio
    async def test_assert_called_with_passes(self) -> None:
        """assert_called_with 通过。"""
        client = MockLLMClient()
        await client.complete([{"role": "user", "content": "tell me about Python"}])
        client.assert_called_with("Python")

    @pytest.mark.asyncio
    async def test_assert_called_with_fails(self) -> None:
        """assert_called_with 失败。"""
        client = MockLLMClient()
        await client.complete([{"role": "user", "content": "hi"}])
        with pytest.raises(AssertionError):
            client.assert_called_with("Python")

    @pytest.mark.asyncio
    async def test_latency_simulated(self) -> None:
        """延迟被模拟。"""
        client = MockLLMClient(latency_ms=50)
        import time

        start = time.monotonic()
        await client.complete([])
        elapsed = (time.monotonic() - start) * 1000
        assert elapsed >= 50

    def test_protocol_compliance(self) -> None:
        """Protocol 兼容。"""
        assert isinstance(MockLLMClient(), LLMClientProtocol)


class TestMockLLMResponse:
    """LLMResponse 数据类。"""

    def test_response_defaults(self) -> None:
        """默认值。"""
        from v7_testing.mocks.llm import LLMResponse

        r = LLMResponse(content="x", model="m")
        assert r.tokens_in == 0
        assert r.tokens_out == 0
        assert r.cost_usd == 0.0
        assert r.duration_ms == 0