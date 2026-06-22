"""凭证加密测试."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from quant_fund.security.credentials import (
    CredentialStore, generate_key,
)


class TestCredentialStore:
    def test_construction(self) -> None:
        s = CredentialStore()
        assert s.credentials == {}

    def test_set_get(self) -> None:
        s = CredentialStore()
        s.set("api_key", "secret123")
        assert s.get("api_key") == "secret123"
        assert s.get("missing") is None
        assert s.get("missing", "default") == "default"

    def test_has_remove(self) -> None:
        s = CredentialStore()
        s.set("x", "y")
        assert s.has("x")
        assert s.remove("x") is True
        assert s.has("x") is False
        assert s.remove("x") is False  # 第二次返回 False

    def test_save_load_plaintext(self, tmp_path: Path) -> None:
        """无 QUANT_FUND_KEY 时, 降级明文 (dev mode)."""
        s = CredentialStore()
        s.set("api", "abc")
        path = tmp_path / "creds.json"
        s.save(path)
        assert path.exists()
        s2 = CredentialStore.load(path)
        assert s2.get("api") == "abc"

    def test_save_load_encrypted(self, tmp_path: Path) -> None:
        """有 QUANT_FUND_KEY 时, 加密保存."""
        key = generate_key()
        os.environ["QUANT_FUND_KEY"] = key
        try:
            s = CredentialStore()
            s.set("broker_key", "secret123")
            s.set("broker_secret", "verysecret")
            path = tmp_path / "creds.enc"
            s.save(path)
            # 文件内容是加密的 (base64), 不应该看到明文
            raw = path.read_text()
            assert "secret123" not in raw
            assert "verysecret" not in raw
            assert s.is_encrypted() is True

            # 重新加载 (用同一个 key)
            s2 = CredentialStore.load(path)
            assert s2.get("broker_key") == "secret123"
            assert s2.get("broker_secret") == "verysecret"
        finally:
            del os.environ["QUANT_FUND_KEY"]

    def test_load_missing_returns_empty(self, tmp_path: Path) -> None:
        s = CredentialStore.load(tmp_path / "nonexistent.json")
        assert s.credentials == {}

    def test_file_permissions(self, tmp_path: Path) -> None:
        """保存后文件权限应该是 600."""
        s = CredentialStore()
        s.set("x", "y")
        path = tmp_path / "creds.json"
        s.save(path)
        if hasattr(os, "stat"):
            st = os.stat(path)
            # 检查 owner-only
            assert oct(st.st_mode & 0o777) == oct(0o600)


class TestGenerateKey:
    def test_generate(self) -> None:
        try:
            key = generate_key()
            assert isinstance(key, str)
            assert len(key) > 30  # Fernet key base64 长度
        except RuntimeError as e:
            if "cryptography" in str(e):
                pytest.skip("cryptography not installed")
            raise
