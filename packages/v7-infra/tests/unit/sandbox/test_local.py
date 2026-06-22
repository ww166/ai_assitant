"""LocalSandbox + SandboxConfig 测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from v7_infra.sandbox import (
    CommandResult,
    LocalSandbox,
    SandboxAdapter,
    SandboxConfig,
)


@pytest.mark.asyncio
async def test_create_sandbox() -> None:
    """创建 sandbox。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig())
    assert instance.sandbox_id.startswith("local_")
    await sb.destroy(instance.sandbox_id)


@pytest.mark.asyncio
async def test_execute_simple_command() -> None:
    """执行简单命令。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig())
    result = await sb.execute(instance.sandbox_id, "echo hello")
    assert result.exit_code == 0
    assert "hello" in result.stdout
    assert result.timed_out is False
    await sb.destroy(instance.sandbox_id)


@pytest.mark.asyncio
async def test_execute_failing_command() -> None:
    """执行失败命令。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig())
    result = await sb.execute(instance.sandbox_id, "exit 1")
    assert result.exit_code == 1
    await sb.destroy(instance.sandbox_id)


@pytest.mark.asyncio
async def test_execute_timeout() -> None:
    """命令超时。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig(timeout_seconds=1))
    result = await sb.execute(instance.sandbox_id, "sleep 5", timeout_seconds=1)
    assert result.timed_out is True
    await sb.destroy(instance.sandbox_id)


@pytest.mark.asyncio
async def test_upload_download_file(tmp_path: Path) -> None:
    """上传 + 下载文件。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig())

    # 创建本地文件
    local = tmp_path / "upload.txt"
    local.write_text("test content")

    await sb.upload_file(instance.sandbox_id, local, "/remote.txt")
    download = tmp_path / "download.txt"
    await sb.download_file(instance.sandbox_id, "/remote.txt", download)
    assert download.read_text() == "test content"

    await sb.destroy(instance.sandbox_id)


@pytest.mark.asyncio
async def test_destroy_cleans_up() -> None:
    """销毁清理。"""
    sb = LocalSandbox()
    instance = await sb.create(SandboxConfig())
    sandbox_id = instance.sandbox_id
    await sb.destroy(sandbox_id)

    with pytest.raises(ValueError, match="unknown sandbox"):
        await sb.execute(sandbox_id, "echo test")


@pytest.mark.asyncio
async def test_unknown_sandbox_raises() -> None:
    """操作未知 sandbox 报错。"""
    sb = LocalSandbox()
    with pytest.raises(ValueError, match="unknown sandbox"):
        await sb.execute("nonexistent", "echo x")


def test_protocol_compliance() -> None:
    """Protocol 兼容。"""
    assert isinstance(LocalSandbox(), SandboxAdapter)


def test_sandbox_config_defaults() -> None:
    """SandboxConfig 默认值合理。"""
    c = SandboxConfig()
    assert c.isolate_network is True
    assert c.read_only_filesystem is True
    assert c.timeout_seconds == 30