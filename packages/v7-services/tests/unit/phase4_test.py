"""v7-services Phase 4 测试(MCP + A2A + Tools + Skills + Prompt)。"""

from __future__ import annotations

import pytest

from v7_core.prompt import PromptBuilder, PromptComponent
from v7_services.a2a import (
    A2AClient,
    A2AMessage,
    A2AServer,
    AgentCard,
    CapabilityNegotiator,
)
from v7_services.mcp import MCPClient, MCPManager, MCPServer, MCPTool
from v7_services.skills import Skill, SkillRegistry
from v7_services.tools import (
    ToolDefinition,
    ToolInvoker,
    ToolRegistry,
    ToolRiskLevel,
)


# =========================================================================
# MCP
# =========================================================================

class TestMCPClient:
    @pytest.mark.asyncio
    async def test_connect_and_call(self) -> None:
        client = MCPClient("test")
        await client.connect()
        await client.register_tool(MCPTool(name="echo", description="x"))
        result = await client.call("echo", {"k": "v"})
        assert result.success is True
        await client.disconnect()

    @pytest.mark.asyncio
    async def test_call_not_connected(self) -> None:
        client = MCPClient("test")
        result = await client.call("x", {})
        assert result.success is False

    @pytest.mark.asyncio
    async def test_call_unknown_tool(self) -> None:
        client = MCPClient("test")
        await client.connect()
        result = await client.call("nope", {})
        assert result.success is False
        await client.disconnect()


class TestMCPServer:
    @pytest.mark.asyncio
    async def test_handle_tools_list(self) -> None:
        server = MCPServer("test")
        server.register_tool(MCPTool(name="x", description="d", input_schema={"type": "object"}))
        resp = await server.handle_request({"method": "tools/list"})
        assert len(resp["tools"]) == 1
        assert resp["tools"][0]["name"] == "x"

    @pytest.mark.asyncio
    async def test_handle_tools_call(self) -> None:
        server = MCPServer("test")
        server.register_tool(MCPTool(name="echo"))
        resp = await server.handle_request({
            "method": "tools/call",
            "params": {"name": "echo", "arguments": {"k": "v"}},
        })
        assert "content" in resp

    @pytest.mark.asyncio
    async def test_handle_unknown_method(self) -> None:
        server = MCPServer("test")
        resp = await server.handle_request({"method": "nope"})
        assert "error" in resp


class TestMCPManager:
    @pytest.mark.asyncio
    async def test_whitelist_check(self) -> None:
        mgr = MCPManager(whitelist=["allowed"])
        assert mgr.is_whitelisted("allowed") is True
        assert mgr.is_whitelisted("blocked") is False

    @pytest.mark.asyncio
    async def test_connect_blocked(self) -> None:
        mgr = MCPManager(whitelist=["allowed"])
        client = await mgr.connect("blocked")
        assert client is None

    @pytest.mark.asyncio
    async def test_connect_and_call(self) -> None:
        mgr = MCPManager(whitelist=["ok"])
        client = await mgr.connect("ok")
        assert client is not None
        assert "ok" in mgr.connected_servers


# =========================================================================
# A2A
# =========================================================================

class TestA2A:
    def test_agent_card_default(self) -> None:
        card = AgentCard(name="test", url="http://localhost:8765")
        assert card.name == "test"
        assert "text" in card.input_modes

    def test_capability_negotiation_shared(self) -> None:
        local = AgentCard(name="L", capabilities=["chat", "research", "code"])
        remote = AgentCard(name="R", capabilities=["research", "code", "summarize"])
        neg = CapabilityNegotiator(local)
        result = neg.negotiate(remote)
        assert "research" in result["shared"]
        assert "code" in result["shared"]
        assert "chat" in result["local_only"]
        assert "summarize" in result["remote_only"]

    def test_capability_can_delegate(self) -> None:
        local = AgentCard(name="L", capabilities=["chat"])
        remote = AgentCard(name="R", capabilities=["research", "chat"])
        neg = CapabilityNegotiator(local)
        # 远程 agent 有 capability 即可被委托
        assert neg.can_delegate(remote, "chat") is True
        assert neg.can_delegate(remote, "research") is True  # 远程有 research
        # 远程没有的 capability 不可被委托
        assert neg.can_delegate(remote, "unknown_capability") is False

    @pytest.mark.asyncio
    async def test_a2a_server_handle_message(self) -> None:
        card = AgentCard(name="server", capabilities=["x"])
        server = A2AServer(card)
        msg = A2AMessage(role="user", parts=[{"type": "text", "text": "hi"}])
        response = await server.handle_message(msg)
        assert response.role == "agent"


# =========================================================================
# Tools
# =========================================================================

