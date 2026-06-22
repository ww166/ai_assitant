"""多渠道告警 (Console, 文件, 可扩展 Telegram/Webhook).

告警严重度: INFO / WARNING / CRITICAL / EMERGENCY
"""

from __future__ import annotations

import json
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from loguru import logger


class AlertSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    EMERGENCY = "EMERGENCY"


@dataclass(slots=True)
class Alert:
    """告警记录."""

    timestamp: datetime
    severity: AlertSeverity
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    channels: list[str] = field(default_factory=list)
    delivered: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "code": self.code,
            "message": self.message,
            "details": self.details,
            "channels": self.channels,
            "delivered": self.delivered,
        }


class Alerter:
    """多渠道告警.

    Channels: console (always), file (always), webhook (optional),
    telegram (optional).
    """

    def __init__(self, log_path: Path | str = "logs/alerts.log",
                 webhook_url: str = "",
                 min_severity_file: AlertSeverity = AlertSeverity.INFO,
                 min_severity_console: AlertSeverity = AlertSeverity.WARNING,
                 max_history: int = 1000) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.webhook_url = webhook_url
        self.min_severity_file = min_severity_file
        self.min_severity_console = min_severity_console
        self._lock = threading.RLock()
        self._history: deque[Alert] = deque(maxlen=max_history)
        self._handlers: list[Callable[[Alert], None]] = []
        self._level_order = {
            AlertSeverity.INFO: 0,
            AlertSeverity.WARNING: 1,
            AlertSeverity.CRITICAL: 2,
            AlertSeverity.EMERGENCY: 3,
        }

    def add_handler(self, handler: Callable[[Alert], None]) -> None:
        """添加自定义告警处理函数 (e.g. Telegram 推送)."""
        with self._lock:
            self._handlers.append(handler)

    def alert(self, severity: AlertSeverity, code: str, message: str,
              details: dict[str, Any] | None = None) -> Alert:
        """发送一条告警."""
        a = Alert(
            timestamp=datetime.now(),
            severity=severity, code=code, message=message,
            details=details or {},
        )
        with self._lock:
            self._history.append(a)
        # 触发各渠道
        self._deliver(a)
        return a

    def _deliver(self, alert: Alert) -> None:
        """分发告警到各渠道."""
        if self._level_order[alert.severity] >= self._level_order[self.min_severity_console]:
            self._to_console(alert)
        if self._level_order[alert.severity] >= self._level_order[self.min_severity_file]:
            self._to_file(alert)
        if self.webhook_url and self._level_order[alert.severity] >= self._level_order[AlertSeverity.WARNING]:
            alert.channels.append("webhook")
            self._to_webhook(alert)
        # 自定义 handler
        for h in self._handlers:
            try:
                h(alert)
            except Exception as e:
                logger.debug(f"alerter handler error: {e}")
        alert.delivered = True

    def _to_console(self, alert: Alert) -> None:
        alert.channels.append("console")
        prefix = f"[{alert.severity.value}] {alert.code}"
        if alert.severity == AlertSeverity.EMERGENCY:
            logger.critical(f"{prefix}: {alert.message} | {alert.details}")
        elif alert.severity == AlertSeverity.CRITICAL:
            logger.error(f"{prefix}: {alert.message} | {alert.details}")
        elif alert.severity == AlertSeverity.WARNING:
            logger.warning(f"{prefix}: {alert.message} | {alert.details}")
        else:
            logger.info(f"{prefix}: {alert.message} | {alert.details}")

    def _to_file(self, alert: Alert) -> None:
        alert.channels.append("file")
        try:
            with self.log_path.open("a") as f:
                f.write(json.dumps(alert.to_dict(), ensure_ascii=False) + "\n")
        except Exception as e:
            logger.debug(f"alert file write failed: {e}")

    def _to_webhook(self, alert: Alert) -> None:
        """Webhook 推送 (POST JSON)."""
        try:
            import httpx
            httpx.post(self.webhook_url, json=alert.to_dict(), timeout=5.0)
        except Exception as e:
            logger.debug(f"alert webhook failed: {e}")

    def history(self, since: datetime | None = None,
                min_severity: AlertSeverity | None = None
                ) -> list[Alert]:
        with self._lock:
            result = []
            for a in self._history:
                if since and a.timestamp < since:
                    continue
                if min_severity and (self._level_order[a.severity]
                                       < self._level_order[min_severity]):
                    continue
                result.append(a)
            return result


# 预设告警快捷方法
def info(alerter: Alerter, code: str, message: str, **details: Any) -> Alert:
    return alerter.alert(AlertSeverity.INFO, code, message, details)


def warning(alerter: Alerter, code: str, message: str, **details: Any) -> Alert:
    return alerter.alert(AlertSeverity.WARNING, code, message, details)


def critical(alerter: Alerter, code: str, message: str, **details: Any) -> Alert:
    return alerter.alert(AlertSeverity.CRITICAL, code, message, details)


def emergency(alerter: Alerter, code: str, message: str, **details: Any) -> Alert:
    return alerter.alert(AlertSeverity.EMERGENCY, code, message, details)
