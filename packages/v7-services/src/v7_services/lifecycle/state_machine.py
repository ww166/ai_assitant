"""v7 Task Lifecycle State Machine(14 状态 + Liveness Monitor)。"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from enum import Enum

from v7_shared.errors_catalog import TaskLivenessViolationError
from v7_shared.ids import TaskId


class LifecycleState(str, Enum):
    """v7 14 状态生命周期。"""

    CREATED = "created"
    PENDING = "pending"
    SCHEDULED = "scheduled"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    BLOCKED = "blocked"  # 等待资源
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    ABANDONED = "abandoned"
    DEADLOCKED = "deadlocked"


# 合法转换(简化)
VALID_TRANSITIONS: dict[LifecycleState, set[LifecycleState]] = {
    LifecycleState.CREATED: {LifecycleState.PENDING, LifecycleState.SCHEDULED, LifecycleState.CANCELLED},
    LifecycleState.PENDING: {LifecycleState.QUEUED, LifecycleState.RUNNING, LifecycleState.CANCELLED, LifecycleState.SCHEDULED},
    LifecycleState.SCHEDULED: {LifecycleState.PENDING, LifecycleState.CANCELLED},
    LifecycleState.QUEUED: {LifecycleState.RUNNING, LifecycleState.CANCELLED, LifecycleState.BLOCKED},
    LifecycleState.RUNNING: {
        LifecycleState.PAUSED,
        LifecycleState.COMPLETED,
        LifecycleState.FAILED,
        LifecycleState.TIMEOUT,
        LifecycleState.RETRYING,
        LifecycleState.BLOCKED,
        LifecycleState.DEADLOCKED,
    },
    LifecycleState.PAUSED: {LifecycleState.RUNNING, LifecycleState.CANCELLED},
    LifecycleState.BLOCKED: {LifecycleState.QUEUED, LifecycleState.DEADLOCKED, LifecycleState.CANCELLED},
    LifecycleState.RETRYING: {LifecycleState.RUNNING, LifecycleState.FAILED},
    LifecycleState.DEADLOCKED: {LifecycleState.QUEUED, LifecycleState.CANCELLED},
    LifecycleState.FAILED: {LifecycleState.RETRYING, LifecycleState.ABANDONED},
    LifecycleState.TIMEOUT: {LifecycleState.RETRYING, LifecycleState.ABANDONED},
    LifecycleState.COMPLETED: set(),
    LifecycleState.CANCELLED: set(),
    LifecycleState.ABANDONED: set(),
}


def can_transition(from_state: LifecycleState, to_state: LifecycleState) -> bool:
    """检查状态转换是否合法。"""
    return to_state in VALID_TRANSITIONS.get(from_state, set())


class LifecycleTracker:
    """v7 生命周期跟踪器。"""

    def __init__(self) -> None:
        self._states: dict[TaskId, LifecycleState] = {}
        self._last_update: dict[TaskId, datetime] = {}

    def set_state(self, task_id: TaskId, state: LifecycleState) -> bool:
        """设置状态(自动校验转换合法性)。

        首次调用(无现有状态)自动接受,后续转换按 VALID_TRANSITIONS 校验。
        """
        if task_id not in self._states:
            # 首次:直接接受
            self._states[task_id] = state
            self._last_update[task_id] = datetime.utcnow()
            return True
        current = self._states[task_id]
        if current == state:
            return True
        if not can_transition(current, state):
            return False
        self._states[task_id] = state
        self._last_update[task_id] = datetime.utcnow()
        return True

    def get_state(self, task_id: TaskId) -> LifecycleState | None:
        return self._states.get(task_id)

    def all_states(self) -> dict[TaskId, LifecycleState]:
        return dict(self._states)


class LivenessMonitor:
    """v7 Liveness Monitor(I-9:∀ task: progressed ∨ abandoned)。"""

    def __init__(self, tracker: LifecycleTracker, max_idle_seconds: float = 300.0) -> None:
        self._tracker = tracker
        self._max_idle = max_idle_seconds

    async def check(self, task_id: TaskId) -> bool:
        """检查 task 是否还活着(返回 True 表示 alive)。"""
        state = self._tracker.get_state(task_id)
        if state is None:
            return False
        if state in {LifecycleState.COMPLETED, LifecycleState.CANCELLED, LifecycleState.ABANDONED, LifecycleState.FAILED, LifecycleState.TIMEOUT}:
            return True  # 终态 = alive(已完成)
        last_update = self._tracker._last_update.get(task_id)  # type: ignore[attr-defined]
        if last_update is None:
            return True
        elapsed = (datetime.utcnow() - last_update).total_seconds()
        if elapsed > self._max_idle:
            return False
        return True

    async def assert_live(self, task_id: TaskId) -> None:
        """断言 task alive,否则抛 I-9 错误。"""
        if not await self.check(task_id):
            raise TaskLivenessViolationError(
                f"I-9 violated: task {task_id} not progressed in {self._max_idle}s",
                details={"task_id": task_id, "max_idle_seconds": self._max_idle},
            )


__all__ = [
    "LifecycleState",
    "LifecycleTracker",
    "LivenessMonitor",
    "VALID_TRANSITIONS",
    "can_transition",
]