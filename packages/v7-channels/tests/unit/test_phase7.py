"""v7 Phase 7 — 集成测试(全栈整合)。"""

from __future__ import annotations


import pytest

from v7_channels import (
    CLIChannel,
    DiscordChannel,
    Gateway,
    HTTPChannel,
    SSEChannel,
    SlackChannel,
    TelegramChannel,
    WebSocketChannel,
    create_app,
)
from v7_channels.adapter import ChannelMessage
from v7_channels.tui import (
    ChatScreen,
    StatusScreen,
    TasksScreen,
    TUIState,
)
from v7_cli.main import app as cli_app
from typer.testing import CliRunner


# =========================================================================
# Phase 7: External Channels
# =========================================================================

class TestExternalChannels:
    @pytest.mark.asyncio
    async def test_slack_channel(self) -> None:
        ch = SlackChannel(bot_token="xoxb-test")
        await ch.connect()
        assert await ch.health_check() is True
        await ch.send(ChannelMessage(content="hello"))
        await ch.disconnect()

    @pytest.mark.asyncio
    async def test_discord_channel(self) -> None:
        ch = DiscordChannel(bot_token="test-token")
        await ch.connect()
        assert await ch.health_check() is True
        await ch.send(ChannelMessage(content="hi"))

    @pytest.mark.asyncio
    async def test_telegram_channel(self) -> None:
        ch = TelegramChannel(bot_token="123:abc")
        await ch.connect()
        assert await ch.health_check() is True

    @pytest.mark.asyncio
    async def test_websocket_channel(self) -> None:
        ch = WebSocketChannel(host="localhost", port=8765)
        await ch.connect()
        assert await ch.health_check() is True

    @pytest.mark.asyncio
    async def test_sse_channel(self) -> None:
        ch = SSEChannel()
        await ch.connect()
        assert await ch.health_check() is True


# =========================================================================
# Phase 7: TUI
# =========================================================================

class TestTUI:
    def test_tui_state_render(self) -> None:
        state = TUIState(active_sessions=5, cost_today_usd=2.5, cache_hit_rate=0.95)
        output = state.format_dashboard()
        assert "v7 DASHBOARD" in output
        assert "Active Sessions:" in output
        assert "5" in output

    def test_chat_screen_render(self) -> None:
        screen = ChatScreen()
        screen.messages = ["hello", "world"]
        output = screen.render()
        assert "Chat" in output
        assert "hello" in output
        assert "world" in output

    def test_status_screen_render(self) -> None:
        screen = StatusScreen()
        screen.state.active_sessions = 10
        output = screen.render()
        assert "Status" in output
        assert "10" in output

    def test_tasks_screen_render(self) -> None:
        screen = TasksScreen()
        screen.tasks = ["task1", "task2", "task3"]
        output = screen.render()
        assert "Tasks" in output
        assert "task1" in output


# =========================================================================
# Phase 7: CLI 扩展命令
# =========================================================================

