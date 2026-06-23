"""v7 Persistence Adapter 接口。"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersistenceAdapter(Protocol):
    """v7 持久化适配器接口。

    所有后端(SQLite / PostgreSQL / Redis / Memory)实现此接口。
    """

    async def setup(self) -> None:
        """初始化(创建表、索引等)。"""
        ...

    async def save(self, key: str, value: Any) -> None:
        """保存键值对。value 必须 JSON 可序列化。"""
        ...

    async def load(self, key: str) -> Any | None:
        """加载键值对,不存在返回 None。"""
        ...

    async def delete(self, key: str) -> bool:
        """删除键值对,返回是否真的删除。"""
        ...

    async def exists(self, key: str) -> bool:
        """检查键是否存在。"""
        ...

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """执行查询(后端相关,SQL backend 用 SQL,KV backend 用 key 模式)。"""
        ...

    async def begin_transaction(self) -> "Transaction":
        """开启事务。"""
        ...

    async def health_check(self) -> bool:
        """健康检查。"""
        ...

    async def truncate_all(self) -> None:
        """清空所有数据(测试用)。"""
        ...


class Transaction(Protocol):
    """事务上下文管理器。"""

    async def __aenter__(self) -> "Transaction":
        ...

    async def __aexit__(self, *exc: object) -> None:
        ...


__all__ = ["PersistenceAdapter", "Transaction"]