"""v7 进程级应用状态(单例)。

**这是整个 v7 进程(后端 API + TUI + Web UI 通过同一进程)的运行时真相。**

任何 router / TUI pane / Web UI 页面读"v7 系统的状态"必须通过
``get_app_state()``,不直接 import 各业务包的内部对象。

设计要点:
- 单例,进程内一个实例
- 线程安全(``threading.Lock`` 保护可变字段)
- 不在 asyncio 协程内做阻塞 I/O(初始化用同步内存实现,跟真实
  v7-core / v7-cognition / v7-services 包的 in-memory 适配器配合)
- 所有 API router ``Depends(get_app_state)`` 拿这个实例
- TUI 通过 HTTP client 调后端 API,**不直接**用 AppState
  (TUI 是前端,跟 Web UI 一样走 HTTP 隔离层)
"""

from __future__ import annotations

import asyncio
import threading
from collections import defaultdict
from datetime import datetime
from typing import Any, AsyncIterator, Callable, TypeVar

from pydantic import BaseModel, Field

from v7_shared.ids import (
    AgentInstanceId,
    BeliefId,
    ConstraintId,
    GoalId,
    PlanId,
    generate_id,
)
from v7_shared.logging import get_logger
from v7_shared.terminology import SSEEventType, consistency_check

logger = get_logger(__name__)

T = TypeVar("T")


# =============================================================================
# 事件载荷(所有 SSE 推的消息格式)
# =============================================================================

class StreamEvent(BaseModel):
    """统一 SSE / WebSocket 事件载荷。"""

    type: SSEEventType
    timestamp: datetime
    payload: dict[str, Any] = Field(default_factory=dict)
    sequence: int = 0  # 单调递增,客户端去重用

    def to_sse(self) -> str:
        """序列化为 SSE 协议格式。"""
        import json

        body = json.dumps(
            {
                "type": self.type.value,
                "timestamp": self.timestamp.isoformat() + "Z",
                "sequence": self.sequence,
                **self.payload,
            },
            default=str,
        )
        return f"event: {self.type.value}\ndata: {body}\n\n"


# =============================================================================
# 事件 Broker(发布 / 订阅)
# =============================================================================

class EventBroker:
    """进程内事件 Broker。

    任何 router 在状态变化时调 ``publish(StreamEvent(...))``,所有订阅者
    (SSE 流 / WebSocket 房间)会立刻收到。简单的 in-process pub/sub,生产
    可换 NATS / Redis Streams,接口不变。
    """

    def __init__(self) -> None:
        self._subscribers: list[asyncio.Queue[StreamEvent]] = []
        self._lock = threading.Lock()
        self._sequence = 0

    def publish(self, event_type: SSEEventType, payload: dict[str, Any] | None = None) -> StreamEvent:
        """同步发布事件(返回事件对象,可在 caller 链入响应)。"""
        from v7_shared.time import utcnow

        with self._lock:
            self._sequence += 1
            event = StreamEvent(
                type=event_type,
                timestamp=utcnow(),
                payload=payload or {},
                sequence=self._sequence,
            )
            for queue in list(self._subscribers):
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:
                    logger.warning("broker_queue_full", queue_size=queue.qsize())
        return event

    def subscribe(self) -> asyncio.Queue[StreamEvent]:
        """异步订阅(返回 Queue,调用方 ``async for``)。"""
        queue: asyncio.Queue[StreamEvent] = asyncio.Queue(maxsize=1000)
        with self._lock:
            self._subscribers.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[StreamEvent]) -> None:
        with self._lock:
            try:
                self._subscribers.remove(queue)
            except ValueError:
                pass

    async def stream(self) -> AsyncIterator[StreamEvent]:
        """async generator 形式的订阅。"""
        queue = self.subscribe()
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            self.unsubscribe(queue)

    @property
    def sequence(self) -> int:
        return self._sequence


# =============================================================================
# AppState 主类
# =============================================================================

