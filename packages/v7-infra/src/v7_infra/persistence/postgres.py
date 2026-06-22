"""v7 PostgreSQL Persistence(SQLAlchemy 2.0 async)。

生产环境用,功能上与 SQLitePersistence 等价,但支持连接池、JSONB、并发事务。
需要真实 PostgreSQL 实例,默认不安装依赖。
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any

from v7_infra.persistence.adapter import PersistenceAdapter, Transaction


class PostgresPersistence(PersistenceAdapter):
    """PostgreSQL 持久化(异步)。

    使用 SQLAlchemy 2.0 异步引擎 + asyncpg 驱动。
    """

    def __init__(self, database_url: str, pool_size: int = 5, max_overflow: int = 10) -> None:
        self._database_url = database_url
        self._pool_size = pool_size
        self._max_overflow = max_overflow
        self._engine: Any = None
        self._session_factory: Any = None

    async def setup(self) -> None:
        """初始化:创建引擎、Session 工厂、表结构。"""
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

        self._engine = create_async_engine(
            self._database_url,
            pool_size=self._pool_size,
            max_overflow=self._max_overflow,
            echo=False,
        )
        self._session_factory = async_sessionmaker(self._engine, expire_on_commit=False)

        # 创建表(JSONB 列)
        from sqlalchemy import text

        async with self._engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS kv (
                        key TEXT PRIMARY KEY,
                        value JSONB NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
            )
            await conn.execute(
                text("CREATE INDEX IF NOT EXISTS idx_kv_created_at ON kv(created_at)")
            )

    async def __aenter__(self) -> "PostgresPersistence":
        await self.setup()
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None

    async def save(self, key: str, value: Any) -> None:
        """保存(自动 JSON 序列化,JSONB 列)。"""
        from sqlalchemy import text

        async with self._engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    INSERT INTO kv (key, value) VALUES (:k, CAST(:v AS JSONB))
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                    """
                ),
                {"k": key, "v": json.dumps(value, default=str, ensure_ascii=False)},
            )

    async def load(self, key: str) -> Any | None:
        """加载(JSONB 反序列化)。"""
        from sqlalchemy import text

        async with self._engine.connect() as conn:
            result = await conn.execute(text("SELECT value FROM kv WHERE key = :k"), {"k": key})
            row = result.fetchone()
            if row is None:
                return None
            value = row[0]
            if isinstance(value, str):
                return json.loads(value)
            return value

    async def delete(self, key: str) -> bool:
        """删除。"""
        from sqlalchemy import text

        async with self._engine.begin() as conn:
            result = await conn.execute(text("DELETE FROM kv WHERE key = :k"), {"k": key})
            return result.rowcount > 0

    async def exists(self, key: str) -> bool:
        """检查存在。"""
        from sqlalchemy import text

        async with self._engine.connect() as conn:
            result = await conn.execute(
                text("SELECT 1 FROM kv WHERE key = :k"), {"k": key}
            )
            return result.fetchone() is not None

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """执行 SQL(参数化)。"""
        from sqlalchemy import text

        async with self._engine.connect() as conn:
            result = await conn.execute(text(sql), params or {})
            rows = result.fetchall()
            return [dict(r._mapping) for r in rows]

    @asynccontextmanager
    async def transaction(self):
        """事务。"""
        from sqlalchemy.ext.asyncio import async_sessionmaker

        if self._session_factory is None:
            raise RuntimeError("PostgresPersistence not initialized")
        factory: async_sessionmaker = self._session_factory
        async with factory() as session:
            async with session.begin():
                yield self

    async def health_check(self) -> bool:
        """SELECT 1 健康检查。"""
        from sqlalchemy import text

        try:
            async with self._engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:  # noqa: BLE001
            return False

    async def truncate_all(self) -> None:
        """清空表。"""
        from sqlalchemy import text

        async with self._engine.begin() as conn:
            await conn.execute(text("DELETE FROM kv"))


__all__ = ["PostgresPersistence"]