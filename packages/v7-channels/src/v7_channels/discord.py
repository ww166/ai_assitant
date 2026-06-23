"""v7 真实 Discord 集成(discord.py 官方库)。

生产环境使用 discord.py:
- discord.Client intents 接收事件
- channel.send 发送消息
- message.content 解析用户输入

无任何 mock — 全部走真实的 Discord API。
"""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncIterator

from v7_channels.adapter import ChannelMessage


logger = logging.getLogger(__name__)


class RealDiscordChannel:
    """v7 Discord Channel(discord.py 集成)。

    需要:
    - DISCORD_BOT_TOKEN (from Discord Developer Portal)
    - DISCORD_CHANNEL_ID (snowflake ID)
    """

    def __init__(self, bot_token: str, channel_id: str | int) -> None:
        if not bot_token or len(bot_token) < 50:
            raise ValueError(
                f"Invalid bot_token (must be ≥50 chars): {bot_token[:10]}..."
            )
        try:
            self._channel_id_int = int(channel_id)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid channel_id (must be int): {channel_id}") from e

        self._bot_token = bot_token
        self._channel_id = str(channel_id)
        self._connected = False
        self._client: Any = None
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()
        self._bot_task: asyncio.Task[None] | None = None

    async def connect(self) -> None:
        """连接到 Discord(异步启动 bot client)。"""
        try:
            import discord  # type: ignore[import-untyped]

            # 配置 intents(消息读取必需)
            intents = discord.Intents.default()
            intents.message_content = True
            intents.messages = True
            intents.guilds = True

            self._client = discord.Client(intents=intents)

            # 注册事件 handler
            @self._client.event
            async def on_ready() -> None:
                logger.info(f"Discord bot connected: {self._client.user}")
                self._connected = True

            @self._client.event
            async def on_message(message: Any) -> None:
                # 忽略 bot 自己的消息
                if message.author.bot:
                    return
                # 只监听目标 channel
                if str(message.channel.id) != self._channel_id:
                    return
                content = message.content or ""
                if not content:
                    return
                # 入队
                channel_msg = ChannelMessage(
                    channel="discord",
                    sender=str(message.author.id),
                    recipient=self._channel_id,
                    content=content,
                    reply_to=(
                        str(message.reference.message_id)
                        if message.reference
                        else None
                    ),
                    attachments=[
                        {"url": a.url, "filename": a.filename}
                        for a in message.attachments
                    ],
                    metadata={"discord_message_id": str(message.id)},
                )
                await self._queue.put(channel_msg)

            # 在后台启动 bot
            self._bot_task = asyncio.create_task(self._client.start(self._bot_token))

            # 等待连接就绪
            for _ in range(50):  # 最多 5 秒
                if self._connected:
                    return
                await asyncio.sleep(0.1)

            if not self._connected:
                raise ConnectionError("Discord bot failed to connect within 5s")

        except ImportError as e:
            raise ImportError(
                "discord.py not installed. Run: pip install discord.py"
            ) from e

    async def send(self, message: ChannelMessage) -> None:
        """发送消息到 Discord Channel。"""
        if not self._connected or not self._client:
            raise ConnectionError("Discord not connected")

        channel = self._client.get_channel(self._channel_id_int)
        if channel is None:
            # 尝试 fetch
            channel = await self._client.fetch_channel(self._channel_id_int)

        text = (
            message.content
            if isinstance(message.content, str)
            else str(message.content)
        )

        # 限制 Discord 消息长度(2000 chars)
        if len(text) > 2000:
            text = text[:1997] + "..."

        # 发送(可选 reply)
        if message.reply_to:
            try:
                ref_msg = await channel.fetch_message(int(message.reply_to))
                await ref_msg.reply(text)
                return
            except Exception:
                pass  # fallback to normal send

        await channel.send(text)

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        """接收 Discord 消息(由 on_message 入队)。"""
        if not self._connected:
            raise ConnectionError("Discord not connected")

        while self._connected:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        """Discord bot 是否在线 + 当前 channel 存在。"""
        if not self._client or not self._connected:
            return False
        if self._client.is_closed():
            return False
        try:
            channel = self._client.get_channel(self._channel_id_int)
            return channel is not None
        except Exception:
            return False

    async def disconnect(self) -> None:
        """关闭 Discord 连接。"""
        if self._client and not self._client.is_closed():
            await self._client.close()
        if self._bot_task and not self._bot_task.done():
            self._bot_task.cancel()
            try:
                await self._bot_task
            except (asyncio.CancelledError, Exception):
                pass
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected


__all__ = ["RealDiscordChannel"]
