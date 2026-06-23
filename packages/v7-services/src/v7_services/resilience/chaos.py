"""v7 Resilience(FMEA + Fallback + Recovery + DR + Chaos)。"""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Awaitable, Callable, TypeVar


class FailureMode(str, Enum):
    """失败模式。"""

    NETWORK_PARTITION = "network_partition"
    REDIS_DOWN = "redis_down"
    LLM_TIMEOUT = "llm_timeout"
    LLM_RATE_LIMIT = "llm_rate_limit"
    DISK_FULL = "disk_full"
    OOM = "oom"
    SANDBOX_ESCAPE = "sandbox_escape"


@dataclass
class FMEAEntry:
    """FMEA 条目。"""

    failure_mode: FailureMode
    severity: int  # 1-10
    occurrence: int  # 1-10
    detectability: int  # 1-10
    rpn: int = 0

    mitigation: str = ""

    def compute_rpn(self) -> int:
        self.rpn = self.severity * self.occurrence * self.detectability
        return self.rpn


class FMEA:
    """v7 FMEA 目录。"""

    def __init__(self) -> None:
        self._entries: list[FMEAEntry] = []

    def add(self, entry: FMEAEntry) -> None:
        entry.compute_rpn()
        self._entries.append(entry)

    def high_risk(self, threshold: int = 50) -> list[FMEAEntry]:
        return [e for e in self._entries if e.rpn >= threshold]


class FallbackStrategy:
    """v7 Fallback(主路径失败时的备选)。"""

    def __init__(self, fallbacks: list[Callable[..., Awaitable[Any]]]) -> None:
        self._fallbacks = fallbacks

    async def execute(self, primary: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any) -> Any:
        """先尝试 primary,失败后依次尝试 fallbacks。"""
        try:
            return await primary(*args, **kwargs)
        except Exception:
            for fb in self._fallbacks:
                try:
                    return await fb(*args, **kwargs)
                except Exception:
                    continue
            raise


@dataclass
class RecoveryPlan:
    """灾难恢复计划。"""

    name: str
    rto_minutes: int  # Recovery Time Objective
    rpo_minutes: int  # Recovery Point Objective
    steps: list[str] = field(default_factory=list)

    def check_objectives(self, actual_recovery_minutes: float, actual_data_loss_minutes: float) -> bool:
        """检查是否达成 RTO/RPO 目标。"""
        return actual_recovery_minutes <= self.rto_minutes and actual_data_loss_minutes <= self.rpo_minutes


class ChaosEngine:
    """v7 Chaos Engineering 引擎。"""

    @staticmethod
    async def inject_network_partition(
        service: Callable[..., Awaitable[Any]],
        *args: Any,
        duration_seconds: float = 1.0,
        **kwargs: Any,
    ) -> Any:
        """注入网络分区(模拟 timeout)。"""
        try:
            return await asyncio.wait_for(
                service(*args, **kwargs),
                timeout=duration_seconds,
            )
        except asyncio.TimeoutError as e:
            raise ConnectionError(f"network partition simulated ({duration_seconds}s)") from e

    @staticmethod
    async def inject_random_failure(
        service: Callable[..., Awaitable[Any]],
        *args: Any,
        failure_rate: float = 0.5,
        **kwargs: Any,
    ) -> Any:
        """按概率注入失败。"""
        if random.random() < failure_rate:
            raise RuntimeError(f"chaos: random failure injected (rate={failure_rate})")
        return await service(*args, **kwargs)


__all__ = [
    "FailureMode",
    "FMEAEntry",
    "FMEA",
    "FallbackStrategy",
    "RecoveryPlan",
    "ChaosEngine",
]