"""v7 5 种 Workflow 范式(Anthropic Building Effective Agents)。"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WorkflowType(str, Enum):
    """5 种 Anthropic 风格 Workflow。"""

    PROMPT_CHAIN = "prompt_chain"
    ROUTING = "routing"
    PARALLEL = "parallel"
    ORCHESTRATOR_WORKERS = "orchestrator_workers"
    EVALUATOR_OPTIMIZER = "evaluator_optimizer"


class Workflow(BaseModel):
    """v7 Workflow 定义。"""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    type: WorkflowType
    description: str = ""

    # 步骤定义(自由形式)
    steps: list[dict[str, Any]] = Field(default_factory=list)

    # 配置
    max_iterations: int = Field(default=10, ge=1)
    parallel: bool = False


__all__ = ["Workflow", "WorkflowType"]