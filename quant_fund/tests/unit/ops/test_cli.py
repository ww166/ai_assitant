"""CLI 测试."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

# 关键: 在干净目录运行 CLI 测试
TEST_DIR = Path("/tmp/qf_cli_test")


@pytest.fixture(autouse=True)
def isolated_dir(monkeypatch):
    """每个测试在独立的临时目录运行."""
    import shutil
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    # 清空 logs 子目录
    logs = TEST_DIR / "logs"
    if logs.exists():
        for f in logs.iterdir():
            f.unlink()
    else:
        logs.mkdir()
    # 切换工作目录
    monkeypatch.chdir(TEST_DIR)
    yield


def run_cli(*args: str) -> subprocess.CompletedProcess:
    """运行 CLI 命令, 捕获输出."""
    cmd = [sys.executable, "-m", "quant_fund.ops.cli", *args]
    return subprocess.run(
        cmd, capture_output=True, text=True, timeout=30,
        cwd=TEST_DIR,
    )


def test_status():
    r = run_cli("status")
    assert r.returncode == 0
    assert "Kill switch" in r.stdout
    assert "Paused" in r.stdout
    assert "黑名单" in r.stdout


def test_stop_and_resume():
    r = run_cli("stop", "--reason", "test")
    assert r.returncode == 0
    assert "系统已停机" in r.stdout

    r = run_cli("status")
    assert "ENGAGED" in r.stdout

    r = run_cli("kill-switch-disengage")
    assert r.returncode == 0
    assert "Kill switch 已解除" in r.stdout

    r = run_cli("status")
    assert "OK" in r.stdout


def test_pause_resume():
    r = run_cli("pause", "--reason", "test")
    assert r.returncode == 0
    assert "已暂停" in r.stdout

    r = run_cli("status")
    assert "Paused: True" in r.stdout

    r = run_cli("resume")
    assert r.returncode == 0
    assert "已恢复" in r.stdout

    r = run_cli("status")
    assert "Paused: False" in r.stdout


def test_blacklist_persistence():
    # 添加
    r = run_cli("blacklist", "add", "600000.SH", "--reason", "ST")
    assert r.returncode == 0
    assert "已加入黑名单" in r.stdout

    # 列表 - 应能看到
    r = run_cli("blacklist", "list")
    assert r.returncode == 0
    assert "600000.SH" in r.stdout
    assert "ST" in r.stdout

    # 新 CLI 调用, 黑名单应持久化
    r = run_cli("status")
    assert "黑名单: 1 项" in r.stdout

    # 临时黑名单
    r = run_cli("blacklist", "add", "000001.SZ", "--days", "30")
    assert r.returncode == 0
    assert "30 天后过期" in r.stdout

    r = run_cli("blacklist", "list")
    assert "000001.SZ" in r.stdout

    # 删除
    r = run_cli("blacklist", "remove", "600000.SH")
    assert r.returncode == 0
    assert "已从黑名单移除" in r.stdout

    r = run_cli("blacklist", "list")
    assert "600000.SH" not in r.stdout


def test_audit_log_created():
    run_cli("pause", "--reason", "audit test")
    run_cli("resume")
    audit_log = TEST_DIR / "logs" / "audit.log"
    assert audit_log.exists()
    content = audit_log.read_text()
    assert "PAUSE" in content
    assert "RESUME" in content


def test_emergency_kill_switch():
    r = run_cli("stop", "--reason", "emergency")
    assert r.returncode == 0
    # Kill switch 应被触发
    r = run_cli("status")
    assert "ENGAGED" in r.stdout
    # 解除
    r = run_cli("kill-switch-disengage")
    assert r.returncode == 0
    r = run_cli("status")
    assert "OK" in r.stdout
