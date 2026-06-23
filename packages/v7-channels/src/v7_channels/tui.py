"""v7 TUI Dashboard(Textual-based)。

生产应使用 textual 库,这里提供简化版 widget 集合。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class TUIState:
    """TUI 状态。"""

    active_sessions: int = 0
    cost_today_usd: float = 0.0
    cache_hit_rate: float = 0.0
    last_update: datetime = None  # type: ignore[assignment]

    def format_dashboard(self) -> str:
        """格式化 dashboard 文本(Textual 屏幕渲染源)。"""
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


class TUIScreen:
    """TUI 屏幕抽象(简化,实际用 Textual Screen)。"""

    def __init__(self, name: str) -> None:
        self.name = name

    def render(self) -> str:
        """渲染为字符串。"""
        return f"[{self.name}]"


class ChatScreen(TUIScreen):
    """Chat 屏幕。"""

    def __init__(self) -> None:
        super().__init__("Chat")
        self.messages: list[str] = []

    def render(self) -> str:
        header = super().render()
        msgs = "\n".join(self.messages[-10:])  # 最后 10 条
        return f"{header}\n{msgs}"


class StatusScreen(TUIScreen):
    """Status 屏幕。"""

    def __init__(self) -> None:
        super().__init__("Status")
        self.state = TUIState()

    def render(self) -> str:
        return f"{super().render()}\n{self.state.format_dashboard()}"


class TasksScreen(TUIScreen):
    """Tasks 屏幕。"""

    def __init__(self) -> None:
        super().__init__("Tasks")
        self.tasks: list[str] = []

    def render(self) -> str:
        header = super().render()
        tasks = "\n".join(self.tasks[-20:])
        return f"{header}\n{tasks}"


__all__ = ["TUIState", "TUIScreen", "ChatScreen", "StatusScreen", "TasksScreen"]