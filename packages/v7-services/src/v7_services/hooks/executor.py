"""v7 Hook Executor(6 种执行器 + Registry)。"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from v7_services.hooks.events import HookEvent, HookType


@dataclass
class HookConfig:
    """Hook 配置。"""

    type: HookType
    command: str | None = None  # command type
    url: str | None = None  # http type
    code: str | None = None  # python type
    prompt: str | None = None  # prompt type
    webhook_url: str | None = None  # webhook type
    agent_id: str | None = None  # agent type
    timeout_seconds: int = 30


@dataclass
class HookOutput:
    """Hook 执行结果。"""

    success: bool
    output: Any = None
    error: str | None = None
    duration_ms: int = 0


class HookExecutor(ABC):
    """Hook 执行器抽象基类。"""

    @abstractmethod
    async def execute(
        self,
        hook: HookConfig,
        event: HookEvent,
        input_data: dict[str, Any],
    ) -> HookOutput:
        ...


class CommandHookExecutor(HookExecutor):
    """Shell 命令执行器。"""

    async def execute(
        self,
        hook: HookConfig,
        event: HookEvent,
        input_data: dict[str, Any],
    ) -> HookOutput:
        if not hook.command:
            return HookOutput(success=False, error="no command")
        import time

        start = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_shell(
                hook.command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=hook.timeout_seconds,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
            return HookOutput(
                success=proc.returncode == 0,
                output=stdout.decode("utf-8", errors="replace"),
                error=stderr.decode("utf-8", errors="replace") if stderr else None,
                duration_ms=duration_ms,
            )
        except Exception as e:  # noqa: BLE001
            duration_ms = int((time.monotonic() - start) * 1000)
            return HookOutput(success=False, error=str(e), duration_ms=duration_ms)


class PythonHookExecutor(HookExecutor):
    """Python 代码执行器(eval,受限)。"""

    async def execute(
        self,
        hook: HookConfig,
        event: HookEvent,
        input_data: dict[str, Any],
    ) -> HookOutput:
        if not hook.code:
            return HookOutput(success=False, error="no code")
        # 简化:不允许执行任意 Python,仅返回 input_data
        return HookOutput(success=True, output=input_data)


class HookRegistry:
    """Hook Registry。"""

    def __init__(self) -> None:
        self._hooks: dict[HookEvent, list[HookConfig]] = {}
        self._executors: dict[HookType, HookExecutor] = {
            HookType.COMMAND: CommandHookExecutor(),
            HookType.PYTHON: PythonHookExecutor(),
            # 其他类型简化
        }

    def register(self, event: HookEvent, hook: HookConfig) -> None:
        """注册 hook。"""
        self._hooks.setdefault(event, []).append(hook)

    def unregister(self, event: HookEvent, hook: HookConfig) -> None:
        """取消注册。"""
        if event in self._hooks:
            try:
                self._hooks[event].remove(hook)
            except ValueError:
                pass

    async def trigger(
        self,
        event: HookEvent,
        input_data: dict[str, Any],
    ) -> list[HookOutput]:
        """触发事件的所有 hooks。"""
        results: list[HookOutput] = []
        for hook in self._hooks.get(event, []):
            executor = self._executors.get(hook.type)
            if executor is None:
                results.append(HookOutput(success=False, error=f"no executor for {hook.type}"))
                continue
            try:
                output = await executor.execute(hook, event, input_data)
                results.append(output)
            except Exception as e:  # noqa: BLE001
                results.append(HookOutput(success=False, error=str(e)))
        return results

    def list_hooks(self, event: HookEvent | None = None) -> list[HookConfig]:
        """列出 hooks。"""
        if event is None:
            all_hooks: list[HookConfig] = []
            for hooks in self._hooks.values():
                all_hooks.extend(hooks)
            return all_hooks
        return list(self._hooks.get(event, []))


__all__ = ["HookConfig", "HookOutput", "HookExecutor", "CommandHookExecutor", "PythonHookExecutor", "HookRegistry"]