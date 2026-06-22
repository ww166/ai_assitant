"""SQLitePersistence 测试。"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from v7_infra.persistence import PersistenceAdapter, SQLitePersistence


@pytest.fixture
async def db():
    """临时 SQLite 数据库。"""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "test.db"
        p = SQLitePersistence(db_path)
        await p.setup()
        yield p
        # cleanup happens via tmp


@pytest.mark.asyncio
async def test_save_load_simple(db: SQLitePersistence) -> None:
    """基本保存/加载。"""
    await db.save("k", "hello")
    assert await db.load("k") == "hello"


@pytest.mark.asyncio
async def test_save_load_dict(db: SQLitePersistence) -> None:
    """dict round-trip。"""
    data = {"a": 1, "b": [1, 2, 3]}
    await db.save("dict", data)
    assert await db.load("dict") == data


@pytest.mark.asyncio
async def test_load_missing(db: SQLitePersistence) -> None:
    """不存在返回 None。"""
    assert await db.load("nope") is None


@pytest.mark.asyncio
async def test_delete(db: SQLitePersistence) -> None:
    """删除。"""
    await db.save("k", "v")
    assert await db.delete("k") is True
    assert await db.exists("k") is False


@pytest.mark.asyncio
async def test_exists(db: SQLitePersistence) -> None:
    """exists 检查。"""
    await db.save("k", "v")
    assert await db.exists("k") is True
    assert await db.exists("other") is False


@pytest.mark.asyncio
async def test_health_check(db: SQLitePersistence) -> None:
    """health check 通过。"""
    assert await db.health_check() is True


@pytest.mark.asyncio
async def test_truncate_all(db: SQLitePersistence) -> None:
    """truncate 清空。"""
    await db.save("a", 1)
    await db.save("b", 2)
    await db.truncate_all()
    assert await db.load("a") is None


@pytest.mark.asyncio
async def test_query_select_keys(db: SQLitePersistence) -> None:
    """SELECT 查询。"""
    await db.save("goal:1", {"id": 1})
    await db.save("goal:2", {"id": 2})
    await db.save("plan:1", {"id": 1})
    rows = await db.query("SELECT key FROM kv WHERE key LIKE ?", {"pattern": "goal:%"})
    keys = {r["key"] for r in rows}
    assert keys == {"goal:1", "goal:2"}


@pytest.mark.asyncio
async def test_transaction_commit(db: SQLitePersistence) -> None:
    """事务提交。"""
    async with db.transaction() as tx:
        await db.save("tx:1", "committed")
    assert await db.load("tx:1") == "committed"


@pytest.mark.asyncio
async def test_persistence_adapter_protocol(db: SQLitePersistence) -> None:
    """Protocol 兼容。"""
    assert isinstance(db, PersistenceAdapter)


@pytest.mark.asyncio
async def test_save_overwrites(db: SQLitePersistence) -> None:
    """保存覆盖。"""
    await db.save("k", "v1")
    await db.save("k", "v2")
    assert await db.load("k") == "v2"