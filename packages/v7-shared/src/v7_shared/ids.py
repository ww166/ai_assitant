"""v7 强类型 ID 系统。

为每个核心实体(Goal / Plan / Action / Observation / Belief / ...)提供 NewType 包装,
避免字符串误用 + 提供 IDE 自动补全。

ID 格式:`{prefix}_{ulid}`,例如:
- `goal_01HXYZ...`
- `plan_01ABC...`

ULID 由 26 个字符组成(Crockford Base32),128-bit 随机数 + 48-bit 时间戳。
"""

from __future__ import annotations

from typing import NewType

from ulid import ULID

# ---------------------------------------------------------------------------
# 核心实体 IDs(运行时零开销,仅类型层)
# ---------------------------------------------------------------------------

GoalId = NewType("GoalId", str)
"""Goal 原语的唯一标识。"""

PlanId = NewType("PlanId", str)
"""Plan 原语的唯一标识。"""

ActionId = NewType("ActionId", str)
"""Action 原语的唯一标识。"""

ObservationId = NewType("ObservationId", str)
"""Observation 原语的唯一标识。"""

BeliefId = NewType("BeliefId", str)
"""Belief 原语的唯一标识。"""

ValueId = NewType("ValueId", str)
"""Value 原语的唯一标识。"""

RequestId = NewType("RequestId", str)
"""Request 原语的唯一标识。"""

ConstraintId = NewType("ConstraintId", str)
"""Constraint 原语的唯一标识。"""

ContractId = NewType("ContractId", str)
"""Contract 原语的唯一标识。"""

# ---------------------------------------------------------------------------
# Runtime IDs
# ---------------------------------------------------------------------------

SessionId = NewType("SessionId", str)
"""用户会话 ID。"""

AgentInstanceId = NewType("AgentInstanceId", str)
"""AgentInstance 运行时实例 ID。"""

OperationId = NewType("OperationId", str)
"""Operation 单元 ID(单次 LLM 调用 + Tool 调用)。"""

TurnId = NewType("TurnId", str)
"""Turn(用户消息-助手响应) ID。"""

TaskId = NewType("TaskId", str)
"""v7 Orchestrator 任务 ID。"""

ComponentId = NewType("ComponentId", str)
"""v7 Component ID(Harness / Adapter / Tool / Skill ...)。"""

ChannelId = NewType("ChannelId", str)
"""Channel Adapter ID(CLI / Slack / Telegram ...)。"""

SandboxId = NewType("SandboxId", str)
"""Sandbox 运行时实例 ID。"""

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

# 已知 prefix 集合(防止拼写错误)
KNOWN_PREFIXES: frozenset[str] = frozenset(
    {
        "goal",
        "plan",
        "action",
        "obs",
        "belief",
        "value",
        "request",
        "constraint",
        "contract",
        "session",
        "agent",
        "op",
        "turn",
        "task",
        "comp",
        "channel",
        "sandbox",
        "ann",  # CNP announcement
        "bid",  # CNP bid
    }
)


def generate_id(prefix: str = "") -> str:
    """生成 v7 ID。

    Args:
        prefix: 可选前缀(必须为 snake_case 小写)。若提供,生成 `{prefix}_{ulid}` 格式。

    Returns:
        ID 字符串。空 prefix 时返回纯 ULID。

    Example:
        >>> generate_id("goal")
        'goal_01HXYZABCDEF...'
        >>> generate_id()
        '01HXYZABCDEF...'
    """
    ulid = str(ULID())
    if prefix:
        if not prefix.replace("_", "").isalnum() or not prefix.islower():
            raise ValueError(
                f"prefix must be snake_case lowercase alphanumeric, got: {prefix!r}"
            )
        return f"{prefix}_{ulid}"
    return ulid


def extract_prefix(id_value: str) -> str | None:
    """从 ID 中提取 prefix。

    Args:
        id_value: 完整 ID 字符串。

    Returns:
        prefix 部分(不含下划线),若无 prefix 则返回 None。

    Example:
        >>> extract_prefix("goal_01HXYZ...")
        'goal'
        >>> extract_prefix("01HXYZ...")
        None
    """
    if "_" not in id_value:
        return None
    prefix = id_value.split("_", 1)[0]
    return prefix if prefix in KNOWN_PREFIXES else prefix


__all__ = [
    "GoalId",
    "PlanId",
    "ActionId",
    "ObservationId",
    "BeliefId",
    "ValueId",
    "RequestId",
    "ConstraintId",
    "ContractId",
    "SessionId",
    "AgentInstanceId",
    "OperationId",
    "TurnId",
    "TaskId",
    "ComponentId",
    "ChannelId",
    "SandboxId",
    "KNOWN_PREFIXES",
    "generate_id",
    "extract_prefix",
]