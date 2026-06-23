"""v7 Security(IAM + Secret + Audit + RateLimit)。"""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Credentials:
    """认证凭证。"""

    method: str  # api_key | jwt | oauth2
    api_key: str | None = None
    api_key_id: str | None = None
    user_id: str | None = None
    token: str | None = None


@dataclass
class AuthResult:
    """认证结果。"""

    success: bool
    user_id: str | None = None
    permissions: list[str] = field(default_factory=list)
    reason: str = ""


class IAMManager:
    """v7 IAM Manager(简化:API Key + RBAC + ABAC)。"""

    PERMISSIONS: dict[str, list[str]] = {
        "admin": ["*"],
        "developer": [
            "agent.create",
            "agent.execute",
            "tool.invoke",
            "file.read",
            "file.write",
        ],
        "viewer": ["agent.read", "session.read", "memory.read"],
        "service": ["session.create", "session.execute"],
    }

    def __init__(self) -> None:
        self._api_key_hashes: dict[str, str] = {}

    def register_api_key(self, api_key_id: str, api_key: str) -> None:
        """注册 API Key(存储 hash,绝不存明文)。"""
        self._api_key_hashes[api_key_id] = hashlib.sha256(api_key.encode()).hexdigest()

    def authenticate(self, credentials: Credentials) -> AuthResult:
        """API Key 认证(常量时间比较)。"""
        if credentials.method != "api_key":
            return AuthResult(success=False, reason=f"unsupported method: {credentials.method}")
        if not credentials.api_key or not credentials.api_key_id:
            return AuthResult(success=False, reason="missing api_key or api_key_id")
        stored = self._api_key_hashes.get(credentials.api_key_id)
        if stored is None:
            return AuthResult(success=False, reason="api_key not found")
        computed = hashlib.sha256(credentials.api_key.encode()).hexdigest()
        if not hmac.compare_digest(stored, computed):
            return AuthResult(success=False, reason="invalid api_key")
        return AuthResult(
            success=True,
            user_id=credentials.user_id,
            permissions=self.PERMISSIONS.get("developer", []),  # 简化
        )

    def check_permission(
        self,
        permissions: list[str],
        required: str,
    ) -> bool:
        """RBAC 权限检查。"""
        if "*" in permissions:
            return True
        return required in permissions


@dataclass
class AuditLog:
    """v7 审计日志条目。"""

    id: str
    timestamp: datetime
    actor: str
    action: str
    target_type: str
    target_id: str
    result: str  # success | failure | denied
    details: dict[str, Any] = field(default_factory=dict)


class AuditLogger:
    """v7 审计日志(append-only)。"""

    def __init__(self) -> None:
        self._logs: list[AuditLog] = []

    def log(
        self,
        actor: str,
        action: str,
        target_type: str,
        target_id: str,
        result: str,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        """记录审计事件。"""
        from v7_shared.ids import generate_id

        entry = AuditLog(
            id=generate_id("audit"),
            timestamp=datetime.utcnow(),
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            result=result,
            details=details or {},
        )
        self._logs.append(entry)
        return entry

    def query(
        self,
        *,
        actor: str | None = None,
        action: str | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """查询日志。"""
        result = self._logs
        if actor:
            result = [log for log in result if log.actor == actor]
        if action:
            result = [log for log in result if log.action == action]
        return result[-limit:]


@dataclass
class RateLimiter:
    """v7 Rate Limiter(令牌桶)。"""

    rate_per_second: float
    burst: int

    def __post_init__(self) -> None:
        self._tokens = float(self.burst)
        self._last_refill = time.monotonic()

    def acquire(self) -> bool:
        """获取一个令牌(无令牌返回 False)。"""
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate_per_second)
        self._last_refill = now

        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False


__all__ = [
    "Credentials",
    "AuthResult",
    "IAMManager",
    "AuditLog",
    "AuditLogger",
    "RateLimiter",
]