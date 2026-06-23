"""v7 Message Bus(In-process 异步消息总线)。"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any

from v7_core.protocol.messages import Message, MessageType


class MessageBus:
    """进程内异步消息总线(支持订阅模式)。

    生产环境应替换为 Redis/NATS 等。
    """

    def __init__(self) -> None:
        self._subscribers: dict[MessageType, list[Any]] = defaultdict(list)
        self._queue: asyncio.Queue[Message] = asyncio.Queue()
        self._lock = asyncio.Lock()

    def subscribe(self, msg_type: MessageType, handler: Any) -> None:
        """订阅某类型消息。"""
        self._subscribers[msg_type].append(handler)

    def unsubscribe(self, msg_type: MessageType, handler: Any) -> None:
        """取消订阅。"""
        if handler in self._subscribers.get(msg_type, []):
            self._subscribers[msg_type].remove(handler)

    async def publish(self, message: Message) -> None:
        """发布消息(同步触发订阅者 + 入队)。"""
        async with self._lock:
            handlers = list(self._subscribers.get(message.type, []))
        await self._queue.put(message)
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
            except Exception:
                # 隔离订阅者异常,不影响总线
                pass

    async def receive(self, timeout: float = 1.0) -> Message | None:
        """接收下一条消息(超时返回 None)。"""
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=timeout)
        except asyncio.TimeoutError:
            return None

    def qsize(self) -> int:
        """队列大小(测试断言用)。"""
        return self._queue.qsize()


__all__ = ["MessageBus"]