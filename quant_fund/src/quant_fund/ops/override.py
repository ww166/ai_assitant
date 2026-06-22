"""人工干预 (CLI + 程序化接口).

提供紧急操作: 停机 / 暂停 / 清仓 / 撤单 / 黑名单.
所有操作有审计日志.

CLI 用法:
    python -m quant_fund.ops.override stop
    python -m quant_fund.ops.override pause
    python -m quant_fund.ops.override resume
    python -m quant_fund.ops.override cancel-all
    python -m quant_fund.ops.override flatten
    python -m quant_fund.ops.override flatten --symbol 600000.SH
    python -m quant_fund.ops.override blacklist add 600000.SH --reason "ST"
    python -m quant_fund.ops.override blacklist list
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from loguru import logger

from quant_fund.ops.alerter import Alerter, AlertSeverity, emergency
from quant_fund.risk.kill_switch import KillReason, KillSwitch
from quant_fund.utils.logging import get_logger

trader_log = get_logger("override")


class OverrideAction(StrEnum):
    STOP = "STOP"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    CANCEL_ALL = "CANCEL_ALL"
    FLATTEN = "FLATTEN"
    FLATTEN_SYMBOL = "FLATTEN_SYMBOL"
    BLACKLIST_ADD = "BLACKLIST_ADD"
    BLACKLIST_REMOVE = "BLACKLIST_REMOVE"
    BLACKLIST_LIST = "BLACKLIST_LIST"
    KILL_SWITCH_DISENGAGE = "KILL_SWITCH_DISENGAGE"


@dataclass(slots=True)
class AuditEntry:
    """审计日志条目."""

    timestamp: datetime
    action: OverrideAction
    actor: str
    params: dict[str, Any]
    result: str  # "OK" | "REJECTED" | "ERROR"
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value, "actor": self.actor,
            "params": self.params, "result": self.result,
            "message": self.message,
        }


@dataclass(slots=True)
class Blacklist:
    """股票黑名单 (人工/系统维护).

    黑名单内的股票永不出现在 target 中.
    """

    entries: dict[str, dict[str, Any]] = field(default_factory=dict)
    _lock: threading.RLock = field(default_factory=threading.RLock, init=False)

    def add(self, symbol: str, reason: str = "",
            until: datetime | None = None,
            added_by: str = "manual") -> None:
        with self._lock:
            self.entries[symbol] = {
                "reason": reason, "added_by": added_by,
                "added_at": datetime.now().isoformat(),
                "until": until.isoformat() if until else None,
            }
            trader_log.warning(f"BLACKLIST ADD: {symbol} - {reason}")

    def remove(self, symbol: str) -> bool:
        with self._lock:
            if symbol in self.entries:
                del self.entries[symbol]
                trader_log.info(f"BLACKLIST REMOVE: {symbol}")
                return True
            return False

    def contains(self, symbol: str) -> bool:
        with self._lock:
            if symbol not in self.entries:
                return False
            entry = self.entries[symbol]
            until = entry.get("until")
            if until:
                try:
                    if datetime.fromisoformat(until) < datetime.now():
                        # 已过期, 自动移除
                        del self.entries[symbol]
                        return False
                except (ValueError, TypeError):
                    pass
            return True

    def list_all(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return dict(self.entries)

    def save(self, path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with p.open("w") as f:
                json.dump(self.entries, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path) -> "Blacklist":
        p = Path(path)
        bl = cls()
        if p.exists():
            with p.open() as f:
                data = json.load(f)
            with bl._lock:
                bl.entries.update(data)
        return bl


class OverrideController:
    """人工干预控制器 (CLI 背后的程序化接口)."""

    def __init__(self, kill_switch: KillSwitch,
                 blacklist: Blacklist | None = None,
                 alerter: Alerter | None = None,
                 audit_log_path: Path | str = "logs/audit.log",
                 actor: str = "manual", state_path: str | None = None) -> None:
        self.kill_switch = kill_switch
        self.blacklist = blacklist or Blacklist()
        self.alerter = alerter
        self.actor = actor
        self.audit_log_path = Path(audit_log_path)
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path = Path(state_path) if state_path else None
        self._lock = threading.RLock()
        self._paused = False
        self._on_flatten: Callable[[str | None], None] | None = None
        self._on_cancel_all: Callable[[], None] | None = None
        # 加载持久化状态
        if self.state_path:
            self._load_state()

    def _save_state(self) -> None:
        """保存 pause 状态."""
        if not self.state_path:
            return
        try:
            with self._lock:
                self.state_path.parent.mkdir(parents=True, exist_ok=True)
                with self.state_path.open("w") as f:
                    json.dump({"paused": self._paused}, f)
        except Exception:
            pass

    def _load_state(self) -> None:
        """加载 pause 状态."""
        if not self.state_path or not self.state_path.exists():
            return
        try:
            with self.state_path.open() as f:
                data = json.load(f)
            with self._lock:
                self._paused = data.get("paused", False)
        except Exception:
            pass

    def register_handlers(self, on_flatten: Callable[[str | None], None],
                           on_cancel_all: Callable[[], None]) -> None:
        """注册实际执行清仓/撤单的处理函数."""
        self._on_flatten = on_flatten
        self._on_cancel_all = on_cancel_all

    def _audit(self, action: OverrideAction, params: dict[str, Any],
               result: str, message: str = "") -> None:
        entry = AuditEntry(
            timestamp=datetime.now(), action=action, actor=self.actor,
            params=params, result=result, message=message,
        )
        try:
            with self.audit_log_path.open("a") as f:
                f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")
        except Exception as e:
            trader_log.debug(f"audit write failed: {e}")
        if self.alerter:
            sev = AlertSeverity.EMERGENCY if result != "OK" else AlertSeverity.INFO
            try:
                self.alerter.alert(sev, action.value, message or action.value,
                                    {"params": params, "result": result})
            except Exception:
                pass

    def stop(self, reason: str = "manual") -> bool:
        """紧急停机."""
        with self._lock:
            self.kill_switch.engage(KillReason.MANUAL, reason or "user stop")
            self._paused = True
            self._audit(OverrideAction.STOP, {"reason": reason}, "OK",
                        f"stopped by {self.actor}")
            if self.alerter:
                emergency(self.alerter, "OVERRIDE_STOP",
                          f"system stopped by {self.actor}: {reason}")
            try:
                self.kill_switch.save("logs/kill_switch.json")
            except Exception:
                pass
            return True

    def pause(self, reason: str = "manual") -> bool:
        with self._lock:
            self._paused = True
            self._audit(OverrideAction.PAUSE, {"reason": reason}, "OK",
                        f"paused by {self.actor}")
            self._save_state()
            try:
                self.kill_switch.save("logs/kill_switch.json")
            except Exception:
                pass
            return True

    def resume(self) -> bool:
        with self._lock:
            self._paused = False
            self._audit(OverrideAction.RESUME, {}, "OK",
                        f"resumed by {self.actor}")
            self._save_state()
            try:
                self.kill_switch.save("logs/kill_switch.json")
            except Exception:
                pass
            return True

    def is_paused(self) -> bool:
        return self._paused

    def cancel_all(self) -> int:
        """撤销所有未成交订单."""
        n = 0
        if self._on_cancel_all:
            try:
                n = int(self._on_cancel_all() or 0)
            except Exception as e:
                self._audit(OverrideAction.CANCEL_ALL, {}, "ERROR",
                            f"error: {e}")
                return 0
        self._audit(OverrideAction.CANCEL_ALL, {}, "OK",
                    f"cancelled {n} orders by {self.actor}")
        if self.alerter:
            self.alerter.alert(AlertSeverity.WARNING, "CANCEL_ALL",
                                f"cancelled {n} orders")
        return n

    def flatten(self, symbol: str | None = None) -> int:
        """清仓 (可指定单只)."""
        n = 0
        if self._on_flatten:
            try:
                n = int(self._on_flatten(symbol) or 0)
            except Exception as e:
                self._audit(OverrideAction.FATTEN if False else OverrideAction.FLATTEN,
                            {"symbol": symbol}, "ERROR", f"error: {e}")
                return 0
        action = OverrideAction.FLATTEN_SYMBOL if symbol else OverrideAction.FLATTEN
        self._audit(action, {"symbol": symbol}, "OK",
                    f"flattened {n} positions by {self.actor}")
        if self.alerter:
            sev = AlertSeverity.EMERGENCY if n > 0 else AlertSeverity.WARNING
            self.alerter.alert(sev, "FLATTEN",
                                f"flattened {n} positions ({symbol or 'ALL'})")
        return n

    def blacklist_add(self, symbol: str, reason: str = "",
                        until: datetime | None = None) -> None:
        self.blacklist.add(symbol, reason=reason, until=until,
                            added_by=self.actor)
        self._audit(OverrideAction.BLACKLIST_ADD,
                    {"symbol": symbol, "reason": reason}, "OK")

    def blacklist_remove(self, symbol: str) -> bool:
        ok = self.blacklist.remove(symbol)
        self._audit(OverrideAction.BLACKLIST_REMOVE, {"symbol": symbol},
                    "OK" if ok else "REJECTED")
        return ok

    def blacklist_list(self) -> dict[str, dict[str, Any]]:
        return self.blacklist.list_all()

    def kill_switch_disengage(self) -> bool:
        with self._lock:
            self.kill_switch.disengage()
            self._paused = False
            self._audit(OverrideAction.KILL_SWITCH_DISENGAGE, {}, "OK")
            try:
                self.kill_switch.save("logs/kill_switch.json")
            except Exception:
                pass
            return True
