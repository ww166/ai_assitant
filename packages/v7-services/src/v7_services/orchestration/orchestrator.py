"""v7 Task Orchestrator + 5 Task 类型。

参考 Temporal / Inngest 的工业实现,设计 v7 旁路任务编排系统。
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Literal

from croniter import croniter
from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import ComponentId, TaskId, generate_id


class TaskTriggerType(str, Enum):
    """v7 任务触发类型。"""

    SCHEDULED = "scheduled"          # cron
    ONE_TIME = "one_time"             # future timestamp
    CONDITIONAL = "conditional"       # 满足条件时触发
    HOOK_TRIGGERED = "hook_triggered"  # 事件驱动
    MANUAL = "manual"                 # 手动触发
    DEPENDENT = "dependent"           # 依赖其他任务
    INTERVAL = "interval"             # 间隔重复


class TaskStatus(str, Enum):
    """任务状态。"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class TaskAction(BaseModel):
    """v7 Task Action(可执行单元)。"""

    model_config = ConfigDict(extra="forbid")

    # Agent task
    agent_id: str | None = None
    prompt: str = ""
    context: dict[str, Any] = Field(default_factory=dict)

    # Workflow task
    workflow_name: str | None = None
    workflow_input: dict[str, Any] = Field(default_factory=dict)

    # Tool call
    tool_name: str | None = None
    tool_args: dict[str, Any] = Field(default_factory=dict)

    # Shell command
    command: str | None = None
    working_dir: str | None = None

    # HTTP webhook
    webhook_url: str | None = None
    webhook_method: Literal["GET", "POST", "PUT", "DELETE"] = "POST"
    webhook_payload: dict[str, Any] = Field(default_factory=dict)


class Condition(BaseModel):
    """触发条件。"""

    model_config = ConfigDict(extra="forbid")

    expression: str  # 简化:Python 表达式
    description: str = ""


class BaseTask(BaseModel):
    """v7 Task 基类。"""

    model_config = ConfigDict(extra="forbid")

    id: TaskId = Field(default_factory=lambda: TaskId(generate_id("task")))
    name: str = Field(min_length=1)
    description: str = ""

    # 触发
    trigger: TaskTriggerType
    enabled: bool = True

    # 执行内容
    action: TaskAction

    # 配置
    max_retries: int = Field(default=3, ge=0)
    retry_delay_seconds: int = Field(default=60, ge=0)

    # 历史
    last_run_at: datetime | None = None
    last_run_status: TaskStatus | None = None
    next_run_at: datetime | None = None

    # 元数据
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    created_by: ComponentId = Field(default=ComponentId("system"))
    tags: list[str] = Field(default_factory=list)


class ScheduledTask(BaseTask):
    """定时任务(cron)。"""

    trigger: Literal[TaskTriggerType.SCHEDULED] = TaskTriggerType.SCHEDULED  # type: ignore[assignment]
    schedule: str  # cron 表达式
    timezone: str = "UTC"

    def next_run(self, after: datetime | None = None) -> datetime | None:
        """计算下次运行时间。"""
        base = after or datetime.utcnow()
        try:
            itr = croniter(self.schedule, base)
            return itr.get_next(datetime)
        except Exception:
            return None


class OneTimeTask(BaseTask):
    """一次性任务。"""

    trigger: Literal[TaskTriggerType.ONE_TIME] = TaskTriggerType.ONE_TIME  # type: ignore[assignment]
    run_at: datetime


class ConditionalTask(BaseTask):
    """条件性任务。"""

    trigger: Literal[TaskTriggerType.CONDITIONAL] = TaskTriggerType.CONDITIONAL  # type: ignore[assignment]
    conditions: list[Condition] = Field(default_factory=list)
    condition_logic: Literal["and", "or"] = "and"
    check_interval_seconds: int = Field(default=60, ge=1)
    max_triggers_per_day: int = Field(default=100, ge=1)


class HookTriggeredTask(BaseTask):
    """Hook 触发任务。"""

    trigger: Literal[TaskTriggerType.HOOK_TRIGGERED] = TaskTriggerType.HOOK_TRIGGERED  # type: ignore[assignment]
    trigger_event: str  # 'PostToolUse' / 'Notification' etc.
    matcher: str = "*"
    throttle_per_minute: int = Field(default=60, ge=1)


class DependentTask(BaseTask):
    """依赖任务。"""

    trigger: Literal[TaskTriggerType.DEPENDENT] = TaskTriggerType.DEPENDENT  # type: ignore[assignment]
    depends_on: list[TaskId] = Field(default_factory=list)
    trigger_when: Literal["all_success", "any_success", "all_complete", "any_complete"] = "all_success"


class TaskOrchestrator:
    """v7 Task Orchestrator(Temporal-style)。"""

    def __init__(self) -> None:
        self._tasks: dict[TaskId, BaseTask] = {}
        self._running: set[TaskId] = set()
        self._lock = asyncio.Lock()

    async def register(self, task: BaseTask) -> None:
        """注册任务。"""
        async with self._lock:
            self._tasks[task.id] = task

    async def trigger(self, task_id: TaskId) -> bool:
        """手动触发任务。"""
        async with self._lock:
            task = self._tasks.get(task_id)
        if task is None or not task.enabled:
            return False
        if task_id in self._running:
            return False
        self._running.add(task_id)
        try:
            task.last_run_status = TaskStatus.RUNNING
            task.last_run_at = datetime.utcnow()
            # 实际执行(简化:仅记录状态)
            task.last_run_status = TaskStatus.COMPLETED
            return True
        finally:
            self._running.discard(task_id)

    async def cancel(self, task_id: TaskId) -> bool:
        """取消任务。"""
        async with self._lock:
            task = self._tasks.get(task_id)
        if task is None:
            return False
        task.last_run_status = TaskStatus.CANCELLED
        return True

    def get_task(self, task_id: TaskId) -> BaseTask | None:
        return self._tasks.get(task_id)

    def list_tasks(self) -> list[BaseTask]:
        return list(self._tasks.values())


__all__ = [
    "TaskTriggerType",
    "TaskStatus",
    "TaskAction",
    "Condition",
    "BaseTask",
    "ScheduledTask",
    "OneTimeTask",
    "ConditionalTask",
    "HookTriggeredTask",
    "DependentTask",
    "TaskOrchestrator",
]