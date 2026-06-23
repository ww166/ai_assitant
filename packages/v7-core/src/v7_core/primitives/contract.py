"""v7 Contract 原语(多 Agent 承诺)。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import AgentInstanceId, ContractId


class ContractStatus(str, Enum):
    """Contract 状态。"""

    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    FULFILLED = "fulfilled"
    BROKEN = "broken"
    EXPIRED = "expired"


class Contract(BaseModel):
    """v7 Contract 原语(多 Agent 承诺,CNP / Auction / Delegate 共享)。"""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: ContractId

    # 当事方
    issuer: AgentInstanceId  # 任务发起方
    contractor: AgentInstanceId  # 任务执行方

    # 任务
    task_description: str
    acceptance_criteria: list[str] = Field(default_factory=list)

    # 条款
    deadline: datetime | None = None
    cost_limit_usd: float | None = Field(default=None, ge=0.0)
    sla: dict[str, Any] = Field(default_factory=dict)  # 服务等级协议

    # 状态
    status: ContractStatus = ContractStatus.PROPOSED
    status_history: list[dict[str, Any]] = Field(default_factory=list)

    # 结果
    result: dict[str, Any] | None = None
    result_delivered_at: datetime | None = None

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    accepted_at: datetime | None = None
    expires_at: datetime | None = None

    # 元数据
    metadata: dict[str, Any] = Field(default_factory=dict)


__all__ = ["Contract", "ContractStatus"]