class TestToolRegistry:
    def test_register_and_get(self) -> None:
        reg = ToolRegistry()

        async def handler(**kwargs):
            return "ok"

        tool = ToolDefinition(
            name="echo",
            description="echo input",
            risk_level=ToolRiskLevel.LOW,
            handler=handler,
        )
        reg.register(tool)
        assert reg.get("echo") is tool
        assert reg.unregister("echo") is True
        assert reg.get("echo") is None

    def test_list_by_risk(self) -> None:
        reg = ToolRegistry()

        async def h(**k):
            return "x"

        reg.register(ToolDefinition(name="low", description="x", risk_level=ToolRiskLevel.LOW, handler=h))
        reg.register(ToolDefinition(name="high", description="x", risk_level=ToolRiskLevel.HIGH, handler=h))
        lows = reg.list_by_risk(ToolRiskLevel.LOW)
        assert len(lows) == 1


class TestToolInvoker:
    @pytest.mark.asyncio
    async def test_invoke_allowed_tool(self) -> None:
        reg = ToolRegistry()

        async def handler(**kwargs):
            return f"echo: {kwargs}"

        reg.register(ToolDefinition(
            name="echo",
            description="x",
            risk_level=ToolRiskLevel.LOW,
            handler=handler,
        ))
        invoker = ToolInvoker(reg)
        result = await invoker.invoke("echo", {"k": "v"})
        assert result.success is True

    @pytest.mark.asyncio
    async def test_invoke_blocked_high_risk(self) -> None:
        reg = ToolRegistry()

        async def handler(**kwargs):
            return "x"

        reg.register(ToolDefinition(
            name="danger",
            description="x",
            risk_level=ToolRiskLevel.CRITICAL,
            handler=handler,
        ))
        invoker = ToolInvoker(reg)
        # 默认 approved = {LOW, MEDIUM},critical 不在
        result = await invoker.invoke("danger", {})
        assert result.success is False
        assert "not authorized" in result.error

    @pytest.mark.asyncio
    async def test_invoke_unknown_tool(self) -> None:
        invoker = ToolInvoker(ToolRegistry())
        result = await invoker.invoke("nope", {})
        assert result.success is False

    @pytest.mark.asyncio
    async def test_invoke_handler_exception(self) -> None:
        reg = ToolRegistry()

        async def handler(**kwargs):
            raise ValueError("boom")

        reg.register(ToolDefinition(
            name="bad",
            description="x",
            risk_level=ToolRiskLevel.LOW,
            handler=handler,
        ))
        invoker = ToolInvoker(reg)
        result = await invoker.invoke("bad", {})
        assert result.success is False
        assert "boom" in result.error


# =========================================================================
# Skills
# =========================================================================

class TestSkillRegistry:
    def test_register_and_get(self) -> None:
        reg = SkillRegistry()
        skill = Skill(
            name="python_expert",
            description="Python programming expert",
            instructions="Use Python best practices",
        )
        reg.register(skill)
        assert reg.get("python_expert") is skill

    def test_register_missing_name_raises(self) -> None:
        reg = SkillRegistry()
        with pytest.raises(ValueError, match="name"):
            reg.register(Skill(name="", description="x", instructions="y"))

    def test_register_missing_instructions_raises(self) -> None:
        reg = SkillRegistry()
        with pytest.raises(ValueError, match="instructions"):
            reg.register(Skill(name="x", description="y", instructions=""))

    def test_search(self) -> None:
        reg = SkillRegistry()
        reg.register(Skill(name="python", description="Python programming", instructions="x"))
        reg.register(Skill(name="rust", description="Rust systems", instructions="y"))
        results = reg.search("python")
        assert len(results) == 1
        assert results[0].name == "python"


# =========================================================================
# Prompt Builder
# =========================================================================

class TestPromptBuilder:
    def test_build_with_components(self) -> None:
        builder = PromptBuilder()
        builder.add(PromptComponent(name="system", content="You are helpful", order=0))
        builder.add(PromptComponent(name="task", content="Write hello world", order=1))
        messages = builder.build()
        assert messages[0]["role"] == "system"
        assert "helpful" in messages[0]["content"]

    def test_cache_key_consistent(self) -> None:
        builder = PromptBuilder()
        builder.add(PromptComponent(name="sys", content="deterministic content"))
        builder.build()
        k1 = builder.get_cache_key("system")
        builder2 = PromptBuilder()
        builder2.add(PromptComponent(name="sys", content="deterministic content"))
        builder2.build()
        k2 = builder2.get_cache_key("system")
        assert k1 == k2
        assert k1 is not None
        assert len(k1) == 64  # SHA-256 hex

    def test_cache_key_changes_with_content(self) -> None:
        builder1 = PromptBuilder()
        builder1.add(PromptComponent(name="s", content="version 1"))
        builder1.build()
        builder2 = PromptBuilder()
        builder2.add(PromptComponent(name="s", content="version 2"))
        builder2.build()
        assert builder1.get_cache_key("system") != builder2.get_cache_key("system")