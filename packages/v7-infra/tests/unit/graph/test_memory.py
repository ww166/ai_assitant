"""NetworkXGraphStore 测试。"""

from __future__ import annotations

import pytest

from v7_infra.graph import GraphStore, NetworkXGraphStore


@pytest.mark.asyncio
async def test_add_node() -> None:
    """添加节点。"""
    g = NetworkXGraphStore()
    await g.add_node("alice", {"age": 30})
    assert await g.get_node("alice") == {"age": 30}


@pytest.mark.asyncio
async def test_add_edge_and_neighbors() -> None:
    """添加边 + 邻居查询。"""
    g = NetworkXGraphStore()
    await g.add_node("alice")
    await g.add_node("bob")
    await g.add_edge("alice", "bob", "knows")

    all_neighbors = await g.get_neighbors("alice")
    assert "bob" in all_neighbors

    # 指定 relation
    knows_neighbors = await g.get_neighbors("alice", relation="knows")
    assert "bob" in knows_neighbors

    other_neighbors = await g.get_neighbors("alice", relation="works_with")
    assert "bob" not in other_neighbors


@pytest.mark.asyncio
async def test_find_path() -> None:
    """路径查找。"""
    g = NetworkXGraphStore()
    for n in ["a", "b", "c", "d"]:
        await g.add_node(n)
    await g.add_edge("a", "b", "next")
    await g.add_edge("b", "c", "next")
    await g.add_edge("c", "d", "next")

    path = await g.find_path("a", "d")
    assert path == ["a", "b", "c", "d"]


@pytest.mark.asyncio
async def test_find_path_no_path() -> None:
    """无路径。"""
    g = NetworkXGraphStore()
    await g.add_node("a")
    await g.add_node("b")
    assert await g.find_path("a", "b") is None


@pytest.mark.asyncio
async def test_detect_cycles() -> None:
    """环路检测。"""
    g = NetworkXGraphStore()
    for n in ["a", "b", "c"]:
        await g.add_node(n)
    await g.add_edge("a", "b", "next")
    await g.add_edge("b", "c", "next")
    await g.add_edge("c", "a", "next")  # cycle

    cycles = await g.detect_cycles()
    assert len(cycles) >= 1


@pytest.mark.asyncio
async def test_delete_node_and_edge() -> None:
    """删除节点 + 边。"""
    g = NetworkXGraphStore()
    await g.add_node("a")
    await g.add_node("b")
    await g.add_edge("a", "b", "knows")

    assert await g.delete_edge("a", "b", "knows") is True
    assert await g.delete_edge("a", "b", "knows") is False  # already gone

    assert await g.delete_node("a") is True
    assert await g.delete_node("nonexistent") is False


@pytest.mark.asyncio
async def test_counts() -> None:
    """节点 + 边计数。"""
    g = NetworkXGraphStore()
    assert await g.count_nodes() == 0
    assert await g.count_edges() == 0
    await g.add_node("a")
    await g.add_node("b")
    await g.add_edge("a", "b", "knows")
    assert await g.count_nodes() == 2
    assert await g.count_edges() == 1


@pytest.mark.asyncio
async def test_get_node_missing() -> None:
    """节点不存在返回 None。"""
    g = NetworkXGraphStore()
    assert await g.get_node("nonexistent") is None


def test_protocol_compliance() -> None:
    """Protocol 兼容。"""
    assert isinstance(NetworkXGraphStore(), GraphStore)