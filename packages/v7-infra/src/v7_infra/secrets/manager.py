"""v7 Secret Manager + 环境变量后端。"""

from __future__ import annotations

import os
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SecretBackend(Protocol):
    """Secret 后端接口(env / KMS / Vault)。"""

    async def get(self, key: str) -> str | None:
        ...

    async def set(self, key: str, value: str) -> None:
        ...

    async def delete(self, key: str) -> bool:
        ...

    async def list_keys(self) -> list[str]:
        ...


class EnvSecretBackend(SecretBackend):
    """环境变量后端(简单,无加密)。"""

    async def get(self, key: str) -> str | None:
        return os.environ.get(key)

    async def set(self, key: str, value: str) -> None:
        os.environ[key] = value

    async def delete(self, key: str) -> bool:
        if key in os.environ:
            del os.environ[key]
            return True
        return False

    async def list_keys(self) -> list[str]:
        # 仅返回 V7_ 前缀的 secret
        return [k for k in os.environ if k.startswith("V7_SECRET_") or k.startswith("V7_")]


class SecretManager:
    """v7 Secret 统一访问入口。

    支持:
    - 多 backend 切换(env / KMS)
    - 内存缓存(可选)
    - 审计日志接口(预留)
    """

    def __init__(self, backend: SecretBackend) -> None:
        self._backend = backend
        self._cache: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        """获取 secret(优先缓存)。"""
        if key in self._cache:
            return self._cache[key]
        value = await self._backend.get(key)
        if value is not None:
            self._cache[key] = value
        return value

    async def set(self, key: str, value: str) -> None:
        """设置 secret(同时写缓存)。"""
        await self._backend.set(key, value)
        self._cache[key] = value

    async def delete(self, key: str) -> bool:
        """删除 secret。"""
        deleted = await self._backend.delete(key)
        self._cache.pop(key, None)
        return deleted

    async def clear_cache(self) -> None:
        """清空缓存(轮换密钥后使用)。"""
        self._cache.clear()

    async def list_keys(self) -> list[str]:
        """列出所有 secret keys。"""
        return await self._backend.list_keys()


__all__ = ["SecretManager", "SecretBackend", "EnvSecretBackend"]