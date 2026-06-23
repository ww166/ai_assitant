"""v7 MCP Client(Model Context Protocol)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MCPTool:
    """MCP 工具定义。"""

    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)


@dataclass
class MCPCallResult:
    """MCP 调用结果。"""

    success: bool
    content: Any = None
    error: str | None = None


class MCPClient:
    """v7 MCP Client(基于官方 SDK 思路)。

    生产应使用 `mcp>=1.6` SDK,这里提供简化版 Protocol 接口。
    """

    def __init__(self, server_name: str, transport: str = "stdio") -> None:
        self._server_name = server_name
        self._transport = transport
        self._connected = False
        self._tools: dict[str, MCPTool] = {}

    async def connect(self) -> None:
        """连接到 MCP server。"""
        self._connected = True
        # 真实场景会调用 initialize + list_tools

    async def disconnect(self) -> None:
        """断开连接。"""
        self._connected = False

    async def list_tools(self) -> list[MCPTool]:
        """列出可用工具。"""
        return list(self._tools.values())

    async def register_tool(self, tool: MCPTool) -> None:
        """注册工具(测试 / 内置)。"""
        self._tools[tool.name] = tool

    async def call(self, tool_name: str, args: dict[str, Any]) -> MCPCallResult:
        """调用工具。"""
        if not self._connected:
            return MCPCallResult(success=False, error="not connected")
        if tool_name not in self._tools:
            return MCPCallResult(success=False, error=f"tool {tool_name} not found")
        # 简化:返回模拟结果
        return MCPCallResult(success=True, content={"echo": args, "tool": tool_name})


class MCPServer:
    """v7 MCP Server(暴露 v7 能力给其他 MCP client)。"""

    def __init__(self, name: str) -> None:
        self._name = name
        self._tools: dict[str, MCPTool] = {}

    def register_tool(self, tool: MCPTool) -> None:
        self._tools[tool.name] = tool

    async def handle_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """处理 MCP 请求(简化)。"""
        method = request.get("method", "")
        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": t.name,
                        "description": t.description,
                        "inputSchema": t.input_schema,
                    }
                    for t in self._tools.values()
                ]
            }
        if method == "tools/call":
            params = request.get("params", {})
            tool_name = params.get("name")
            args = params.get("arguments", {})
            if tool_name in self._tools:
                return {"content": [{"type": "text", "text": f"called {tool_name}"}]}
            return {"error": f"tool {tool_name} not found"}
        return {"error": f"unknown method {method}"}


__all__ = ["MCPTool", "MCPCallResult", "MCPClient", "MCPServer"]