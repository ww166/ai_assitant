"""v7 Sandbox Adapter 接口 + Local 实现。"""

from __future__ import annotations

import asyncio
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class SandboxConfig:
    """Sandbox 配置。"""

    image: str | None = None
    cpu_limit: float = 1.0
    memory_limit_mb: int = 512
    timeout_seconds: int = 30
    isolate_network: bool = True
    read_only_filesystem: bool = True
    working_directory: str = "/tmp"
    env_vars: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CommandResult:
    """命令执行结果。"""

    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False


@runtime_checkable
class SandboxAdapter(Protocol):
    """v7 Sandbox Adapter 接口。"""

    async def create(self, config: SandboxConfig) -> "SandboxInstance":
        ...

    async def execute(
        self,
        sandbox_id: str,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult:
        ...

    async def upload_file(
        self,
        sandbox_id: str,
        local_path: Path,
        remote_path: str,
    ) -> None:
        ...

    async def download_file(
        self,
        sandbox_id: str,
        remote_path: str,
        local_path: Path,
    ) -> None:
        ...

    async def destroy(self, sandbox_id: str) -> None:
        ...


@dataclass
class SandboxInstance:
    """Sandbox 运行时实例句柄。"""

    sandbox_id: str
    config: SandboxConfig
    backend: "SandboxAdapter"
    state: dict[str, Any] = field(default_factory=dict)


class LocalSandbox(SandboxAdapter):
    """本地进程 sandbox(开发/测试用)。

    使用 asyncio.create_subprocess_exec 隔离。
    注意:无真正的安全隔离,仅适用于开发场景。
    生产环境应使用 DockerSandbox 或 FirecrackerSandbox。
    """

    def __init__(self) -> None:
        self._instances: dict[str, SandboxInstance] = {}

    async def create(self, config: SandboxConfig) -> SandboxInstance:
        """创建本地 sandbox(临时目录 + 进程池)。"""
        sandbox_id = f"local_{id(self)}_{len(self._instances)}"
        work_dir = Path(tempfile.mkdtemp(prefix=f"v7_sandbox_{sandbox_id}_"))
        instance = SandboxInstance(
            sandbox_id=sandbox_id,
            config=config,
            backend=self,
            state={"work_dir": work_dir},
        )
        self._instances[sandbox_id] = instance
        return instance

    async def execute(
        self,
        sandbox_id: str,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult:
        """执行命令。"""
        instance = self._instances.get(sandbox_id)
        if instance is None:
            raise ValueError(f"unknown sandbox: {sandbox_id}")
        work_dir = instance.state["work_dir"]

        import time

        start = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(work_dir),
                env=instance.config.env_vars or None,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=timeout_seconds,
                )
                duration_ms = int((time.monotonic() - start) * 1000)
                return CommandResult(
                    exit_code=proc.returncode or 0,
                    stdout=stdout.decode("utf-8", errors="replace"),
                    stderr=stderr.decode("utf-8", errors="replace"),
                    duration_ms=duration_ms,
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                duration_ms = int((time.monotonic() - start) * 1000)
                return CommandResult(
                    exit_code=-1,
                    stdout="",
                    stderr=f"timeout after {timeout_seconds}s",
                    duration_ms=duration_ms,
                    timed_out=True,
                )
        except Exception as e:  # noqa: BLE001
            duration_ms = int((time.monotonic() - start) * 1000)
            return CommandResult(
                exit_code=-1,
                stdout="",
                stderr=str(e),
                duration_ms=duration_ms,
            )

    async def upload_file(
        self,
        sandbox_id: str,
        local_path: Path,
        remote_path: str,
    ) -> None:
        """上传文件(直接复制到 sandbox 工作目录)。"""
        instance = self._instances.get(sandbox_id)
        if instance is None:
            raise ValueError(f"unknown sandbox: {sandbox_id}")
        work_dir = instance.state["work_dir"]
        target = work_dir / remote_path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(local_path).read_bytes())

    async def download_file(
        self,
        sandbox_id: str,
        remote_path: str,
        local_path: Path,
    ) -> None:
        """下载文件。"""
        instance = self._instances.get(sandbox_id)
        if instance is None:
            raise ValueError(f"unknown sandbox: {sandbox_id}")
        work_dir = instance.state["work_dir"]
        source = work_dir / remote_path.lstrip("/")
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        Path(local_path).write_bytes(source.read_bytes())

    async def destroy(self, sandbox_id: str) -> None:
        """销毁 sandbox(清理临时目录)。"""
        instance = self._instances.pop(sandbox_id, None)
        if instance is not None:
            import shutil

            work_dir = instance.state.get("work_dir")
            if work_dir is not None and work_dir.exists():
                shutil.rmtree(work_dir, ignore_errors=True)


__all__ = [
    "SandboxConfig",
    "CommandResult",
    "SandboxAdapter",
    "SandboxInstance",
    "LocalSandbox",
]