"""v7 Request 原语(用户输入)。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import RequestId, SessionId


class RequestStatus(str, Enum):
    """Request 状态。"""

    PENDING = "pending"
    PARSING = "parsing"
    PARSED = "parsed"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class Request(BaseModel):
    """v7 Request 原语(用户输入的标准化表示)。"""

    model_config = ConfigDict(extra="forbid")

    id: RequestId
    session_id: SessionId

    # 内容
    raw_text: str = Field(min_length=1)
    intent: str | None = None  # 三层意图理解后的结果

    # 来源
    channel: str = "cli"
    user_id: str | None = None

    # 上下文引用
    context_snapshot_id: str | None = None

    # 状态
    status: RequestStatus = RequestStatus.PENDING

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    completed_at: datetime | None = None

    # 附加数据
    metadata: dict[str, Any] = Field(default_factory=dict)
    attachments: list[dict[str, Any]] = Field(default_factory=list)


__all__ = ["Request", "RequestStatus"]