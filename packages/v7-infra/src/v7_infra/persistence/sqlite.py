"""v7 SQLite Persistence(aiosqlite)。"""

from __future__ import annotations

import json
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import aiosqlite

from v7_infra.persistence.adapter import PersistenceAdapter, Transaction


class _SQLiteTransaction:
    """SQLite 事务上下文。"""

    def __init__(self, db: aiosqlite.Connection) -> None:
        self._db = db

    async def __aenter__(self) -> "_SQLiteTransaction":
        await self._db.execute("BEGIN")
        return self

    async def __aexit__(self, exc_type: object, *_: object) -> None:
        if exc_type is None:
            await self._db.execute("COMMIT")
        else:
            await self._db.execute("ROLLBACK")


class SQLitePersistence(PersistenceAdapter):
    """SQLite 持久化(单文件)。"""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        self._db: aiosqlite.Connection | None = None
        self._initialized = False

    async def setup(self) -> None:
        """初始化表结构。"""
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS kv (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            await db.execute("CREATE INDEX IF NOT EXISTS idx_kv_created_at ON kv(created_at)")
            await db.commit()
        self._initialized = True

    def _ensure_db(self) -> aiosqlite.Connection:
        """获取连接(惰性)。"""
        if self._db is None:
            raise RuntimeError("SQLitePersistence not connected; call setup() or use as context manager")
        return self._db

    async def __aenter__(self) -> "SQLitePersistence":
        await self.setup()
        self._db = await aiosqlite.connect(self._db_path)
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.execute("PRAGMA foreign_keys=ON")
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._db is not None:
            await self._db.close()
            self._db = None

    async def save(self, key: str, value: Any) -> None:
        """保存(JSON 序列化)。"""
        async with aiosqlite.connect(self._db_path) as db:
            payload = json.dumps(value, ensure_ascii=False, default=str)
            await db.execute(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)",
                (key, payload),
            )
            await db.commit()

    async def load(self, key: str) -> Any | None:
        """加载。"""
        async with aiosqlite.connect(self._db_path) as db:
            async with db.execute("SELECT value FROM kv WHERE key = ?", (key,)) as cur:
                row = await cur.fetchone()
                if row is None:
                    return None
                try:
                    return json.loads(row[0])
                except (json.JSONDecodeError, TypeError):
                    return row[0]

    async def delete(self, key: str) -> bool:
        """删除。"""
        async with aiosqlite.connect(self._db_path) as db:
            cur = await db.execute("DELETE FROM kv WHERE key = ?", (key,))
            await db.commit()
            return cur.rowcount > 0

    async def exists(self, key: str) -> bool:
        """检查存在。"""
        async with aiosqlite.connect(self._db_path) as db:
            async with db.execute("SELECT 1 FROM kv WHERE key = ?", (key,)) as cur:
                row = await cur.fetchone()
                return row is not None

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """执行 SQL 查询。

        支持 `SELECT key, value FROM kv WHERE key LIKE ?` 风格。
        """
        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            if params:
                positional = self._convert_params(sql, params)
                async with db.execute(sql, positional) as cur:
                    rows = await cur.fetchall()
            else:
                async with db.execute(sql) as cur:
                    rows = await cur.fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def _convert_params(sql: str, params: dict[str, Any]) -> list[Any]:
        """将 dict params 转为位置参数列表(按 ? 出现顺序)。"""
        # 简化:仅按 key 顺序生成
        return list(params.values())

    @asynccontextmanager
    async def transaction(self):
        """事务。"""
        async with aiosqlite.connect(self._db_path) as db:
            tx = _SQLiteTransaction(db)
            async with tx:
                yield self

    async def health_check(self) -> bool:
        """健康检查(简单 SELECT 1)。"""
        try:
            async with aiosqlite.connect(self._db_path) as db:
                async with db.execute("SELECT 1") as cur:
                    await cur.fetchone()
            return True
        except Exception:  # noqa: BLE001
            return False

    async def truncate_all(self) -> None:
        """清空表。"""
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute("DELETE FROM kv")
            await db.commit()


__all__ = ["SQLitePersistence"]