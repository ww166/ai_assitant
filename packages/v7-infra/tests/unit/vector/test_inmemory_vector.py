"""InMemoryVectorStore 测试。"""

from __future__ import annotations

import pytest

from v7_infra.vector import InMemoryVectorStore, VectorStore


@pytest.mark.asyncio
async def test_add_and_search() -> None:
    """基本添加 + 搜索。"""
    store = InMemoryVectorStore()
    await store.add("a", [1.0, 0.0, 0.0])
    await store.add("b", [0.0, 1.0, 0.0])
    await store.add("c", [0.9, 0.1, 0.0])

    hits = await store.search([1.0, 0.0, 0.0], k=2)
    assert len(hits) == 2
    assert hits[0].id == "a"
    assert hits[0].score == pytest.approx(1.0, abs=1e-6)


@pytest.mark.asyncio
async def test_search_with_filter() -> None:
    """带 metadata filter 的搜索。"""
    store = InMemoryVectorStore()
    await store.add("a", [1.0, 0.0], {"kind": "goal"})
    await store.add("b", [0.9, 0.1], {"kind": "plan"})
    await store.add("c", [1.0, 0.0], {"kind": "goal"})

    hits = await store.search([1.0, 0.0], k=10, filter={"kind": "goal"})
    assert {h.id for h in hits} == {"a", "c"}


@pytest.mark.asyncio
async def test_delete() -> None:
    """删除。"""
    store = InMemoryVectorStore()
    await store.add("a", [1.0, 0.0])
    assert await store.delete("a") is True
    assert await store.count() == 0
    assert await store.delete("nonexistent") is False


@pytest.mark.asyncio
async def test_update() -> None:
    """更新向量。"""
    store = InMemoryVectorStore()
    await store.add("a", [1.0, 0.0])
    assert await store.update("a", [0.0, 1.0]) is True
    hits = await store.search([0.0, 1.0], k=1)
    assert hits[0].id == "a"

    # 更新不存在的
    assert await store.update("nonexistent", [0.0, 1.0]) is False


@pytest.mark.asyncio
async def test_count() -> None:
    """count。"""
    store = InMemoryVectorStore()
    assert await store.count() == 0
    await store.add("a", [1.0])
    await store.add("b", [2.0])
    assert await store.count() == 2


@pytest.mark.asyncio
async def test_dimension_mismatch() -> None:
    """维度不匹配应报错。"""
    store = InMemoryVectorStore()
    await store.add("a", [1.0, 0.0])
    with pytest.raises(ValueError, match="dimension"):
        await store.search([1.0, 0.0, 0.0])


def test_protocol_compliance() -> None:
    """Protocol 兼容。"""
    assert isinstance(InMemoryVectorStore(), VectorStore)


@pytest.mark.asyncio
async def test_zero_vector_returns_zero_score() -> None:
    """零向量相似度为 0。"""
    store = InMemoryVectorStore()
    await store.add("a", [0.0, 0.0])
    hits = await store.search([0.0, 0.0])
    assert hits[0].score == 0.0