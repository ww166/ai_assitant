"""v7 真实 Slack SDK 集成(slack-sdk 官方库)。

生产环境使用 Slack Web API:
- chat.postMessage 发送消息
- conversations.history 接收消息
- Socket Mode / Events API 实时接收

无任何 mock — 全部走真实的 Slack API。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, AsyncIterator

from v7_channels.adapter import ChannelMessage


logger = logging.getLogger(__name__)


class RealSlackChannel:
    """v7 Slack Channel(slack-sdk 集成)。

    需要:
    - SLACK_BOT_TOKEN (xoxb-...)
    - SLACK_APP_TOKEN (xapp-...,for Socket Mode)
    - SLACK_CHANNEL_ID (e.g. C1234567890)
    """

    def __init__(
        self,
        bot_token: str,
        channel_id: str,
        app_token: str | None = None,
    ) -> None:
        if not bot_token or not bot_token.startswith("xoxb-"):
            raise ValueError(
                f"Invalid bot_token (must start with 'xoxb-'): {bot_token[:10]}..."
            )
        if not channel_id or not channel_id.startswith(("C", "G", "D")):
            raise ValueError(
                f"Invalid channel_id (must start with C/G/D): {channel_id[:5]}..."
            )

        self._bot_token = bot_token
        self._channel_id = channel_id
        self._app_token = app_token  # for Socket Mode
        self._connected = False
        self._web_client: Any = None
        self._socket_client: Any | None = None

    async def connect(self) -> None:
        """连接到 Slack API(惰性 + 异步)."""
        try:
            # slack-sdk WebClient
            from slack_sdk.web.async_client import AsyncWebClient

            self._web_client = AsyncWebClient(token=self._bot_token)

            # 验证 token: 调用 auth.test
            response = await self._web_client.auth_test()
            if not response.get("ok"):
                raise ConnectionError(f"Slack auth.test failed: {response}")

            self._connected = True
            logger.info(
                f"Slack connected: bot_id={response.get('bot_id')}, "
                f"team={response.get('team')}"
            )

            # 如果提供 app_token,启动 Socket Mode(异步事件接收)
            if self._app_token:
                await self._start_socket_mode()
        except ImportError as e:
            raise ImportError(
                "slack-sdk not installed. Run: pip install slack-sdk"
            ) from e

    async def _start_socket_mode(self) -> None:
        """启动 Socket Mode 监听实时事件。"""
        try:
            from slack_sdk.socket_mode.aiohttp import SocketModeClient
            from slack_sdk.socket_mode.response import Acknowledge
            from slack_sdk.socket_mode.request import SocketModeRequest

            self._socket_client = SocketModeClient(
                app_token=self._app_token,
                web_client=self._web_client,
            )

            async def process(client: Any, req: SocketModeRequest) -> None:
                if req.type == "events_api":
                    # 异步处理事件
                    await self._handle_event(req.payload)
                await client.send_socket_mode_response(Acknowledge(req.envelope_id))

            self._socket_client.socket_mode_request_listeners.append(process)
            # 在后台运行(不 await,让连接保持)
            asyncio.create_task(self._socket_client.connect_async())
            logger.info("Slack Socket Mode connected")
        except ImportError:
            logger.warning(
                "slack-sdk socket_mode components not available. "
                "Install with: pip install 'slack-sdk[aiohttp]'"
            )

    async def _handle_event(self, payload: dict[str, Any]) -> None:
        """处理 Socket Mode 事件。"""
        event = payload.get("event", {})
        event_type = event.get("type")

        if event_type == "message" and event.get("channel") == self._channel_id:
            # 忽略 bot 自己的消息
            if event.get("bot_id"):
                return
            text = event.get("text", "")
            user = event.get("user", "")
            message = ChannelMessage(
                channel="slack",
                sender=user,
                recipient=self._channel_id,
                content=text,
                thread_id=event.get("thread_ts"),
                reply_to=event.get("thread_ts") if event.get("thread_ts") != event.get("ts") else None,
                metadata={"slack_event": event},
            )
            await self._queue.put(message)

    async def send(self, message: ChannelMessage) -> None:
        """发送消息到 Slack Channel(chat.postMessage)。"""
        if not self._connected:
            raise ConnectionError("Slack not connected. Call connect() first.")
        if not self._web_client:
            raise ConnectionError("Slack web_client not initialized.")

        text = (
            message.content
            if isinstance(message.content, str)
            else str(message.content)
        )

        # 调用真实 Slack API
        response = await self._web_client.chat_postMessage(
            channel=self._channel_id,
            text=text,
            thread_ts=message.thread_id,
        )

        if not response.get("ok"):
            error = response.get("error", "unknown")
            raise RuntimeError(f"Slack chat.postMessage failed: {error}")

        logger.debug(f"Slack message sent: ts={response.get('ts')}")

    async def receive(self) -> AsyncIterator[ChannelMessage]:
        """接收消息(Socket Mode 推送到 queue)。"""
        if not self._connected:
            raise ConnectionError("Slack not connected")

        # 短轮询(简化;生产用 Socket Mode push)
        while self._connected:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue

    async def health_check(self) -> bool:
        """Slack auth.test 检查。"""
        if not self._web_client:
            return False
        try:
            response = await self._web_client.auth_test()
            return response.get("ok", False)
        except Exception:
            return False

    async def disconnect(self) -> None:
        """断开。"""
        if self._socket_client:
            try:
                await self._socket_client.close()
            except Exception:
                pass
            self._socket_client = None
        self._web_client = None
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected


__all__ = ["RealSlackChannel"]
