"""SecretManager + EnvSecretBackend 测试。"""

from __future__ import annotations

import pytest

from v7_infra.secrets import EnvSecretBackend, SecretManager


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch):
    """清理 V7_ 环境变量。"""
    for key in list(monkeypatch.getenv.__self__.environ if hasattr(monkeypatch.getenv, "__self__") else []):
        if key.startswith("V7_SECRET_"):
            monkeypatch.delenv(key, raising=False)
    yield monkeypatch


@pytest.mark.asyncio
async def test_env_get_set() -> None:
    """环境变量读写。"""
    backend = EnvSecretBackend()
    await backend.set("V7_SECRET_TEST", "value123")
    assert await backend.get("V7_SECRET_TEST") == "value123"
    assert await backend.delete("V7_SECRET_TEST") is True
    assert await backend.get("V7_SECRET_TEST") is None


@pytest.mark.asyncio
async def test_env_delete_missing() -> None:
    """删除不存在的键返回 False。"""
    backend = EnvSecretBackend()
    assert await backend.delete("V7_SECRET_NONEXISTENT") is False


@pytest.mark.asyncio
async def test_secret_manager_caching() -> None:
    """SecretManager 缓存。"""
    backend = EnvSecretBackend()
    mgr = SecretManager(backend)
    await backend.set("V7_SECRET_KEY", "secret_value")

    # 第一次:从 backend 获取
    assert await mgr.get("V7_SECRET_KEY") == "secret_value"
    # 第二次:从缓存
    assert await mgr.get("V7_SECRET_KEY") == "secret_value"


@pytest.mark.asyncio
async def test_secret_manager_clear_cache() -> None:
    """清空缓存。"""
    backend = EnvSecretBackend()
    mgr = SecretManager(backend)
    await backend.set("V7_SECRET_KEY2", "v1")
    assert await mgr.get("V7_SECRET_KEY2") == "v1"

    # 改变 backend 值,缓存仍命中
    await backend.set("V7_SECRET_KEY2", "v2")
    assert await mgr.get("V7_SECRET_KEY2") == "v1"  # 缓存

    await mgr.clear_cache()
    assert await mgr.get("V7_SECRET_KEY2") == "v2"  # 重新获取


@pytest.mark.asyncio
async def test_secret_manager_set_writes_cache() -> None:
    """set 时同步写缓存。"""
    backend = EnvSecretBackend()
    mgr = SecretManager(backend)
    await mgr.set("V7_SECRET_NEW", "new_value")
    assert await mgr.get("V7_SECRET_NEW") == "new_value"


@pytest.mark.asyncio
async def test_secret_manager_delete_clears_cache() -> None:
    """delete 同步清缓存。"""
    backend = EnvSecretBackend()
    mgr = SecretManager(backend)
    await backend.set("V7_SECRET_DEL", "value")
    await mgr.get("V7_SECRET_DEL")  # 缓存
    assert await mgr.delete("V7_SECRET_DEL") is True
    # 缓存已清
    await backend.set("V7_SECRET_DEL", "new_value")
    assert await mgr.get("V7_SECRET_DEL") == "new_value"