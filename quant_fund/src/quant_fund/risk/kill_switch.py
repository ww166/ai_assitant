"""Kill switch: emergency disengage trading when risk breach is severe.

When the kill switch is engaged, all new orders are rejected until
manually reset. Triggered by:
- Drawdown exceeding kill_switch_drawdown_pct
- Multiple consecutive risk violations
- External manual trigger
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from loguru import logger

from quant_fund.core.exceptions import KillSwitchTriggered


class KillReason(StrEnum):
    DRAWDOWN = "DRAWDOWN"
    CORRELATION = "CORRELATION"
    CONSECUTIVE_VIOLATIONS = "CONSECUTIVE_VIOLATIONS"
    MANUAL = "MANUAL"
    DAILY_LOSS = "DAILY_LOSS"
    DATA_ERROR = "DATA_ERROR"
    SYSTEM_ERROR = "SYSTEM_ERROR"


@dataclass
class KillSwitch:
    """Manages a single kill switch state."""

    enabled: bool = True
    drawdown_threshold: float = 0.20
    consecutive_violations_threshold: int = 5
    is_engaged: bool = False
    reason: KillReason | None = None
    message: str = ""
    engaged_at: datetime | None = None
    _consecutive_violations: int = 0
    _history: list[dict[str, Any]] = field(default_factory=list)

    def check_and_maybe_engage(self, current_drawdown: float,
                                daily_loss_pct: float = 0.0) -> bool:
        """Check if any condition triggers the kill switch. Returns True if engaged."""
        if not self.enabled or self.is_engaged:
            return self.is_engaged
        if current_drawdown >= self.drawdown_threshold:
            self.engage(KillReason.DRAWDOWN,
                        f"drawdown {current_drawdown:.1%} >= {self.drawdown_threshold:.0%}")
            return True
        if daily_loss_pct <= -0.10:  # -10% daily = kill
            self.engage(KillReason.DAILY_LOSS,
                        f"daily loss {daily_loss_pct:.1%}")
            return True
        return False

    def engage(self, reason: KillReason, message: str = "") -> None:
        """Engage the kill switch."""
        if self.is_engaged:
            return
        self.is_engaged = True
        self.reason = reason
        self.message = message or reason.value
        self.engaged_at = datetime.now()
        self._history.append({
            "action": "engage", "reason": reason.value,
            "message": message, "at": self.engaged_at,
        })
        logger.critical(f"KILL SWITCH ENGAGED: {reason.value} - {message}")

    def disengage(self) -> None:
        """Manually reset the kill switch."""
        if not self.is_engaged:
            return
        self._history.append({
            "action": "disengage", "reason": self.reason.value if self.reason else "",
            "at": datetime.now(),
        })
        self.is_engaged = False
        self.reason = None
        self.message = ""
        self.engaged_at = None
        self._consecutive_violations = 0
        logger.info("kill switch disengaged")

    def record_violation(self) -> None:
        """Record a risk violation; engage if threshold exceeded."""
        if not self.enabled or self.is_engaged:
            return
        self._consecutive_violations += 1
        if self._consecutive_violations >= self.consecutive_violations_threshold:
            self.engage(
                KillReason.CONSECUTIVE_VIOLATIONS,
                f"{self._consecutive_violations} consecutive violations",
            )

    def record_compliance(self) -> None:
        """Record a passing check; reset violation counter."""
        self._consecutive_violations = 0

    def assert_not_engaged(self) -> None:
        """Raise if engaged."""
        if self.is_engaged:
            raise KillSwitchTriggered(
                f"kill switch engaged: {self.reason} - {self.message}"
            )

    def history(self) -> list[dict[str, Any]]:
        return list(self._history)

    def save(self, path) -> None:
        """持久化到 JSON 文件."""
        from pathlib import Path as P
        import json
        p = P(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w") as f:
            json.dump({
                "is_engaged": self.is_engaged,
                "reason": self.reason.value if self.reason else None,
                "message": self.message,
                "engaged_at": self.engaged_at.isoformat() if self.engaged_at else None,
            }, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path) -> "KillSwitch":
        """从 JSON 文件加载."""
        from pathlib import Path as P
        import json
        p = P(path)
        ks = cls()
        if p.exists():
            try:
                with p.open() as f:
                    data = json.load(f)
                if data.get("is_engaged"):
                    from datetime import datetime
                    from quant_fund.risk.kill_switch import KillReason
                    engaged_at = None
                    if data.get("engaged_at"):
                        try:
                            engaged_at = datetime.fromisoformat(data["engaged_at"])
                        except (ValueError, TypeError):
                            pass
                    ks.is_engaged = True
                    ks.reason = KillReason(data["reason"]) if data.get("reason") else None
                    ks.message = data.get("message", "")
                    ks.engaged_at = engaged_at
            except Exception:
                pass
        return ks
