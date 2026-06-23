"""v7 Checkpoint 存储(I-3:append-only)。"""

from __future__ import annotations

import json
from typing import Any, Protocol, runtime_checkable

from v7_core.kernel.state import KernelState
from v7_shared.ids import generate_id


@runtime_checkable
class CheckpointStore(Protocol):
    """Checkpoint 存储接口。"""

    async def save(self, state: KernelState) -> str:
        ...

    async def load(self, checkpoint_id: str) -> KernelState | None:
        ...

    async def list_checkpoints(self) -> list[str]:
        ...


class InMemoryCheckpointStore(CheckpointStore):
    """进程内 Checkpoint 存储(append-only)。"""

    def __init__(self) -> None:
        self._checkpoints: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []

    async def save(self, state: KernelState) -> str:
        """保存 checkpoint,返回 ID。"""
        cp_id = generate_id("cp")
        self._checkpoints[cp_id] = json.loads(state.model_dump_json())
        self._order.append(cp_id)
        return cp_id

    async def load(self, checkpoint_id: str) -> KernelState | None:
        """加载 checkpoint(append-only,不可修改)。"""
        data = self._checkpoints.get(checkpoint_id)
        if data is None:
            return None
        return KernelState.model_validate(data)

    async def list_checkpoints(self) -> list[str]:
        """列出所有 checkpoint ID(按时间顺序)。"""
        return list(self._order)


__all__ = ["CheckpointStore", "InMemoryCheckpointStore"]