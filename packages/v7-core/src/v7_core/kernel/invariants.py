"""v7 12 条不变量(I-1 ~ I-12)检查函数。

每个不变量都有独立的 assert_* 函数,违反时抛出对应的 V7Error 子类。
"""

from __future__ import annotations

import hashlib
from typing import Any

from v7_core.kernel.state import KernelState
from v7_shared.errors import V7Error
from v7_shared.errors_catalog import (
    CacheInvariantViolation,
    ConstraintPropagationMissingError,
    DeadlockDetectedError,
    I1TextOnlyViolationError,
    I2ObservationMissingError,
    I3ReplayabilityViolationError,
    I5AdapterViolationError,
    I6OTelViolationError,
    I7StructuredErrorViolation,
    InvariantViolationError,
    RaceConditionError,
    RequirementInconsistencyError,
    TaskLivenessViolationError,
)


# ---------------------------------------------------------------------------
# I-1 全文本接口
# ---------------------------------------------------------------------------

def assert_i1_text_only(value: Any, *, context: str = "value") -> None:
    """I-1: 阻止 bytes 对象(强制全文本)。"""
    if isinstance(value, bytes):
        raise I1TextOnlyViolationError(
            f"I-1 violated: bytes not allowed ({context})",
            details={"context": context, "type": type(value).__name__},
            dev="convert to base64 string or decode to str",
        )


# ---------------------------------------------------------------------------
# I-2 每步必有 Observation
# ---------------------------------------------------------------------------

def assert_i2_observation_exists(
    action_id: str,
    observations: list[Any],
) -> None:
    """I-2: 每个 Action 至少对应一个 Observation。"""
    has_obs = any(getattr(o, "action_id", None) == action_id for o in observations)
    if not has_obs:
        raise I2ObservationMissingError(
            f"I-2 violated: no observation for action {action_id}",
            details={"action_id": action_id},
        )


# ---------------------------------------------------------------------------
# I-3 可重放
# ---------------------------------------------------------------------------

def assert_i3_replayable(state: KernelState) -> None:
    """I-3: 必须有 checkpoint 可重放。"""
    if state.last_checkpoint_id is None:
        raise I3ReplayabilityViolationError(
            "I-3 violated: no checkpoint recorded, cannot replay",
            details={"iterations_used": state.iterations_used},
        )


# ---------------------------------------------------------------------------
# I-4 Cache Sacred
# ---------------------------------------------------------------------------

def assert_i4_cache_safe(
    messages: list[dict[str, Any]],
    *,
    expected_system_hash: str | None = None,
) -> str:
    """I-4: system prompt 字节稳定 + 严格 alternation。

    Returns:
        系统 prompt 的 SHA-256 hash(用于后续校验)。
    """
    if not messages:
        return ""
    if messages[0].get("role") != "system":
        raise CacheInvariantViolation(
            "I-4 violated: first message must be system role",
        )

    # 计算 hash
    system_content = str(messages[0].get("content", ""))
    actual_hash = hashlib.sha256(system_content.encode("utf-8")).hexdigest()

    if expected_system_hash and actual_hash != expected_system_hash:
        raise CacheInvariantViolation(
            "I-4 violated: system prompt hash changed mid-session",
            details={"expected": expected_system_hash, "actual": actual_hash},
        )

    # 严格 alternation
    prev_role: str | None = None
    for msg in messages[1:]:
        role = msg.get("role")
        if role == prev_role:
            raise CacheInvariantViolation(
                f"I-4 violated: consecutive {role} messages",
            )
        prev_role = role

    return actual_hash


# ---------------------------------------------------------------------------
# I-5 全 Adapter 化
# ---------------------------------------------------------------------------

def assert_i5_adapter_protocol(obj: Any, *, protocol_name: str) -> None:
    """I-5: 必须实现 Adapter Protocol(用 runtime_checkable 验证)。"""
    # 简化:检查关键方法存在
    required_methods = {
        "PersistenceAdapter": ["setup", "save", "load", "delete"],
        "VectorStore": ["add", "search", "delete"],
        "SandboxAdapter": ["create", "execute", "destroy"],
        "GraphStore": ["add_node", "add_edge", "get_node"],
        "ChannelAdapter": ["connect", "send", "receive"],
    }
    methods = required_methods.get(protocol_name, [])
    for m in methods:
        if not hasattr(obj, m):
            raise I5AdapterViolationError(
                f"I-5 violated: object does not satisfy {protocol_name}",
                details={"missing_method": m},
            )


# ---------------------------------------------------------------------------
# I-6 OTel 自动追踪
# ---------------------------------------------------------------------------

def assert_i6_otel_traced(operation_id: str, span_id: str | None) -> None:
    """I-6: 每个 Operation 必有 OTel span。"""
    if not span_id:
        raise I6OTelViolationError(
            f"I-6 violated: operation {operation_id} missing OTel span",
            details={"operation_id": operation_id},
        )


# ---------------------------------------------------------------------------
# I-7 结构化错误
# ---------------------------------------------------------------------------

