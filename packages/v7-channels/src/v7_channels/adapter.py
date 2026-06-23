"""v7 Channel Adapter Protocol + Gateway。"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncIterator, Protocol, runtime_checkable

from v7_shared.ids import ChannelId, generate_id


@dataclass
class ChannelMessage:
    """通道消息。"""

    id: str = field(default_factory=lambda: generate_id("msg"))
    channel: str = "unknown"
    sender: str = ""
    recipient: str = ""
    content: str | dict[str, Any] = ""
    timestamp: datetime = field(default_factory=lambda: datetime.utcnow())

    thread_id: str | None = None
    reply_to: str | None = None
    attachments: list[dict[str, Any]] = field(default_factory=list)
    interactive: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class ChannelAdapter(Protocol):
    """v7 Channel Adapter 接口。"""

    async def connect(self) -> None:
        ...

    async def disconnect(self) -> None:
        ...

    async def send(self, message: ChannelMessage) -> None:
        ...

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        ...

    async def health_check(self) -> bool:
        ...


class Gateway:
    """v7 Channel Gateway(消息路由 + 多 channel 聚合)。"""

    def __init__(self, channels: list[ChannelAdapter] | None = None) -> None:
        self._channels: dict[str, ChannelAdapter] = {}
        self._session_routing: dict[str, str] = {}  # session_id -> channel name

        if channels:
            for ch in channels:
                self.register(ch)

    def register(self, channel: ChannelAdapter, name: str | None = None) -> None:
        """注册 channel。"""
        name = name or type(channel).__name__
        self._channels[name] = channel

    def unregister(self, name: str) -> bool:
        return self._channels.pop(name, None) is not None

    async def route(self, message: ChannelMessage, channel_name: str) -> None:
        """路由消息到指定 channel。"""
        ch = self._channels.get(channel_name)
        if ch is None:
            raise ValueError(f"channel {channel_name} not registered")
        await ch.send(message)

    def get(self, name: str) -> ChannelAdapter | None:
        return self._channels.get(name)

    def list_channels(self) -> list[str]:
        return list(self._channels.keys())

    def route_session(self, session_id: str, channel_name: str) -> None:
        """绑定 session 到 channel。"""
        self._session_routing[session_id] = channel_name

    def get_session_channel(self, session_id: str) -> str | None:
        return self._session_routing.get(session_id)


class CLIChannel:
    """CLI Channel(进程内 stdin/stdout)。"""

    def __init__(self, name: str = "cli") -> None:
        self._name = name
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        """发送消息到 stdout。"""
        if isinstance(message.content, dict):
            content = str(message.content)
        else:
            content = message.content
        print(content, flush=True)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        """接收消息(简化:从 stdin)。"""
        while self._connected:
            try:
                line = await asyncio.get_event_loop().run_in_executor(None, input)
                yield ChannelMessage(
                    channel=self._name,
                    sender="user",
                    content=line,
                )
            except EOFError:
                break

    async def health_check(self) -> bool:
        return self._connected


class HTTPChannel:
    """HTTP Channel(FastAPI-based)。"""

    def __init__(self, name: str = "http") -> None:
        self._name = name
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        """接收消息。"""
        while self._connected:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected


__all__ = [
    "ChannelMessage",
    "ChannelAdapter",
    "Gateway",
    "CLIChannel",
    "HTTPChannel",
]