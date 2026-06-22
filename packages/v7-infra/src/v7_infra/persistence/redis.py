"""v7 Redis Persistence(redis[hiredis] async)。"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any

from v7_infra.persistence.adapter import PersistenceAdapter, Transaction


class _RedisTransaction:
    """Redis 事务(MULTI/EXEC)。

    Note:Redis 事务不是真正的回滚(只丢弃命令),用于批量优化。
    """

    def __init__(self, client: Any) -> None:
        self._client = client
        self._pipeline: Any | None = None

    async def __aenter__(self) -> "_RedisTransaction":
        self._pipeline = self._client.pipeline()
        return self

    async def __aexit__(self, exc_type: object, *_: object) -> None:
        if self._pipeline is not None:
            if exc_type is None:
                await self._pipeline.execute()
            else:
                await self._pipeline.reset()
            self._pipeline = None


class RedisPersistence(PersistenceAdapter):
    """Redis 持久化(高速缓存与短期状态)。"""

    def __init__(self, redis_url: str = "redis://localhost:6379/0", prefix: str = "v7:") -> None:
        self._redis_url = redis_url
        self._prefix = prefix
        self._client: Any = None

    def _key(self, key: str) -> str:
        """应用 prefix。"""
        return f"{self._prefix}{key}"

    async def setup(self) -> None:
        """初始化连接。"""
        import redis.asyncio as redis_async

        self._client = redis_async.from_url(
            self._redis_url,
            decode_responses=True,
        )

    async def __aenter__(self) -> "RedisPersistence":
        await self.setup()
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def save(self, key: str, value: Any) -> None:
        """保存(JSON 序列化)。"""
        payload = json.dumps(value, ensure_ascii=False, default=str)
        await self._client.set(self._key(key), payload)

    async def load(self, key: str) -> Any | None:
        """加载。"""
        raw = await self._client.get(self._key(key))
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return raw

    async def delete(self, key: str) -> bool:
        """删除。"""
        deleted = await self._client.delete(self._key(key))
        return bool(deleted)

    async def exists(self, key: str) -> bool:
        """检查存在。"""
        count = await self._client.exists(self._key(key))
        return count > 0

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """简化查询:KEYS 模式匹配 + GET。"""
        if params and "pattern" in params:
            pattern = self._prefix + params["pattern"]
        else:
            raise NotImplementedError("RedisPersistence.query requires params={'pattern': 'foo:*'}")
        keys = []
        async for k in self._client.scan_iter(match=pattern, count=100):
            keys.append(k)
        results = []
        for k in keys:
            raw = await self._client.get(k)
            if raw is not None:
                try:
                    results.append({"key": k.removeprefix(self._prefix), "value": json.loads(raw)})
                except (json.JSONDecodeError, TypeError):
                    results.append({"key": k.removeprefix(self._prefix), "value": raw})
        return results

    @asynccontextmanager
    async def transaction(self):
        """事务(pipeline 批量执行)。"""
        async with _RedisTransaction(self._client):
            yield self

    async def health_check(self) -> bool:
        """PING 检查。"""
        try:
            return bool(await self._client.ping())
        except Exception:  # noqa: BLE001
            return False

    async def truncate_all(self) -> None:
        """清空所有带 prefix 的键。"""
        async for k in self._client.scan_iter(match=f"{self._prefix}*", count=100):
            await self._client.delete(k)


__all__ = ["RedisPersistence"]