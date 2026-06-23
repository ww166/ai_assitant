"""v7 真实 Telegram 集成(python-telegram-bot 官方库)。

生产环境使用 python-telegram-bot:
- ApplicationBuilder 启动 bot
- CommandHandler 处理 /v7 命令
- MessageHandler 处理普通消息
- context.bot.send_message 发送

无任何 mock — 全部走真实的 Telegram Bot API。
"""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncIterator

from v7_channels.adapter import ChannelMessage


logger = logging.getLogger(__name__)


class RealTelegramChannel:
    """v7 Telegram Channel(python-telegram-bot 集成)。

    需要:
    - TELEGRAM_BOT_TOKEN (from @BotFather)
    - TELEGRAM_CHAT_ID (chat/group id)
    """

    def __init__(self, bot_token: str, chat_id: str | int) -> None:
        if not bot_token or ":" not in bot_token:
            raise ValueError(
                f"Invalid bot_token (must be in format '123:abc'): {bot_token[:10]}..."
            )

        try:
            self._chat_id_int = int(chat_id)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid chat_id (must be int): {chat_id}") from e

        self._bot_token = bot_token
        self._chat_id = str(chat_id)
        self._connected = False
        self._application: Any = None
        self._queue: asyncio.Queue[ChannelMessage] = asyncio.Queue()
        self._runner_task: asyncio.Task[None] | None = None

    async def connect(self) -> None:
        """连接到 Telegram Bot API。"""
        try:
            from telegram.ext import (
                ApplicationBuilder,
                CommandHandler,
                ContextTypes,
                MessageHandler,
                filters,
            )

            # 构建 Application
            application = ApplicationBuilder().token(self._bot_token).build()

            # 注册 /v7 命令
            async def v7_command(
                update: Any, context: ContextTypes.DEFAULT_TYPE
            ) -> None:
                """处理 /v7 <text> 命令。"""
                if update.message is None:
                    return
                text = update.message.text or ""
                # 去掉 /v7 前缀
                if text.startswith("/v7"):
                    text = text[3:].strip()
                channel_msg = ChannelMessage(
                    channel="telegram",
                    sender=str(update.message.from_user.id) if update.message.from_user else "",
                    recipient=self._chat_id,
                    content=text,
                    reply_to=str(update.message.message_id),
                    metadata={"telegram_message_id": str(update.message.message_id)},
                )
                await self._queue.put(channel_msg)

            # 注册普通消息 handler(非命令)
            async def text_message(
                update: Any, context: ContextTypes.DEFAULT_TYPE
            ) -> None:
                """处理非命令消息(只在目标 chat)。"""
                if update.message is None:
                    return
                chat_id = str(update.message.chat_id)
                if chat_id != self._chat_id:
                    return  # 只处理目标 chat
                text = update.message.text or ""
                if not text or text.startswith("/"):
                    return  # 跳过命令
                channel_msg = ChannelMessage(
                    channel="telegram",
                    sender=str(update.message.from_user.id) if update.message.from_user else "",
                    recipient=self._chat_id,
                    content=text,
                    reply_to=str(update.message.message_id),
                )
                await self._queue.put(channel_msg)

            application.add_handler(CommandHandler("v7", v7_command))
            application.add_handler(
                MessageHandler(filters.TEXT & ~filters.COMMAND, text_message)
            )

            await application.initialize()
            await application.start()
            await application.updater.start_polling()

            self._application = application
            self._connected = True
            logger.info(
                f"Telegram bot connected, chat_id={self._chat_id}"
            )

        except ImportError as e:
            raise ImportError(
                "python-telegram-bot not installed. "
                "Run: pip install python-telegram-bot"
            ) from e

    async def send(self, message: ChannelMessage) -> None:
        """发送消息到 Telegram Chat。"""
        if not self._connected or not self._application:
            raise ConnectionError("Telegram not connected")

        text = (
            message.content
            if isinstance(message.content, str)
            else str(message.content)
        )

        # Telegram 消息长度限制:4096 chars
        if len(text) > 4000:
            text = text[:3997] + "..."

        # 如果有 reply_to,使用 reply
        if message.reply_to:
            try:
                await self._application.bot.send_message(
                    chat_id=self._chat_id_int,
                    text=text,
                    reply_to_message_id=int(message.reply_to),
                )
                return
            except Exception:
                pass  # fallback

        await self._application.bot.send_message(
            chat_id=self._chat_id_int, text=text
        )

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        """接收 Telegram 消息(由 handler 入队)。"""
        if not self._connected:
            raise ConnectionError("Telegram not connected")

        while self._connected:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        """getMe 检查 bot 在线。"""
        if not self._application or not self._connected:
            return False
        try:
            me = await self._application.bot.get_me()
            return me is not None
        except Exception:
            return False

    async def disconnect(self) -> None:
        """关闭 Telegram bot。"""
        if self._application:
            try:
                await self._application.updater.stop_polling()
                await self._application.stop()
                await self._application.shutdown()
            except Exception:
                pass
            self._application = None
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected


__all__ = ["RealTelegramChannel"]