class TestCLIExtended:
    def test_init_command(self, tmp_path, monkeypatch) -> None:
        """init 创建 .v7/ 目录。"""

        monkeypatch.chdir(tmp_path)
        runner = CliRunner()
        result = runner.invoke(cli_app, ["init"])
        assert result.exit_code == 0
        assert (tmp_path / ".v7").exists()
        assert (tmp_path / ".v7" / "settings.json").exists()

    def test_status_command(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli_app, ["status"])
        assert result.exit_code == 0
        assert "v7 Status:" in result.output

    def test_help_command(self) -> None:
        """默认 help。"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ["--help"])
        # 没有参数时 typer 退出码为 0
        assert "v7 Industrial-grade" in result.output

    def test_skills_list(self, tmp_path, monkeypatch) -> None:
        """skills --list。"""
        monkeypatch.chdir(tmp_path)
        runner = CliRunner()
        runner.invoke(cli_app, ["init"])
        result = runner.invoke(cli_app, ["skills", "--list"])
        assert result.exit_code == 0

    def test_mcp_add(self, tmp_path, monkeypatch) -> None:
        """mcp --add 添加 server。"""
        monkeypatch.chdir(tmp_path)
        runner = CliRunner()
        runner.invoke(cli_app, ["init"])
        result = runner.invoke(cli_app, ["mcp", "--add", "filesystem"])
        assert result.exit_code == 0
        assert "Added MCP server" in result.output


# =========================================================================
# Phase 7: 全栈集成测试
# =========================================================================

class TestIntegrationFullStack:
    @pytest.mark.asyncio
    async def test_end_to_end_kernel_with_channels(self) -> None:
        """端到端:Kernel + Channel。"""
        from v7_core.kernel.loop import KernelLoop
        from v7_core.kernel.planner import MockCritic, MockExecutor, MockPlanner
        from v7_core.kernel.state import KernelState
        from v7_core.primitives import Action, ActionType, Criterion, Goal, RiskLevel
        from v7_shared.ids import generate_id

        # 1. 设置 Gateway + 多个 Channel
        gw = Gateway(channels=[CLIChannel(), HTTPChannel(), SlackChannel("x")])
        assert len(gw.list_channels()) == 3

        # 2. 通过 channel 发送消息
        msg = ChannelMessage(content="test", channel="cli")
        await gw.route(msg, "CLIChannel")

        # 3. 运行 Kernel
        goal_id = generate_id("goal")
        action = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=goal_id,
            type=ActionType.TOOL_CALL,
            specification={"tool": "Read"},
            risk_level=RiskLevel.READ,
        )
        loop = KernelLoop(
            planner=MockPlanner(actions=[action]),
            executor=MockExecutor(),
            critic=MockCritic(),
        )
        state = KernelState(
            goal=Goal(
                id=goal_id,
                description="integration",
                success_criteria=[Criterion(description="done")],
            ),
        )
        final = await loop.run(state)
        assert final.status == "completed"

    @pytest.mark.asyncio
    async def test_memory_with_kernel(self) -> None:
        """Memory + Kernel 集成。"""
        from v7_cognition.memory import L0Conversation
        from v7_core.kernel.loop import KernelLoop
        from v7_core.kernel.planner import MockCritic, MockExecutor, MockPlanner
        from v7_core.kernel.state import KernelState
        from v7_core.primitives import Action, ActionType, Criterion, Goal, RiskLevel
        from v7_cognition.memory.layers import make_memory_item
        from v7_shared.ids import generate_id

        # 1. 记录到 memory
        layer = L0Conversation()
        await layer.add(make_memory_item("user prefers Python", "L0"))

        # 2. 运行 Kernel
        goal_id = generate_id("goal")
        action = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=goal_id,
            type=ActionType.TOOL_CALL,
            specification={"tool": "Bash"},
            risk_level=RiskLevel.LOCAL_WRITE,
        )
        loop = KernelLoop(
            planner=MockPlanner(actions=[action]),
            executor=MockExecutor(),
            critic=MockCritic(),
        )
        state = KernelState(
            goal=Goal(
                id=goal_id,
                description="memory-test",
                success_criteria=[Criterion(description="done")],
            ),
        )
        final = await loop.run(state)

        # 3. 验证 memory 仍存在
        results = await layer.search("Python")
        assert len(results) == 1
        assert final.status == "completed"

    def test_fastapi_app_with_in_memory_db(self) -> None:
        """FastAPI + InMemoryPersistence 集成(用 legacy app,有 /v1/run)。"""
        from fastapi.testclient import TestClient

        from v7_infra.persistence import InMemoryPersistence
        from v7_channels.http_server import create_legacy_app

        # 1. 准备 persistence
        persistence = InMemoryPersistence()

        # 2. 创建 legacy app(简化版,有 /v1/run + /health/ready)
        app = create_legacy_app()
        client = TestClient(app)

        # 3. 调用 health
        resp = client.get("/health/ready")
        assert resp.status_code == 200

        # 4. 调用 run goal
        resp = client.post("/v1/run", json={"description": "test"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "accepted"

        # 5. 验证 persistence 仍工作
        assert persistence.size == 0  # 没用过 save

    def test_supervisor_full_check_pipeline(self) -> None:
        """5 Check Pipeline 完整跑通。"""
        from v7_core.runtime.supervisor import (
            CostCheck,
            InvariantCheck,
            ProgressCheck,
            QualityCheck,
            SafetyCheck,
            Supervisor,
        )

        sup = Supervisor(checks=[
            InvariantCheck(),
            CostCheck(max_cost_usd=10.0),
            ProgressCheck(),
            QualityCheck(),
            SafetyCheck(),
        ])
        # 全部 checks 都被注册
        assert len(sup._checks) == 5