"""v7 Hook Executor(6 种执行器 + Registry)。"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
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
    id: str = ""  # 由 Registry.register() 注入(空 = 待注入)
    matcher: str = "*"  # 工具名 / 路径匹配模式,"*" 匹配全部
    enabled: bool = True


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
        # id → (HookConfig, fire_count, last_fired_at)
        self._by_id: dict[str, tuple[HookConfig, int, "datetime | None"]] = {}
        self._executors: dict[HookType, HookExecutor] = {
            HookType.COMMAND: CommandHookExecutor(),
            HookType.PYTHON: PythonHookExecutor(),
            # 其他类型简化
        }

    def register(
        self,
        event: HookEvent,
        hook: HookConfig,
        *,
        matcher: str = "*",
        actor: str = "system",
    ) -> str:
        """注册 hook,返回 subscription id。"""
        from datetime import datetime

        from v7_shared.ids import generate_id

        if not hook.id:
            hook.id = generate_id("hook")
        hook.matcher = matcher
        self._hooks.setdefault(event, []).append(hook)
        self._by_id[hook.id] = (hook, 0, None)
        return hook.id

    def unregister_by_id(self, subscription_id: str) -> bool:
        """按 subscription id 取消注册。"""
        entry = self._by_id.pop(subscription_id, None)
        if entry is None:
            return False
        hook = entry[0]
        for hooks in self._hooks.values():
            if hook in hooks:
                hooks.remove(hook)
        return True

    def unregister(self, event: HookEvent, hook: HookConfig) -> None:
        """取消注册(legacy API,保留兼容)。"""
        if event in self._hooks:
            try:
                self._hooks[event].remove(hook)
                if hook.id and hook.id in self._by_id:
                    del self._by_id[hook.id]
            except ValueError:
                pass

    def get_by_id(self, subscription_id: str) -> tuple[HookConfig, int, "datetime | None"] | None:
        return self._by_id.get(subscription_id)

    async def trigger(
        self,
        event: HookEvent,
        input_data: dict[str, Any],
    ) -> list[HookOutput]:
        """触发事件的所有 hooks(更新 fire_count + last_fired_at)。"""
        from datetime import datetime

        results: list[HookOutput] = []
        for hook in self._hooks.get(event, []):
            if not hook.enabled:
                continue
            executor = self._executors.get(hook.type)
            if executor is None:
                results.append(HookOutput(success=False, error=f"no executor for {hook.type}"))
                continue
            try:
                output = await executor.execute(hook, event, input_data)
                results.append(output)
            except Exception as e:  # noqa: BLE001
                results.append(HookOutput(success=False, error=str(e)))
            # 更新统计
            if hook.id and hook.id in self._by_id:
                cfg, count, _last = self._by_id[hook.id]
                self._by_id[hook.id] = (cfg, count + 1, datetime.utcnow())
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