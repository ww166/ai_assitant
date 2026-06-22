"""v7 InMemory Persistence(测试 / 开发用)。"""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any

from v7_infra.persistence.adapter import PersistenceAdapter, Transaction


class InMemoryPersistence(PersistenceAdapter):
    """进程内内存持久化。

    使用 asyncio.Lock 保证并发安全。
    测试与开发场景使用,无持久化能力。
    """

    def __init__(self) -> None:
        self._store: dict[str, str] = {}
        self._lock = asyncio.Lock()
        self._initialized = False

    async def setup(self) -> None:
        """初始化(无需操作)。"""
        self._initialized = True

    async def save(self, key: str, value: Any) -> None:
        """保存(自动 JSON 序列化)。"""
        async with self._lock:
            if not isinstance(value, (str, bytes, int, float, bool, type(None), list, dict)):
                value = json.dumps(value, default=str, ensure_ascii=False)
            elif isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            self._store[key] = str(value)

    async def load(self, key: str) -> Any | None:
        """加载(自动 JSON 反序列化)。"""
        async with self._lock:
            raw = self._store.get(key)
            if raw is None:
                return None
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                return raw

    async def delete(self, key: str) -> bool:
        """删除键。"""
        async with self._lock:
            return self._store.pop(key, None) is not None

    async def exists(self, key: str) -> bool:
        """检查键存在。"""
        async with self._lock:
            return key in self._store

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """简单 key 模式查询。

        支持 `KEYS LIKE 'prefix%'` 语法。
        """
        async with self._lock:
            # 极简实现:支持 SELECT key, value FROM kv WHERE key LIKE ?
            if "LIKE" in sql.upper():
                # 提取 pattern
                pattern = ""
                if params and "pattern" in params:
                    pattern = params["pattern"]
                elif "?" in sql:
                    # 简化:假设 ? 对应第一个参数
                    if params:
                        pattern = next(iter(params.values()))
                # LIKE → fnmatch
                import fnmatch
                regex = pattern.replace("%", "*").replace("_", "?")
                results = []
                for k, v in self._store.items():
                    if fnmatch.fnmatch(k, regex):
                        try:
                            results.append({"key": k, "value": json.loads(v)})
                        except (json.JSONDecodeError, TypeError):
                            results.append({"key": k, "value": v})
                return results
            raise NotImplementedError(
                f"InMemoryPersistence 仅支持 'LIKE' 查询,实际 SQL: {sql}"
            )

    @asynccontextmanager
    async def transaction(self):
        """事务(noop,InMemory 默认无隔离需求)。"""
        yield self

    async def health_check(self) -> bool:
        """总是健康。"""
        return True

    async def truncate_all(self) -> None:
        """清空所有数据。"""
        async with self._lock:
            self._store.clear()

    @property
    def size(self) -> int:
        """当前存储条目数(测试断言用)。"""
        return len(self._store)


__all__ = ["InMemoryPersistence"]