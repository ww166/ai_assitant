"""健康监控 + 恢复.

工业级生产部署需要:
- 数据源心跳 (akshare 失败率)
- 策略运行状态 (是否在跑)
- broker 联通性
- 状态文件完整性
- 自动恢复 (重新加载 / 重启)
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from quant_fund.utils.logging import get_logger

logger = get_logger("health")


class HealthStatus(str, Enum):
    OK = "OK"
    WARN = "WARN"
    ERROR = "ERROR"
    OFFLINE = "OFFLINE"


@dataclass(slots=True)
class HealthCheck:
    """单个健康检查项."""

    name: str
    status: HealthStatus
    latency_ms: float = 0.0
    message: str = ""
    last_ok: datetime | None = None
    last_check: datetime = field(default_factory=datetime.now)
    n_consecutive_failures: int = 0
    n_total_failures: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name, "status": self.status.value,
            "latency_ms": self.latency_ms, "message": self.message,
            "last_ok": self.last_ok.isoformat() if self.last_ok else None,
            "last_check": self.last_check.isoformat(),
            "n_consecutive_failures": self.n_consecutive_failures,
            "n_total_failures": self.n_total_failures,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class ComponentHealth:
    """组件健康汇总."""

    component: str
    overall: HealthStatus
    checks: list[HealthCheck] = field(default_factory=list)
    last_check: datetime = field(default_factory=datetime.now)

    @property
    def is_healthy(self) -> bool:
        return self.overall == HealthStatus.OK

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": self.component,
            "overall": self.overall.value,
            "is_healthy": self.is_healthy,
            "n_checks": len(self.checks),
            "n_errors": sum(1 for c in self.checks
                            if c.status == HealthStatus.ERROR),
            "n_warns": sum(1 for c in self.checks
                           if c.status == HealthStatus.WARN),
            "checks": [c.to_dict() for c in self.checks],
            "last_check": self.last_check.isoformat(),
        }


# ---------------- Health checks ----------------

def check_akshare(timeout: float = 5.0) -> HealthCheck:
    """检查 akshare 是否能联通."""
    start = time.time()
    try:
        import akshare as ak
        # 拉一个轻量接口
        df = ak.stock_zh_a_spot_em() if False else ak.tool_trade_date_hist_sina()
        latency = (time.time() - start) * 1000
        if df is None or df.empty:
            return HealthCheck(
                name="akshare", status=HealthStatus.WARN,
                latency_ms=latency, message="empty response",
            )
        return HealthCheck(
            name="akshare", status=HealthStatus.OK,
            latency_ms=latency, message=f"{len(df)} rows",
            last_ok=datetime.now(),
        )
    except Exception as e:
        latency = (time.time() - start) * 1000
        return HealthCheck(
            name="akshare", status=HealthStatus.OFFLINE,
            latency_ms=latency, message=str(e)[:200],
        )


def check_state_file(path: Path | str = "logs/orchestrator_state.json"
                     ) -> HealthCheck:
    """检查状态文件是否可读 + 格式正确."""
    start = time.time()
    p = Path(path)
    try:
        if not p.exists():
            return HealthCheck(
                name="state_file", status=HealthStatus.WARN,
                message=f"file not found: {p}",
            )
        with p.open("r") as f:
            data = json.load(f)
        latency = (time.time() - start) * 1000
        # sanity check
        if "schema_version" not in data:
            return HealthCheck(
                name="state_file", status=HealthStatus.WARN,
                latency_ms=latency,
                message="missing schema_version",
            )
        return HealthCheck(
            name="state_file", status=HealthStatus.OK,
            latency_ms=latency,
            message=f"v{data.get('schema_version', '?')}, "
                    f"{data.get('total_runs', 0)} runs",
            last_ok=datetime.now(),
        )
    except json.JSONDecodeError as e:
        latency = (time.time() - start) * 1000
        return HealthCheck(
            name="state_file", status=HealthStatus.ERROR,
            latency_ms=latency, message=f"corrupted: {e}",
        )
    except Exception as e:
        latency = (time.time() - start) * 1000
        return HealthCheck(
            name="state_file", status=HealthStatus.ERROR,
            latency_ms=latency, message=str(e)[:200],
        )


def check_kill_switch(path: Path | str = "logs/kill_switch.json"
                       ) -> HealthCheck:
    """检查 kill switch 状态."""
    start = time.time()
    p = Path(path)
    try:
        if p.exists():
            with p.open() as f:
                ks = json.load(f)
            latency = (time.time() - start) * 1000
            if ks.get("is_engaged"):
                return HealthCheck(
                    name="kill_switch", status=HealthStatus.WARN,
                    latency_ms=latency,
                    message=f"ENGAGED: {ks.get('reason', '?')}",
                )
            return HealthCheck(
                name="kill_switch", status=HealthStatus.OK,
                latency_ms=latency, message="OK",
                last_ok=datetime.now(),
            )
        # file doesn't exist = OK (default not engaged)
        return HealthCheck(
            name="kill_switch", status=HealthStatus.OK,
            message="default (not engaged)",
            last_ok=datetime.now(),
        )
    except Exception as e:
        latency = (time.time() - start) * 1000
        return HealthCheck(
            name="kill_switch", status=HealthStatus.ERROR,
            latency_ms=latency, message=str(e)[:200],
        )


def check_disk_space(path: Path | str = "logs", min_free_mb: float = 100
                      ) -> HealthCheck:
    """检查日志目录磁盘空间."""
    start = time.time()
    try:
        import shutil
        usage = shutil.disk_usage(str(path))
        free_mb = usage.free / (1024 * 1024)
        latency = (time.time() - start) * 1000
        if free_mb < min_free_mb:
            return HealthCheck(
                name="disk_space", status=HealthStatus.ERROR,
                latency_ms=latency,
                message=f"only {free_mb:.0f}MB free (< {min_free_mb}MB)",
            )
        if free_mb < min_free_mb * 5:
            return HealthCheck(
                name="disk_space", status=HealthStatus.WARN,
                latency_ms=latency,
                message=f"{free_mb:.0f}MB free",
            )
        return HealthCheck(
            name="disk_space", status=HealthStatus.OK,
            latency_ms=latency,
            message=f"{free_mb:.0f}MB free",
            last_ok=datetime.now(),
        )
    except Exception as e:
        latency = (time.time() - start) * 1000
        return HealthCheck(
            name="disk_space", status=HealthStatus.ERROR,
            latency_ms=latency, message=str(e)[:200],
        )


def check_orchestrator_freshness(max_age_hours: float = 36
                                  ) -> HealthCheck:
    """检查 orchestrator 是否最近运行过.

    默认: 36 小时内必须至少跑一次 (周末 + 节假日 buffer).
    """
    from quant_fund.orchestrator.state import OrchestratorState
    s = OrchestratorState.load()
    if not s.last_run_date:
        return HealthCheck(
            name="orchestrator_fresh", status=HealthStatus.WARN,
            message="never run",
        )
    try:
        last = datetime.fromisoformat(s.last_run_at)
        age = (datetime.now() - last).total_seconds() / 3600
        if age > max_age_hours:
            return HealthCheck(
                name="orchestrator_fresh", status=HealthStatus.WARN,
                message=f"last run {age:.1f}h ago (>{max_age_hours}h)",
            )
        return HealthCheck(
            name="orchestrator_fresh", status=HealthStatus.OK,
            message=f"last run {age:.1f}h ago",
            last_ok=datetime.now(),
        )
    except Exception as e:
        return HealthCheck(
            name="orchestrator_fresh", status=HealthStatus.ERROR,
            message=str(e)[:200],
        )


# ---------------- HealthMonitor ----------------

DEFAULT_CHECKS: dict[str, Callable[[], HealthCheck]] = {
    "akshare": check_akshare,
    "state_file": check_state_file,
    "kill_switch": check_kill_switch,
    "disk_space": check_disk_space,
    "orchestrator_fresh": check_orchestrator_freshness,
}


class HealthMonitor:
    """系统健康监控.

    - 定期运行所有 check
    - 跟踪连续失败次数
    - 触发 alert (ERROR 状态时)
    - 持久化最近 N 次结果
    """

    def __init__(self, checks: dict[str, Callable[[], HealthCheck]] | None = None,
                 alert_threshold_failures: int = 3) -> None:
        self._check_fns = checks or dict(DEFAULT_CHECKS)
        self.alert_threshold_failures = alert_threshold_failures
        self._history: dict[str, list[HealthCheck]] = {}
        self._last_results: dict[str, HealthCheck] = {}

    def run(self, name: str | None = None) -> dict[str, HealthCheck]:
        """运行单个或所有 check. 返回 {name: HealthCheck}."""
        if name:
            fns = {name: self._check_fns[name]} if name in self._check_fns else {}
        else:
            fns = self._check_fns
        results: dict[str, HealthCheck] = {}
        for n, fn in fns.items():
            try:
                ck = fn()
            except Exception as e:
                ck = HealthCheck(
                    name=n, status=HealthStatus.ERROR,
                    message=f"check itself failed: {e}",
                )
            # 跟踪连续失败
            prev = self._last_results.get(n)
            if ck.status in (HealthStatus.OK, HealthStatus.WARN):
                ck.n_consecutive_failures = 0
            else:
                if prev:
                    ck.n_consecutive_failures = prev.n_consecutive_failures + 1
                else:
                    ck.n_consecutive_failures = 1
                if prev:
                    ck.n_total_failures = prev.n_total_failures + 1
                else:
                    ck.n_total_failures = 1
            self._last_results[n] = ck
            self._history.setdefault(n, []).append(ck)
            # cap
            if len(self._history[n]) > 100:
                self._history[n] = self._history[n][-100:]
            results[n] = ck
            logger.debug(f"health check {n}: {ck.status.value} "
                          f"({ck.latency_ms:.0f}ms) {ck.message}")
        return results

    def summary(self) -> dict[str, ComponentHealth]:
        """返回所有组件的 health 汇总."""
        out: dict[str, ComponentHealth] = {}
        # 按 component 分组 (这里简单把每个 check 当一个 component)
        for n, ck in self._last_results.items():
            comp = ck.metadata.get("component", n)
            if comp not in out:
                out[comp] = ComponentHealth(
                    component=comp, overall=ck.status, checks=[ck],
                )
            else:
                out[comp].checks.append(ck)
                # worst-of
                if _status_rank(ck.status) > _status_rank(out[comp].overall):
                    out[comp].overall = ck.status
        return out

    def overall_status(self) -> HealthStatus:
        """整体健康状态 (worst-of)."""
        if not self._last_results:
            return HealthStatus.WARN
        worst = HealthStatus.OK
        for ck in self._last_results.values():
            if _status_rank(ck.status) > _status_rank(worst):
                worst = ck.status
        return worst

    def should_alert(self) -> list[HealthCheck]:
        """返回应该发 alert 的 check (连续失败 >= threshold)."""
        return [ck for ck in self._last_results.values()
                if ck.n_consecutive_failures >= self.alert_threshold_failures]


def _status_rank(s: HealthStatus) -> int:
    return {
        HealthStatus.OK: 0,
        HealthStatus.WARN: 1,
        HealthStatus.ERROR: 2,
        HealthStatus.OFFLINE: 3,
    }[s]


# ---------------- Recovery ----------------

@dataclass(slots=True)
class RecoveryAction:
    """恢复动作."""

    name: str
    action: Callable[[], bool]  # 返回 True=成功
    cooldown_seconds: float = 60.0
    last_run: datetime | None = None
    n_success: int = 0
    n_fail: int = 0

    def can_run(self) -> bool:
        if self.last_run is None:
            return True
        elapsed = (datetime.now() - self.last_run).total_seconds()
        return elapsed >= self.cooldown_seconds

    def run_with_tracking(self) -> bool:
        if not self.can_run():
            return False
        try:
            ok = bool(self.action() or False)
        except Exception as e:
            logger.error(f"recovery {self.name} failed: {e}")
            ok = False
        self.last_run = datetime.now()
        if ok:
            self.n_success += 1
        else:
            self.n_fail += 1
        return ok


class RecoveryManager:
    """自动恢复管理.

    注册 recovery actions, 按需触发 (手动 / 周期 / on alert).
    """

    def __init__(self) -> None:
        self._actions: dict[str, RecoveryAction] = {}

    def register(self, action: RecoveryAction) -> None:
        self._actions[action.name] = action

    def run(self, name: str) -> bool:
        if name not in self._actions:
            raise KeyError(f"recovery action '{name}' not found")
        return self._actions[name].run_with_tracking()

    def run_all_available(self) -> list[tuple[str, bool]]:
        out: list[tuple[str, bool]] = []
        for name, action in self._actions.items():
            if action.can_run():
                out.append((name, action.run_with_tracking()))
        return out

    def status(self) -> dict[str, Any]:
        return {
            name: {
                "can_run": a.can_run(),
                "n_success": a.n_success, "n_fail": a.n_fail,
                "last_run": a.last_run.isoformat() if a.last_run else None,
                "cooldown_seconds": a.cooldown_seconds,
            }
            for name, a in self._actions.items()
        }


# ---------------- 预置恢复动作 ----------------

def reload_state() -> bool:
    """尝试重新加载 orchestrator state (from logs)."""
    try:
        from quant_fund.orchestrator.state import OrchestratorState
        OrchestratorState.load()
        return True
    except Exception as e:
        logger.error(f"reload state failed: {e}")
        return False


def rotate_old_logs(log_dir: Path | str = "logs",
                      max_age_days: int = 30) -> bool:
    """压缩/删除旧日志."""
    from pathlib import Path
    p = Path(log_dir)
    if not p.exists():
        return False
    cutoff = datetime.now() - timedelta(days=max_age_days)
    removed = 0
    for f in p.glob("*.log*"):
        try:
            if f.stat().st_mtime < cutoff.timestamp():
                f.unlink()
                removed += 1
        except Exception:
            continue
    logger.info(f"log rotation: removed {removed} old files")
    return True


def reconnect_paper_broker() -> bool:
    """重置 paper broker 状态 (实例化验证)."""
    try:
        from quant_fund.execution.paper_broker import PaperBroker
        from quant_fund.portfolio.portfolio import Portfolio
        # 实例化 + 健康检查 (不强求 submit, 只验证 import / 构造)
        broker = PaperBroker(portfolio=Portfolio(initial_cash=1_000_000))
        return broker is not None
    except Exception as e:
        logger.error(f"paper broker reconnect failed: {e}")
        return False


def default_recovery_manager() -> RecoveryManager:
    """构造默认 RecoveryManager (含 3 个 action)."""
    rm = RecoveryManager()
    rm.register(RecoveryAction(
        name="reload_state", action=reload_state,
        cooldown_seconds=30.0,
    ))
    rm.register(RecoveryAction(
        name="rotate_logs", action=rotate_old_logs,
        cooldown_seconds=3600.0,  # 1h cooldown
    ))
    rm.register(RecoveryAction(
        name="reconnect_paper_broker", action=reconnect_paper_broker,
        cooldown_seconds=60.0,
    ))
    return rm
