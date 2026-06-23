"""v7 额外 Channel 适配器(Slack/Discord/Telegram/WebSocket/SSE 简化实现)。

生产应使用各自官方 SDK(参考 v7_impl/02 §4.7)。
"""

from __future__ import annotations

import asyncio
from typing import AsyncIterator

from v7_channels.adapter import ChannelMessage


class SlackChannel:
    """Slack Channel(简化,生产用 slack-sdk)。"""

    def __init__(self, bot_token: str, channel_id: str = "") -> None:
        self._bot_token = bot_token
        self._channel_id = channel_id
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        """生产应调用 chat.postMessage。"""
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        while self._connected:
            try:
                yield await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected and bool(self._bot_token)


class DiscordChannel:
    """Discord Channel(简化,生产用 discord-py)。"""

    def __init__(self, bot_token: str, channel_id: str = "") -> None:
        self._bot_token = bot_token
        self._channel_id = channel_id
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        while self._connected:
            try:
                yield await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected


class TelegramChannel:
    """Telegram Channel(简化,生产用 python-telegram-bot)。"""

    def __init__(self, bot_token: str) -> None:
        self._bot_token = bot_token
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        while self._connected:
            try:
                yield await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected


class WebSocketChannel:
    """WebSocket Channel(生产用 websockets 库)。"""

    def __init__(self, host: str = "localhost", port: int = 8765) -> None:
        self._host = host
        self._port = port
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        while self._connected:
            try:
                yield await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected


class SSEChannel:
    """Server-Sent Events Channel(sse-starlette)。"""

    def __init__(self) -> None:
        self._connected = False
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def send(self, message: ChannelMessage) -> None:
        await self._queue.put(message)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        while self._connected:
            try:
                yield await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        return self._connected


__all__ = [
    "SlackChannel",
    "DiscordChannel",
    "TelegramChannel",
    "WebSocketChannel",
    "SSEChannel",
]