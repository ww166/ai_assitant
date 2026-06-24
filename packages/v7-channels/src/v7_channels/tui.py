"""v7 TUI 终端控制台(Textual 真实 App)。

- 7 个核心域 pane(Goal / Belief / Constraint / Memory / Hook / Multiagent / Orchestration)
- 完整 BINDINGS(vim 风格 hjkl / 命令模式 / 命令面板)
- Reactive 状态 + 自动 SSE 轮询
- 7 种内置命令(:goal / :belief / :memory / :constraint / :hook / :audit / :quit)
- 全部数据通过 HTTP 调 v7 API(同源),不直接读 AppState(隔离)

设计: textual 依赖是可选的。没装 textual 时 V7Client / 旧 stub 类 仍可
import,只有 V7TUI 实际运行才需要 textual。
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, ClassVar, Optional

# 不在模块顶层 import textual — 让 V7Client 和旧 stub 类在没有 textual 的
# 环境也能 import。V7TUI / 7 个 Pane 类惰性 import textual,需要时检查。

try:
    from textual.app import App, ComposeResult
    from textual.binding import Binding
    from textual.containers import Container, Horizontal, Vertical, VerticalScroll
    from textual.reactive import reactive
    from textual.screen import ModalScreen
    from textual.widgets import (
        DataTable,
        Footer,
        Header,
        Input,
        Label,
        ListItem,
        ListView,
        RichLog,
        Static,
    )
    _TEXTUAL_AVAILABLE = True
except ImportError:
    _TEXTUAL_AVAILABLE = False

import httpx


# ---------------------------------------------------------------------------
# 配置 / 客户端
# ---------------------------------------------------------------------------

DEFAULT_ENDPOINT = (os.environ.get("V7_ENDPOINT") if "V7_ENDPOINT" in os.environ else None) or "http://localhost:8080"


class V7Client:
    """HTTP 客户端 — TUI 所有数据都从这里走,不直接读 AppState。"""

    def __init__(self, endpoint: str) -> None:
        self.endpoint = endpoint.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.endpoint, timeout=10.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def get_terminology(self) -> dict:
        r = await self._client.get("/v1/terminology", headers={"X-V7-User": "tui", "X-V7-Role": "admin"})
        r.raise_for_status()
        return r.json()["data"]

    async def get_goals(self, limit: int = 50) -> list[dict]:
        r = await self._client.get(
            f"/v1/goal?limit={limit}", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["items"]

    async def get_beliefs(self, limit: int = 50) -> list[dict]:
        r = await self._client.get(
            f"/v1/belief?limit={limit}", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["items"]

    async def get_constraint_graph(self) -> dict:
        r = await self._client.get(
            "/v1/constraint/graph", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def get_memory_layers(self) -> dict:
        r = await self._client.get(
            "/v1/memory/layers", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def get_hook_events(self) -> list[dict]:
        r = await self._client.get(
            "/v1/hook/events", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["items"]

    async def get_hook_subscriptions(self) -> list[dict]:
        r = await self._client.get(
            "/v1/hook/subscriptions", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def get_multiagent_protocols(self) -> list[dict]:
        r = await self._client.get(
            "/v1/multiagent/protocols", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["items"]

    async def get_audit(self, limit: int = 30) -> list[dict]:
        r = await self._client.get(
            f"/v1/admin/audit?limit={limit}", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def get_cost(self) -> dict:
        r = await self._client.get(
            "/v1/cost", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def get_slo(self) -> dict:
        r = await self._client.get(
            "/v1/slo/summary", headers={"X-V7-User": "tui", "X-V7-Role": "admin"}
        )
        r.raise_for_status()
        return r.json()["data"]

    async def submit_goal(self, description: str, cost_budget_usd: float = 10.0) -> dict:
        r = await self._client.post(
            "/v1/goal",
            params={"description": description, "cost_budget_usd": cost_budget_usd, "priority": 0.5},
            headers={"X-V7-User": "tui", "X-V7-Role": "admin"},
        )
        r.raise_for_status()
        return r.json()["data"]

    async def pause_goal(self, goal_id: str) -> None:
        await self._client.post(
            f"/v1/goal/{goal_id}/pause",
            headers={"X-V7-User": "tui", "X-V7-Role": "admin"},
        )

    async def fire_hook(self, event: str) -> dict:
        r = await self._client.post(
            f"/v1/hook/fire?event={event}",
            json={},
            headers={"X-V7-User": "tui", "X-V7-Role": "admin"},
        )
        r.raise_for_status()
        return r.json()["data"]


# ---------------------------------------------------------------------------
# 7 个 Pane(每个域一个 widget) + StatusBar + CommandInputScreen + V7TUI
# ---------------------------------------------------------------------------
# 当 textual 没装时,提供占位类型让 import 不失败。
if not _TEXTUAL_AVAILABLE:
    class _MissingTextual:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise ImportError(
                "v7 TUI requires 'textual'. Install with: "
                "uv pip install 'v7-channels[tui]'"
            )
    # 给所有 Pane 用同一个占位
    Static = App = ModalScreen = Container = _MissingTextual
    reactive = lambda *a, **k: None  # type: ignore
    Binding = lambda *a, **k: None  # type: ignore
    ComposeResult = None  # type: ignore

class GoalsPane(Static):
    """Goal 列表 + 选中后显示详情。"""

    goals: reactive[list[dict]] = reactive(list, recompose=False)

    def render(self) -> str:
        if not self.goals:
            return "[dim]No goals (press ':goal submit ...' to create)[/dim]"
        lines = ["[bold]Goals[/bold] (most recent first)"]
        for g in self.goals[:10]:
            status = g.get("status", "?")
            desc = (g.get("description") or "")[:40]
            gid = g.get("id", "?")
            phase = g.get("current_phase") or "-"
            budget = g.get("cost_budget_usd", 0) or 0
            lines.append(
                f"  [{status}] {gid[:18]}  {desc:<40}  phase={phase:<10}  budget=${budget}"
            )
        return "\n".join(lines)


class BeliefPane(Static):
    """Belief 列表 + 置信度。"""

    beliefs: reactive[list[dict]] = reactive(list, recompose=False)

    def render(self) -> str:
        if not self.beliefs:
            return "[dim]No beliefs[/dim]"
        lines = ["[bold]Beliefs[/bold] (top 10 by confidence)"]
        for b in sorted(self.beliefs, key=lambda x: -x.get("confidence", 0))[:10]:
            claim = (b.get("claim") or "")[:50]
            conf = b.get("confidence", 0)
            bar = "█" * int(conf * 20) + "░" * (20 - int(conf * 20))
            lines.append(f"  {bar} {conf:.2f}  {claim}")
        return "\n".join(lines)


class ConstraintPane(Static):
    """Constraint 图概览。"""

    graph: reactive[dict] = reactive({"nodes": [], "edges": []}, recompose=False)

    def render(self) -> str:
        nodes = self.graph.get("nodes", [])
        edges = self.graph.get("edges", [])
        lines = [
            "[bold]Constraints[/bold]",
            f"  {len(nodes)} nodes, {len(edges)} edges",
        ]
        for n in nodes[:5]:
            desc = (n.get("predicate") or "")[:40]
            lines.append(f"  · {n.get('id', '?')[:18]}  {desc}")
        if edges:
            lines.append("  [dim]edges:[/dim]")
            for e in edges[:5]:
                rel = e.get("relation", "?")
                lines.append(
                    f"    {rel:<14} {e.get('source', '?')[:14]} → {e.get('target', '?')[:14]}"
                )
        return "\n".join(lines)


class MemoryPane(Static):
    """6 层记忆概览。"""

    layers: reactive[dict] = reactive({}, recompose=False)

    def render(self) -> str:
        if not self.layers:
            return "[dim]No memory layers loaded[/dim]"
        lines = ["[bold]Memory Layers[/bold] (L0~L5)"]
        for layer_id, info in sorted(self.layers.items()):
            count = info.get("item_count", 0)
            name = info.get("name", layer_id)
            lines.append(f"  {layer_id}  {name:<20}  items={count}")
        return "\n".join(lines)


class HookPane(Static):
    """Hook 事件 + 订阅。"""

    events: reactive[list[dict]] = reactive(list, recompose=False)
    subs: reactive[list[dict]] = reactive(list, recompose=False)

    def render(self) -> str:
        lines = [f"[bold]Hooks[/bold]  ({len(self.events)} events, {len(self.subs)} subscriptions)"]
        if self.subs:
            lines.append("  [dim]active subscriptions:[/dim]")
            for s in self.subs[:5]:
                lines.append(
                    f"    {s.get('id', '?')[:18]}  {s.get('event', '?'):<20}  type={s.get('type', '?')}"
                )
        return "\n".join(lines)


class MultiAgentPane(Static):
    """6 协议 + 1 deadlock 状态。"""

    protocols: reactive[list[dict]] = reactive(list, recompose=False)

    def render(self) -> str:
        lines = ["[bold]Multi-Agent[/bold]"]
        for p in self.protocols:
            impl = "[green]✓[/green]" if p.get("implemented") else "[dim]·[/dim]"
            lines.append(f"  {impl}  {p.get('id', '?'):<14}  {p.get('name', '?')}")
        return "\n".join(lines)


class AuditPane(Static):
    """最近 audit log。"""

    entries: reactive[list[dict]] = reactive(list, recompose=False)

    def render(self) -> str:
        if not self.entries:
            return "[dim]No audit entries[/dim]"
        lines = ["[bold]Audit Log[/bold] (most recent)"]
        for e in self.entries[:10]:
            ts = e.get("timestamp", "")[:19]
            action = e.get("action", "?")
            lines.append(f"  {ts}  {action}")
        return "\n".join(lines)


class StatusBar(Static):
    """底部状态栏 — endpoint / cost / SLO 实时。"""

    endpoint: reactive[str] = reactive("")
    cost_text: reactive[str] = reactive("loading...")
    slo_text: reactive[str] = reactive("loading...")
    last_update: reactive[str] = reactive("never")

    def render(self) -> str:
        return (
            f"[bold]v7[/bold] | endpoint: {self.endpoint} | "
            f"cost: {self.cost_text} | slo: {self.slo_text} | "
            f"last refresh: {self.last_update}"
        )


# ---------------------------------------------------------------------------
# 命令面板(Command Mode)
# ---------------------------------------------------------------------------

class CommandInputScreen(ModalScreen):
    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("enter", "submit", "Submit"),
    ]

    def __init__(self, app_ref: "V7TUI") -> None:
        super().__init__()
        self.app_ref = app_ref

    def compose(self) -> ComposeResult:
        yield Container(
            Label("v7 command (try :help, :goal submit ..., :quit):"),
            Input(id="cmd_input", placeholder=":goal submit write a readme"),
        )

    def action_cancel(self) -> None:
        self.dismiss(None)

    async def action_submit(self) -> None:
        cmd = self.query_one("#cmd_input", Input).value.strip()
        if cmd:
            self.dismiss(cmd)
        else:
            self.dismiss(None)


# ---------------------------------------------------------------------------
# 主 App
# ---------------------------------------------------------------------------

class V7TUI(App):
    """v7 TUI 主程序。"""

    CSS = """
    Screen { layout: vertical; }
    #toolbar { height: 1; background: $accent; color: $text; }
    #panes {
        layout: grid;
        grid-size: 2 3;
        grid-columns: 1fr 1fr;
        grid-rows: 1fr 1fr 1fr;
    }
    #panes Static { border: solid $accent; padding: 1 2; margin: 1; }
    #status { height: 1; dock: bottom; }
    """

    BINDINGS: ClassVar[list[Binding]] = [
        # 视图切换
        Binding("g", "show_goals", "Goals"),
        Binding("b", "show_beliefs", "Beliefs"),
        Binding("c", "show_constraints", "Constraints"),
        Binding("m", "show_memory", "Memory"),
        Binding("h", "show_hooks", "Hooks"),
        Binding("a", "show_multiagent", "Agents"),
        Binding("l", "show_audit", "Audit"),
        # 命令
        Binding(":", "command_mode", "Command"),
        Binding("ctrl+r", "refresh", "Refresh"),
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+c", "quit", "Quit"),
        # 视图焦点
        Binding("tab", "focus_next", "Next"),
        Binding("shift+tab", "focus_previous", "Prev"),
    ]

    current_view: reactive[str] = reactive("all")  # all / goals / beliefs / ...

    def __init__(self, endpoint: str = DEFAULT_ENDPOINT) -> None:
        super().__init__()
        self.client = V7Client(endpoint)
        self._terminology: dict = {}
        self._sse_task: asyncio.Task | None = None

    # === 布局 ===

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="panes"):
            yield GoalsPane(id="p_goals")
            yield BeliefPane(id="p_beliefs")
            yield ConstraintPane(id="p_constraints")
            yield MemoryPane(id="p_memory")
            yield HookPane(id="p_hooks")
            yield MultiAgentPane(id="p_multiagent")
            yield AuditPane(id="p_audit")
        yield StatusBar(id="status")
        yield Footer()

    # === 生命周期 ===

    async def on_mount(self) -> None:
        self.query_one(StatusBar).endpoint = self.client.endpoint
        await self._load_terminology()
        await self.refresh_all()
        # 启动 SSE 流订阅
        self._sse_task = asyncio.create_task(self._sse_loop())

    async def on_unmount(self) -> None:
        if self._sse_task:
            self._sse_task.cancel()
        await self.client.close()

    # === 数据加载 ===

    async def _load_terminology(self) -> None:
        try:
            self._terminology = await self.client.get_terminology()
        except Exception as e:
            self.log(f"failed to load terminology: {e}")

    async def refresh_all(self) -> None:
        """拉取所有 pane 的数据。"""
        try:
            goals, beliefs, graph, layers, events, subs, protos, audit = await asyncio.gather(
                self.client.get_goals(),
                self.client.get_beliefs(),
                self.client.get_constraint_graph(),
                self.client.get_memory_layers(),
                self.client.get_hook_events(),
                self.client.get_hook_subscriptions(),
                self.client.get_multiagent_protocols(),
                self.client.get_audit(),
                return_exceptions=True,
            )
            self.query_one("#p_goals", GoalsPane).goals = goals if isinstance(goals, list) else []
            self.query_one("#p_beliefs", BeliefPane).beliefs = beliefs if isinstance(beliefs, list) else []
            self.query_one("#p_constraints", ConstraintPane).graph = graph if isinstance(graph, dict) else {"nodes": [], "edges": []}
            self.query_one("#p_memory", MemoryPane).layers = layers if isinstance(layers, dict) else {}
            self.query_one("#p_hooks", HookPane).events = events if isinstance(events, list) else []
            self.query_one("#p_hooks", HookPane).subs = subs if isinstance(subs, list) else []
            self.query_one("#p_multiagent", MultiAgentPane).protocols = protos if isinstance(protos, list) else []
            self.query_one("#p_audit", AuditPane).entries = audit if isinstance(audit, list) else []
            # status bar
            cost = await self.client.get_cost()
            slo = await self.client.get_slo()
            bar = self.query_one(StatusBar)
            bar.cost_text = f"${cost.get('today_usd', 0):.2f}/${cost.get('budget_usd', 0):.0f}"
            bar.slo_text = (
                f"avail={slo.get('availability_30d_ratio', 1):.3f} "
                f"burn={slo.get('burn_rate_1h', 0):.1f}x"
            )
            from v7_shared.time import utcnow

            bar.last_update = utcnow().strftime("%H:%M:%S")
        except Exception as e:
            self.log(f"refresh_all error: {e}")

    # === SSE 流订阅 ===

    async def _sse_loop(self) -> None:
        """订阅 SSE 实时事件流,新事件触发局部刷新。"""
        url = f"{self.client.endpoint}/v1/events/stream"
        while True:
            try:
                async with self.client._client.stream("GET", url) as r:  # noqa: SLF001
                    async for line in r.aiter_lines():
                        if line.startswith("event: "):
                            event_name = line[7:].strip()
                            # 局部刷新
                            if event_name.startswith("goal."):
                                goals = await self.client.get_goals()
                                self.query_one("#p_goals", GoalsPane).goals = goals
                            elif event_name.startswith("belief."):
                                beliefs = await self.client.get_beliefs()
                                self.query_one("#p_beliefs", BeliefPane).beliefs = beliefs
                            elif event_name.startswith("hook."):
                                subs = await self.client.get_hook_subscriptions()
                                self.query_one("#p_hooks", HookPane).subs = subs
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.log(f"SSE error: {e}; reconnecting in 5s")
                await asyncio.sleep(5)

    # === Actions ===

    async def action_refresh(self) -> None:
        await self.refresh_all()

    async def action_command_mode(self) -> None:
        screen = CommandInputScreen(self)
        result = await self.push_screen_wait(screen)
        if result:
            await self._exec_command(result)

    async def _exec_command(self, cmd: str) -> None:
        """执行命令(冒号开头)。"""
        cmd = cmd.lstrip(":").strip()
        if not cmd:
            return
        parts = cmd.split(maxsplit=1)
        head = parts[0]
        rest = parts[1] if len(parts) > 1 else ""

        try:
            if head == "quit" or head == "q":
                self.exit()
            elif head == "help":
                self._show_help()
            elif head == "goal" and rest.startswith("submit"):
                desc = rest.replace("submit", "", 1).strip()
                if desc:
                    await self.client.submit_goal(desc)
                    await self.refresh_all()
            elif head == "belief" and rest.startswith("list"):
                beliefs = await self.client.get_beliefs()
                self.log(f"{len(beliefs)} beliefs:")
                for b in beliefs[:10]:
                    self.log(f"  {b.get('claim', '?')[:50]} conf={b.get('confidence', 0):.2f}")
            elif head == "memory" and rest.startswith("add"):
                content = rest.replace("add", "", 1).strip()
                if not content:
                    self.log("usage: :memory add <content>")
                    return
                # 通过 memory layer L3 加
                r = await self.client._client.post(  # noqa: SLF001
                    "/v1/memory/L3",
                    json={"content": content, "importance": 0.5},
                    headers={"X-V7-User": "tui", "X-V7-Role": "admin"},
                )
                self.log(f"memory L3 add: {r.status_code}")
            elif head == "hook" and rest.startswith("fire"):
                event = rest.replace("fire", "", 1).strip()
                if not event:
                    self.log("usage: :hook fire <event>")
                    return
                result = await self.client.fire_hook(event)
                self.log(f"fired {event}: {result.get('fired', 0)} hooks")
            elif head == "audit":
                audit = await self.client.get_audit(limit=10)
                for e in audit:
                    self.log(f"  {e.get('action', '?')}")
            elif head == "refresh":
                await self.refresh_all()
            else:
                self.log(f"unknown command: {cmd}")
                self._show_help()
        except Exception as e:
            self.log(f"command error: {e}")

    def _show_help(self) -> None:
        self.log("v7 TUI commands:")
        self.log("  :goal submit <desc>      提交新 Goal")
        self.log("  :belief list             列出 Beliefs")
        self.log("  :memory add <content>    添加 L3 记忆")
        self.log("  :hook fire <event>       手动 fire Hook")
        self.log("  :audit                   最近 audit log")
        self.log("  :refresh                 强制刷新所有 pane")
        self.log("  :help                    显示本帮助")
        self.log("  :quit                    退出 TUI")
        self.log("Keys: g/b/c/m/h/a/l 切换 pane, : 进命令模式, ctrl+r 刷新")

    # === 视图切换(只显示对应 pane,其他隐藏) ===

    def _show_only(self, pane_id: str) -> None:
        for pid in ["#p_goals", "#p_beliefs", "#p_constraints", "#p_memory", "#p_hooks", "#p_multiagent", "#p_audit"]:
            pane = self.query_one(pid)
            pane.styles.display = "block" if pid == pane_id else "none"

    def action_show_goals(self) -> None:
        self.current_view = "goals"
        self._show_only("#p_goals")

    def action_show_beliefs(self) -> None:
        self.current_view = "beliefs"
        self._show_only("#p_beliefs")

    def action_show_constraints(self) -> None:
        self.current_view = "constraints"
        self._show_only("#p_constraints")

    def action_show_memory(self) -> None:
        self.current_view = "memory"
        self._show_only("#p_memory")

    def action_show_hooks(self) -> None:
        self.current_view = "hooks"
        self._show_only("#p_hooks")

    def action_show_multiagent(self) -> None:
        self.current_view = "multiagent"
        self._show_only("#p_multiagent")

    def action_show_audit(self) -> None:
        self.current_view = "audit"
        self._show_only("#p_audit")


def main() -> None:
    """CLI 主入口 — `v7 ui` / `python -m v7_channels.tui`。"""
    V7TUI().run()


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# 向后兼容:旧 stub 类(原 88 行 dataclass 版,test_phase7 还在 import)
# ---------------------------------------------------------------------------

from dataclasses import dataclass, field


@dataclass
class TUIState:
    """TUI 状态(旧版 stub,保留 import 兼容)。"""

    active_sessions: int = 0
    cost_today_usd: float = 0.0
    cache_hit_rate: float = 0.0
    last_update: object = None

    def format_dashboard(self) -> str:
        lines = [
            "╔══════════════════════════════════════╗",
            "║        v7 DASHBOARD                  ║",
            "╠══════════════════════════════════════╣",
            f"║ Active Sessions:   {self.active_sessions:>10} ║",
            f"║ Cost Today USD:    {self.cost_today_usd:>10.2f} ║",
            f"║ Cache Hit Rate:    {self.cache_hit_rate:>10.1%} ║",
            "╚══════════════════════════════════════╝",
        ]
        return "\n".join(lines)


class _StubScreen:
    """旧版 TUI Screen stub(已废弃,保留 import 兼容)。"""

    def __init__(self, name: str = "Stub") -> None:
        self.name = name

    def render(self) -> str:
        return f"[{self.name}]\n"


class ChatScreen(_StubScreen):
    """旧版 ChatScreen(已废弃,保留 import 兼容)。"""

    def __init__(self) -> None:
        super().__init__("Chat")
        self.messages: list = []

    def render(self) -> str:
        return f"[{self.name}]\n" + "\n".join(self.messages[-10:])


class StatusScreen(_StubScreen):
    """旧版 StatusScreen(已废弃,保留 import 兼容)。"""

    def __init__(self) -> None:
        super().__init__("Status")
        self.state = TUIState()

    def render(self) -> str:
        lines = [f"[{self.name}]"]
        if self.state is not None and hasattr(self.state, "active_sessions"):
            lines.append(f"  active_sessions: {self.state.active_sessions}")
        return "\n".join(lines)


class TasksScreen(_StubScreen):
    """旧版 TasksScreen(已废弃,保留 import 兼容)。"""

    def __init__(self) -> None:
        super().__init__("Tasks")
        self.tasks: list = []

    def render(self) -> str:
        lines = [f"[{self.name}]"]
        for t in self.tasks:
            lines.append(f"  - {t}")
        return "\n".join(lines)


__all__ = [
    "V7TUI",
    "V7Client",
    "main",
    # 向后兼容
    "TUIState",
    "ChatScreen",
    "StatusScreen",
    "TasksScreen",
]
