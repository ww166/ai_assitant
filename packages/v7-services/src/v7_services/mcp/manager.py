"""v7 MCP Manager(白名单 + 多 server 管理)。"""

from __future__ import annotations

from typing import Any

from v7_services.mcp.client import MCPClient, MCPTool


class MCPManager:
    """v7 MCP Manager(管理多个 MCP server,带白名单)。"""

    def __init__(self, whitelist: list[str] | None = None) -> None:
        self._whitelist = set(whitelist or [])
        self._clients: dict[str, MCPClient] = {}

    def add_to_whitelist(self, server_name: str) -> None:
        """添加白名单。"""
        self._whitelist.add(server_name)

    def is_whitelisted(self, server_name: str) -> bool:
        return server_name in self._whitelist

    async def connect(
        self,
        server_name: str,
        transport: str = "stdio",
    ) -> MCPClient | None:
        """连接 server(白名单检查)。"""
        if not self.is_whitelisted(server_name):
            return None
        client = MCPClient(server_name, transport=transport)
        await client.connect()
        self._clients[server_name] = client
        return client

    async def disconnect(self, server_name: str) -> bool:
        """断开 server。"""
        client = self._clients.pop(server_name, None)
        if client is None:
            return False
        await client.disconnect()
        return True

    async def call(
        self,
        server_name: str,
        tool_name: str,
        args: dict[str, Any],
    ) -> Any:
        """调用 server 工具。"""
        client = self._clients.get(server_name)
        if client is None:
            raise ConnectionError(f"server {server_name} not connected")
        result = await client.call(tool_name, args)
        if not result.success:
            raise RuntimeError(result.error or "MCP call failed")
        return result.content

    def list_tools(self, server_name: str) -> list[MCPTool]:
        """列出 server 工具(同步 helper)。"""
        client = self._clients.get(server_name)
        if client is None:
            return []
        # 注意:这是 sync helper,需要 pre-loaded tools
        return list(client._tools.values())  # type: ignore[attr-defined]

    @property
    def connected_servers(self) -> list[str]:
        return list(self._clients.keys())


__all__ = ["MCPManager"]