class AppState:
    """v7 进程级应用状态。

    持有:
    - Goal / Plan / Belief / Memory / Hook 的运行时数据(委托给真实
      v7-cognition / v7-services 的 in-memory 适配器)
    - EventBroker(进程内 pub/sub)
    - 当前活跃 session / user
    - 审计日志(append-only)
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.broker = EventBroker()
        # Task queue(惰性启动,见 ensure_task_queue) — 可选,没装 / 没 task 模块也能跑
        try:
            from v7_shared.task import TaskQueue  # noqa: F401
            self._task_queue: TaskQueue | None = None
            self._task_queue_started = False
        except ImportError:
            self._task_queue = None
            self._task_queue_started = True  # skip 启动

        # === Goal / Plan runtime ===
        # 真实 v7-core.kernel 与 v7-core.primitives 不可用时,用 in-memory 镜像
        # 保证前端有可观察的状态。生产环境 KernelLoop 接管,这里只是镜像。
        from v7_core.primitives import Goal, Plan, PlanStep
        from v7_cognition.belief import BeliefStore
        from v7_cognition.constraint import ConstraintGraph
        from v7_cognition.memory import (
            L0Conversation,
            L1Session,
            L2Project,
            L3Individual,
            L4Company,
            L5Domain,
        )
        from v7_services.hooks import HookRegistry
        from v7_services.skills import Skill, SkillRegistry
        # v7_services.multiagent 在仓库当前阶段只导出 CNP / Consensus / Deadlock
        # (v7_impl 阶段补 Delegate / Kanban / Cron / Auction)。见术语表。

        self.goals: dict[GoalId, Goal] = {}
        self.plans: dict[PlanId, Plan] = {}
        self.goal_phase: dict[GoalId, str] = {}  # KernelPhase name
        self.goal_observations: dict[GoalId, list[dict[str, Any]]] = defaultdict(list)
        self.goal_events: dict[GoalId, list[StreamEvent]] = defaultdict(list)

        # === Cognition ===
        self.belief_store = BeliefStore()
        self.constraint_graph = ConstraintGraph()
        self.memory_layers = {
            "L0": L0Conversation(),
            "L1": L1Session(),
            "L2": L2Project(),
            "L3": L3Individual(),
            "L4": L4Company(),
            "L5": L5Domain(),
        }

        # === Services ===
        self.hook_registry = HookRegistry()
        self.skill_registry = SkillRegistry()
        # 真实 v7-services.multiagent 只导出 3 个协议(CNP / Consensus / Deadlock);
        # 其余 3 个(Delegate / Kanban / Cron)在 v7_impl 阶段实现,这里保留 key 槽位。
        from v7_services.multiagent import (
            ContractNetManager,
            ConsensusManager,
            DeadlockDetector,
        )

        self.multiagent_protocols: dict[str, Any] = {
            "contract_net": ContractNetManager(agent_id=AgentInstanceId(generate_id("agent"))),
            "consensus": ConsensusManager(
                agent_id=AgentInstanceId(generate_id("agent")),
                peers=[AgentInstanceId(generate_id("agent")) for _ in range(2)],
            ),
            "deadlock": DeadlockDetector(),
            # 槽位:这些协议在 v7_impl 阶段补全,key 与术语表一致
            "delegate": None,
            "kanban": None,
            "cron": None,
            "auction": None,
        }

        # === Cost & safety (live) ===
        self.cost_today_usd: float = 0.0
        self.cost_budget_usd: float = 50.0
        self.cost_by_model: dict[str, float] = defaultdict(float)
        self.safety_violations: list[dict[str, Any]] = []

        # === Session / User ===
        self.active_sessions: dict[str, dict[str, Any]] = {}

        # === Audit log(append-only) ===
        self.audit_log: list[dict[str, Any]] = []

        # === Invariant counters ===
        self.invariant_violations: dict[str, int] = defaultdict(int)

        # === Check consistency at boot ===
        issues = consistency_check()
        if issues:
            for issue in issues:
                logger.error("terminology_inconsistency", issue=issue)
        else:
            logger.info("terminology_consistent")

    # ----- Goal lifecycle -----

    def submit_goal(
        self,
        description: str,
        *,
        cost_budget_usd: float | None = None,
        priority: float = 0.5,
        tags: list[str] | None = None,
        actor: str = "user",
    ) -> Goal:
        """提交新 Goal:写状态 + 推 SSE 事件。"""
        from v7_core.primitives import Criterion, Goal
        from v7_shared.ids import GoalId as _GoalId

        with self._lock:
            goal = Goal(
                id=_GoalId(generate_id("goal")),
                description=description,
                success_criteria=[Criterion(description=description, threshold=1.0)],
                cost_budget_usd=cost_budget_usd,
                priority=priority,
                tags=tags or [],
                created_by=actor,
            )
            self.goals[goal.id] = goal
            self.goal_phase[goal.id] = "pending"
            self.audit("goal.submit", {"goal_id": goal.id, "actor": actor, "description": description})
            event = self.broker.publish(
                SSEEventType.GOAL_CREATED,
                {
                    "goal_id": goal.id,
                    "description": description,
                    "status": "pending",
                    "cost_budget_usd": cost_budget_usd,
                    "priority": priority,
                },
            )
            self.goal_events[goal.id].append(event)
            return goal

    def get_goal(self, goal_id: str) -> Goal | None:
        with self._lock:
            return self.goals.get(goal_id)  # type: ignore[return-value]

    def list_goals(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Goal]:
        with self._lock:
            goals = list(self.goals.values())
        if status:
            goals = [g for g in goals if g.status.value == status]
        return goals[offset : offset + limit]

    def update_goal_phase(
        self,
        goal_id: str,
        phase: str,
        observation: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            self.goal_phase[goal_id] = phase
            if observation:
                self.goal_observations[goal_id].append(observation)
        self.broker.publish(
            SSEEventType.GOAL_PHASE_CHANGED,
            {"goal_id": goal_id, "phase": phase, "observation": observation or {}},
        )

    def complete_goal(self, goal_id: str, success: bool) -> None:
        with self._lock:
            if goal_id in self.goals:
                from v7_core.primitives import GoalStatus as _GS
                self.goals[goal_id].status = _GS.ACHIEVED if success else _GS.FAILED  # type: ignore[index]
                self.goals[goal_id].completed_at = datetime.utcnow()
        self.broker.publish(
            SSEEventType.GOAL_COMPLETED if success else SSEEventType.GOAL_FAILED,
            {"goal_id": goal_id, "success": success},
        )
        self.audit("goal.complete", {"goal_id": goal_id, "success": success})

    def pause_goal(self, goal_id: str, reason: str = "") -> None:
        self.broker.publish(SSEEventType.GOAL_PAUSED, {"goal_id": goal_id, "reason": reason})
        self.audit("goal.pause", {"goal_id": goal_id, "reason": reason})

    def resume_goal(self, goal_id: str) -> None:
        self.broker.publish(SSEEventType.GOAL_RESUMED, {"goal_id": goal_id})
        self.audit("goal.resume", {"goal_id": goal_id})

    def cancel_goal(self, goal_id: str, reason: str = "") -> None:
        with self._lock:
            if goal_id in self.goals:
                from v7_core.primitives import GoalStatus as _GS
                self.goals[goal_id].status = _GS.ABANDONED  # type: ignore[index]
        self.broker.publish(SSEEventType.GOAL_CANCELLED, {"goal_id": goal_id, "reason": reason})
        self.audit("goal.cancel", {"goal_id": goal_id, "reason": reason})

    # ----- Belief -----

    async def list_beliefs(self, keyword: str = "") -> list[Any]:
        return await self.belief_store.search_by_keyword(keyword)

    async def get_belief(self, belief_id: str) -> Any | None:
        return await self.belief_store.get(belief_id)  # type: ignore[arg-type]

    # ----- Memory -----

    def get_memory_layer(self, layer: str):
        return self.memory_layers.get(layer)

    async def memory_search(self, layer: str, query: str, max_results: int = 10) -> list[Any]:
        mem = self.memory_layers.get(layer)
        if mem is None:
            return []
        return await mem.search(query, max_results)

    # ----- Cost -----

    def record_cost(self, model: str, usd: float) -> None:
        with self._lock:
            self.cost_today_usd += usd
            self.cost_by_model[model] += usd
        threshold = self.cost_budget_usd * 0.8
        if self.cost_today_usd >= threshold:
            self.broker.publish(
                SSEEventType.COST_THRESHOLD,
                {"current": self.cost_today_usd, "budget": self.cost_budget_usd, "model": model},
            )

    # ----- Audit -----

    def audit(self, action: str, details: dict[str, Any]) -> None:
        with self._lock:
            self.audit_log.append(
                {
                    "action": action,
                    "timestamp": datetime.utcnow().isoformat() + "Z",
                    **details,
                }
            )

    # ----- Invariant -----

    def record_invariant_violation(self, invariant_id: str, details: dict[str, Any]) -> None:
        with self._lock:
            self.invariant_violations[invariant_id] += 1
        self.broker.publish(
            SSEEventType.INVARIANT_VIOLATED,
            {"invariant_id": invariant_id, "details": details},
        )

    # ----- Task queue -----

    def ensure_task_queue(self, max_concurrent: int = 4) -> Any:
        """惰性创建并启动 TaskQueue(确保绑到当前 event loop)。

        API + TUI / Web 都通过这个方法拿到 TaskQueue,不直接 new。
        """
        import asyncio

        from v7_shared.task import TaskQueue

        if self._task_queue is None:
            self._task_queue = TaskQueue(
                max_concurrent=max_concurrent,
                broker=self.broker,
            )
        if not self._task_queue_started:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # 在跑的事件循环里,直接 create_task
                    loop.create_task(self._task_queue.start())
                    self._task_queue_started = True
            except RuntimeError:
                # 没有事件循环 / 不在 async context — 标记 True,handler 第一次调用 ensure_task_queue 时再启动
                self._task_queue_started = False
        return self._task_queue

    # ----- Health -----

    def health_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "goals_count": len(self.goals),
                "beliefs_count": self.belief_store.size,
                "memory_items": {
                    layer_id: len(layer.items) for layer_id, layer in self.memory_layers.items()
                },
                "active_sessions": len(self.active_sessions),
                "cost_today_usd": self.cost_today_usd,
                "cost_budget_usd": self.cost_budget_usd,
                "events_published": self.broker.sequence,
                "audit_count": len(self.audit_log),
                "invariant_violations": dict(self.invariant_violations),
            }


# =============================================================================
# 单例访问
# =============================================================================

_state: AppState | None = None
_state_lock = threading.Lock()


def get_app_state() -> AppState:
    """获取进程级 AppState 单例(线程安全)。"""
    global _state
    if _state is None:
        with _state_lock:
            if _state is None:
                _state = AppState()
    return _state


def reset_app_state() -> None:
    """重置单例(测试用)。"""
    global _state
    with _state_lock:
        _state = None


__all__ = [
    "StreamEvent",
    "EventBroker",
    "AppState",
    "get_app_state",
    "reset_app_state",
]
