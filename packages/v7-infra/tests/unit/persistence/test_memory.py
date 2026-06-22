"""InMemoryPersistence 测试。"""

from __future__ import annotations

import asyncio

import pytest

from v7_infra.persistence import InMemoryPersistence, PersistenceAdapter


class TestInMemoryPersistenceBasics:
    """基础 CRUD。"""

    @pytest.mark.asyncio
    async def test_save_load_simple_value(self) -> None:
        """基本保存/加载。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("k1", "hello")
        assert await p.load("k1") == "hello"

    @pytest.mark.asyncio
    async def test_save_load_dict(self) -> None:
        """保存/加载 dict。"""
        p = InMemoryPersistence()
        await p.setup()
        data = {"name": "alice", "age": 30}
        await p.save("user:1", data)
        assert await p.load("user:1") == data

    @pytest.mark.asyncio
    async def test_save_load_list(self) -> None:
        """保存/加载 list。"""
        p = InMemoryPersistence()
        await p.setup()
        data = [1, 2, 3, "four"]
        await p.save("list:1", data)
        assert await p.load("list:1") == data

    @pytest.mark.asyncio
    async def test_load_missing_returns_none(self) -> None:
        """不存在返回 None。"""
        p = InMemoryPersistence()
        await p.setup()
        assert await p.load("nonexistent") is None

    @pytest.mark.asyncio
    async def test_save_overwrites(self) -> None:
        """重复保存覆盖。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("k", "v1")
        await p.save("k", "v2")
        assert await p.load("k") == "v2"


class TestInMemoryPersistenceDelete:
    """删除与存在性检查。"""

    @pytest.mark.asyncio
    async def test_delete_existing(self) -> None:
        """删除已存在键返回 True。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("k", "v")
        assert await p.delete("k") is True

    @pytest.mark.asyncio
    async def test_delete_missing_returns_false(self) -> None:
        """删除不存在键返回 False。"""
        p = InMemoryPersistence()
        await p.setup()
        assert await p.delete("nope") is False

    @pytest.mark.asyncio
    async def test_exists(self) -> None:
        """exists 检查。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("k", "v")
        assert await p.exists("k") is True
        assert await p.exists("other") is False


class TestInMemoryPersistenceQuery:
    """LIKE 查询。"""

    @pytest.mark.asyncio
    async def test_like_query(self) -> None:
        """LIKE 查询匹配前缀。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("goal:1", {"id": 1})
        await p.save("goal:2", {"id": 2})
        await p.save("plan:1", {"id": 1})
        results = await p.query("SELECT * FROM kv WHERE key LIKE ?", {"pattern": "goal:%"})
        assert len(results) == 2
        assert all(r["key"].startswith("goal:") for r in results)


class TestInMemoryPersistenceHealth:
    """健康检查与维护。"""

    @pytest.mark.asyncio
    async def test_health_check(self) -> None:
        """总是健康。"""
        p = InMemoryPersistence()
        await p.setup()
        assert await p.health_check() is True

    @pytest.mark.asyncio
    async def test_truncate_all(self) -> None:
        """truncate_all 清空。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("a", 1)
        await p.save("b", 2)
        await p.truncate_all()
        assert await p.load("a") is None
        assert p.size == 0


class TestInMemoryPersistenceConcurrency:
    """并发安全。"""

    @pytest.mark.asyncio
    async def test_concurrent_saves(self) -> None:
        """并发保存不丢数据。"""
        p = InMemoryPersistence()
        await p.setup()
        await asyncio.gather(*(p.save(f"k{i}", i) for i in range(100)))
        for i in range(100):
            assert await p.load(f"k{i}") == i


class TestPersistenceAdapterProtocol:
    """Protocol 验证。"""

    def test_inmemory_is_persistence_adapter(self) -> None:
        """InMemoryPersistence 满足 PersistenceAdapter Protocol。"""
        p = InMemoryPersistence()
        assert isinstance(p, PersistenceAdapter)