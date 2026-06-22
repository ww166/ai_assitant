"""凭证加密存储 (实盘前必备).

实现:
- Fernet 对称加密 (cryptography 库)
- 密钥从环境变量 / 文件读取
- API key / 密码加密后存 JSON
- 不进 git (加进 .gitignore)

用法:
    from quant_fund.security.credentials import CredentialStore
    store = CredentialStore()  # 读 QUANT_FUND_KEY 环境变量
    store.set("broker_api_key", "secret123")
    store.set("broker_secret", "verysecret")
    store.save("config/credentials.json.enc")
    # 加载
    store2 = CredentialStore.load("config/credentials.json.enc")
    api_key = store2.get("broker_api_key")
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quant_fund.utils.logging import get_logger

logger = get_logger("security.credentials")


def _try_import_fernet() -> Any:
    try:
        from cryptography.fernet import Fernet
        return Fernet
    except ImportError:
        return None


@dataclass(slots=True)
class CredentialStore:
    credentials: dict[str, str] = field(default_factory=dict)
    _fernet: Any = None

    def __post_init__(self) -> None:
        Fernet = _try_import_fernet()
        if Fernet is None:
            self._fernet = None
            return
        key = os.environ.get("QUANT_FUND_KEY")
        if key:
            try:
                self._fernet = Fernet(key.encode("utf-8"))
            except Exception as e:
                logger.warning(f"invalid QUANT_FUND_KEY: {e}")
                self._fernet = None
        else:
            self._fernet = None

    def set(self, key: str, value: str) -> None:
        self.credentials[key] = value

    def get(self, key: str, default: str | None = None) -> str | None:
        return self.credentials.get(key, default)

    def has(self, key: str) -> bool:
        return key in self.credentials

    def remove(self, key: str) -> bool:
        return self.credentials.pop(key, None) is not None

    def save(self, path: Path | str) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if self._fernet is None:
            logger.warning("saving credentials in plaintext (no QUANT_FUND_KEY set)")
            data = json.dumps({"plaintext": True, "credentials": self.credentials})
        else:
            payload = json.dumps(self.credentials).encode("utf-8")
            encrypted = self._fernet.encrypt(payload)
            data = encrypted.decode("utf-8")
        tmp = p.with_suffix(p.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        tmp.replace(p)
        try:
            os.chmod(p, 0o600)
        except Exception:
            pass
        return p

    @classmethod
    def load(cls, path: Path | str) -> "CredentialStore":
        p = Path(path)
        store = cls()
        if not p.exists():
            return store
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = f.read()
            try:
                obj = json.loads(data)
                if isinstance(obj, dict) and obj.get("plaintext"):
                    store.credentials = obj.get("credentials", {})
                    return store
            except json.JSONDecodeError:
                pass
            if store._fernet is None:
                logger.error("cannot decrypt: no QUANT_FUND_KEY set")
                return store
            try:
                decrypted = store._fernet.decrypt(data.encode("utf-8"))
                store.credentials = json.loads(decrypted.decode("utf-8"))
            except Exception as e:
                logger.error(f"decrypt failed: {e}")
        except OSError as e:
            logger.warning(f"load credentials failed: {e}")
        return store

    def is_encrypted(self) -> bool:
        return self._fernet is not None

    def to_dict(self) -> dict[str, Any]:
        return {"keys": list(self.credentials.keys()),
                "encrypted": self.is_encrypted()}


def generate_key() -> str:
    Fernet = _try_import_fernet()
    if Fernet is None:
        raise RuntimeError(
            "cryptography not installed. pip install cryptography"
        )
    return Fernet.generate_key().decode("utf-8")