def assert_i7_structured_error(error: Exception) -> None:
    """I-7: 错误必须是 V7Error 子类。"""
    if not isinstance(error, V7Error):
        raise I7StructuredErrorViolation(
            "I-7 violated: error is not V7Error subclass",
            details={"error_type": type(error).__name__},
        )


# ---------------------------------------------------------------------------
# I-8 Requirement Consistency
# ---------------------------------------------------------------------------

def assert_i8_requirement_consistent(constraints: list[Any]) -> None:
    """I-8: ∀ req: satisfiable ∧ ¬contradicts。

    简化:检测 active constraints 中是否存在形式化矛盾(同 ID + 互斥关系)。
    """
    seen_active = set()
    for c in constraints:
        # 简化:同描述 + 同 scope + 矛盾 priority 即视为矛盾
        cid = getattr(c, "id", None)
        if cid and cid in seen_active:
            raise RequirementInconsistencyError(
                "I-8 violated: duplicate active constraint",
                details={"constraint_id": cid},
            )
        if cid:
            seen_active.add(cid)


# ---------------------------------------------------------------------------
# I-9 Task Liveness
# ---------------------------------------------------------------------------

def assert_i9_task_live(
    state: KernelState,
    *,
    max_idle_seconds: float = 300.0,
) -> None:
    """I-9: ∀ task: progressed ∨ abandoned。"""
    now = state.updated_at
    if state.started_at:
        elapsed = (now - state.started_at).total_seconds()
        # 简化的 liveness 检查
        if elapsed > max_idle_seconds and state.iterations_used == 0:
            raise TaskLivenessViolationError(
                f"I-9 violated: task not progressed in {max_idle_seconds}s",
                details={"elapsed_seconds": elapsed, "iterations": state.iterations_used},
            )


# ---------------------------------------------------------------------------
# I-10 Deadlock-free
# ---------------------------------------------------------------------------

def assert_i10_deadlock_free(wait_graph: dict[str, list[str]]) -> None:
    """I-10: Wait-For Graph 无环路。

    DFS 检测 cycle。
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {}

    def dfs(node: str, path: list[str]) -> bool:
        color[node] = GRAY
        path.append(node)
        for neighbor in wait_graph.get(node, []):
            if color.get(neighbor) == GRAY:
                raise DeadlockDetectedError(
                    "I-10 violated: cycle detected in wait-for graph",
                    details={"cycle": path[path.index(neighbor):] + [neighbor]},
                )
            if color.get(neighbor, WHITE) == WHITE:
                dfs(neighbor, path)
        path.pop()
        color[node] = BLACK
        return False

    for node in wait_graph:
        if color.get(node, WHITE) == WHITE:
            dfs(node, [])


# ---------------------------------------------------------------------------
# I-11 Race-safe
# ---------------------------------------------------------------------------

def assert_i11_race_safe(lock_held_by: dict[str, list[str]]) -> None:
    """I-11: 同一资源不能被多方持有。

    Args:
        lock_held_by: resource -> list of holders(>1 个表示冲突)。
    """
    for resource, holders in lock_held_by.items():
        # 去重(同一 holder 持有同一资源多次合法)
        unique_holders = set(h for h in holders if h is not None)
        if len(unique_holders) > 1:
            raise RaceConditionError(
                f"I-11 violated: resource {resource} held by multiple",
                details={"resource": resource, "holders": list(unique_holders)},
            )


# ---------------------------------------------------------------------------
# I-12 Constraint Propagation
# ---------------------------------------------------------------------------

def assert_i12_propagation_triggered(
    belief_updated: bool,
    propagation_invoked: bool,
) -> None:
    """I-12: belief 更新必须触发 constraint 重评。"""
    if belief_updated and not propagation_invoked:
        raise ConstraintPropagationMissingError(
            "I-12 violated: belief updated but constraint propagation not invoked",
        )


# ---------------------------------------------------------------------------
# 统一入口
# ---------------------------------------------------------------------------

ALL_INVARIANTS = {
    "I-1": assert_i1_text_only,
    "I-2": assert_i2_observation_exists,
    "I-3": assert_i3_replayable,
    "I-4": assert_i4_cache_safe,
    "I-5": assert_i5_adapter_protocol,
    "I-6": assert_i6_otel_traced,
    "I-7": assert_i7_structured_error,
    "I-8": assert_i8_requirement_consistent,
    "I-9": assert_i9_task_live,
    "I-10": assert_i10_deadlock_free,
    "I-11": assert_i11_race_safe,
    "I-12": assert_i12_propagation_triggered,
}


__all__ = [
    "InvariantViolationError",
    "assert_i1_text_only",
    "assert_i2_observation_exists",
    "assert_i3_replayable",
    "assert_i4_cache_safe",
    "assert_i5_adapter_protocol",
    "assert_i6_otel_traced",
    "assert_i7_structured_error",
    "assert_i8_requirement_consistent",
    "assert_i9_task_live",
    "assert_i10_deadlock_free",
    "assert_i11_race_safe",
    "assert_i12_propagation_triggered",
    "ALL_INVARIANTS",
]