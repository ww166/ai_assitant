"""v7 Tool System(Registry + Invoker + Permissions)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol, runtime_checkable


class ToolRiskLevel(str, Enum):
    """Tool 风险等级。"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@runtime_checkable
class Tool(Protocol):
    """v7 Tool 接口。"""

    name: str
    description: str
    risk_level: ToolRiskLevel

    async def execute(self, **kwargs: Any) -> Any:
        ...


@dataclass
class ToolDefinition:
    """Tool 定义(用于注册到 registry)。"""

    name: str
    description: str
    risk_level: ToolRiskLevel
    handler: Any  # async callable
    requires_approval: bool = False
    tags: list[str] = field(default_factory=list)


@dataclass
class ToolResult:
    """Tool 执行结果。"""

    success: bool
    output: Any = None
    error: str | None = None
    duration_ms: int = 0


class ToolRegistry:
    """v7 Tool Registry。"""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        """注册 tool。"""
        self._tools[tool.name] = tool

    def unregister(self, tool_name: str) -> bool:
        return self._tools.pop(tool_name, None) is not None

    def get(self, tool_name: str) -> ToolDefinition | None:
        return self._tools.get(tool_name)

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def list_by_risk(self, risk_level: ToolRiskLevel) -> list[ToolDefinition]:
        return [t for t in self._tools.values() if t.risk_level == risk_level]


class ToolInvoker:
    """v7 Tool Invoker(权限检查 + 执行 + 审计)。"""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    async def invoke(
        self,
        tool_name: str,
        args: dict[str, Any],
        *,
        approved_risks: set[ToolRiskLevel] | None = None,
    ) -> ToolResult:
        """调用 tool。"""
        import time

        tool = self._registry.get(tool_name)
        if tool is None:
            return ToolResult(success=False, error=f"tool {tool_name} not found")

        # 权限检查
        approved = approved_risks or {ToolRiskLevel.LOW, ToolRiskLevel.MEDIUM}
        if tool.risk_level not in approved:
            if tool.requires_approval:
                return ToolResult(
                    success=False,
                    error=f"tool {tool_name} requires approval (risk={tool.risk_level.value})",
                )
            return ToolResult(
                success=False,
                error=f"tool {tool_name} not authorized (risk={tool.risk_level.value})",
            )

        start = time.monotonic()
        try:
            output = await tool.handler(**args)
            return ToolResult(
                success=True,
                output=output,
                duration_ms=int((time.monotonic() - start) * 1000),
            )
        except Exception as e:  # noqa: BLE001
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=int((time.monotonic() - start) * 1000),
            )


__all__ = [
    "Tool",
    "ToolRiskLevel",
    "ToolDefinition",
    "ToolResult",
    "ToolRegistry",
    "ToolInvoker",
]