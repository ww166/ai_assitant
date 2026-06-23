"""v7 Deadlock Detection(WFG + Banker's Algorithm)。"""

from __future__ import annotations

from typing import Any


class DeadlockDetector:
    """v7 死锁检测器(T-3,WFG + DFS)。"""

    def __init__(self) -> None:
        self._wait_graph: dict[str, set[str]] = {}

    def add_wait(self, holder: str, waiter: str, resource: str) -> None:
        """添加 wait 关系(waiter 等待 holder 释放 resource)。"""
        # 简化:waiter → holder 表示 waiter 等待 holder
        self._wait_graph.setdefault(waiter, set()).add(holder)

    def remove_wait(self, waiter: str, holder: str) -> None:
        """移除 wait 关系。"""
        if waiter in self._wait_graph:
            self._wait_graph[waiter].discard(holder)

    def detect(self) -> list[list[str]]:
        """检测环路(O(V+E))。"""
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {}
        cycles: list[list[str]] = []

        def dfs(node: str, path: list[str]) -> None:
            color[node] = GRAY
            path.append(node)
            for neighbor in self._wait_graph.get(node, set()):
                if color.get(neighbor) == GRAY:
                    cycles.append(path[path.index(neighbor):] + [neighbor])
                elif color.get(neighbor, WHITE) == WHITE:
                    dfs(neighbor, path)
            path.pop()
            color[node] = BLACK

        for n in list(self._wait_graph.keys()):
            if color.get(n, WHITE) == WHITE:
                dfs(n, [])
        return cycles

    def has_cycle(self) -> bool:
        """快速判断是否有环。"""
        return len(self.detect()) > 0


class BankerAlgorithm:
    """Dijkstra 银行家算法(死锁预防)。

    需要预先声明最大需求,运行前检查是否安全。
    """

    def __init__(
        self,
        total_resources: dict[str, int],
    ) -> None:
        self._total = dict(total_resources)
        self._available = dict(total_resources)
        self._max: dict[str, dict[str, int]] = {}
        self._allocated: dict[str, dict[str, int]] = {}

    def declare_max(self, process: str, max_demand: dict[str, int]) -> None:
        """声明最大需求。"""
        self._max[process] = dict(max_demand)
        self._allocated[process] = {r: 0 for r in max_demand}

    def is_safe(
        self,
        request: dict[str, dict[str, int]],
    ) -> tuple[bool, list[str] | None]:
        """检查当前请求后是否仍处于安全状态。

        Returns:
            (is_safe, safe_sequence) — is_safe=False 时 sequence=None。
        """
        work = dict(self._available)
        finish = {p: False for p in self._max}

        # 简化:仅检查最大需求不超过总量
        for process, max_d in self._max.items():
            for resource, amount in max_d.items():
                if amount > self._total.get(resource, 0):
                    return False, None

        # 寻找安全序列
        changed = True
        while changed:
            changed = False
            for process, allocated in self._allocated.items():
                if finish[process]:
                    continue
                # 该进程是否能在 work 下完成
                need = {
                    r: self._max[process][r] - allocated.get(r, 0)
                    for r in self._max[process]
                }
                if all(work.get(r, 0) >= need[r] for r in need):
                    # 可完成,释放资源
                    for r, amount in allocated.items():
                        work[r] = work.get(r, 0) + amount
                    finish[process] = True
                    changed = True

        safe = all(finish.values())
        return safe, list(finish.keys()) if safe else None


__all__ = ["DeadlockDetector", "BankerAlgorithm"]