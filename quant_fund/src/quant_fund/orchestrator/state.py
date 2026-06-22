"""Orchestrator 持久化状态.

跨进程 / 跨重启保留:
- 上次运行日期
- 各策略累计表现 (Sharpe / drawdown / 日收益历史)
- 已落地的目标组合
- 运行历史 (审计)

保存为 JSON (够用且易于人工审查).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, date
from pathlib import Path
from typing import Any


def state_path_default() -> Path:
    """默认状态文件路径."""
    return Path("logs/orchestrator_state.json")


@dataclass(slots=True)
class StrategyRecord:
    """单个策略的累计表现."""

    name: str
    last_signal_count: int = 0
    cum_signals: int = 0
    cum_fills: int = 0
    daily_returns: list[float] = field(default_factory=list)  # 最近 60 个
    sharpe: float = 0.0
    max_drawdown: float = 0.0
    last_update: str = ""  # ISO datetime

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> StrategyRecord:
        return cls(**d)


@dataclass(slots=True)
class RunRecord:
    """一次 daily run 的记录."""

    run_date: str  # ISO date
    run_at: str  # ISO datetime
    n_strategies: int
    n_signals: int
    n_orders: int
    regime: str
    macro_regime: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> RunRecord:
        return cls(**d)


@dataclass(slots=True)
class OrchestratorState:
    """整个 orchestrator 的状态."""

    last_run_date: str = ""  # ISO date
    last_run_at: str = ""  # ISO datetime
    strategies: dict[str, StrategyRecord] = field(default_factory=dict)
    last_target: dict[str, float] = field(default_factory=dict)  # symbol -> weight
    last_orders: list[dict[str, Any]] = field(default_factory=list)
    history: list[RunRecord] = field(default_factory=list)
    total_runs: int = 0
    schema_version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "last_run_date": self.last_run_date,
            "last_run_at": self.last_run_at,
            "strategies": {k: v.to_dict() for k, v in self.strategies.items()},
            "last_target": self.last_target,
            "last_orders": self.last_orders,
            "history": [h.to_dict() for h in self.history],
            "total_runs": self.total_runs,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> OrchestratorState:
        return cls(
            last_run_date=d.get("last_run_date", ""),
            last_run_at=d.get("last_run_at", ""),
            strategies={
                k: StrategyRecord.from_dict(v)
                for k, v in d.get("strategies", {}).items()
            },
            last_target=d.get("last_target", {}),
            last_orders=d.get("last_orders", []),
            history=[RunRecord.from_dict(h) for h in d.get("history", [])],
            total_runs=d.get("total_runs", 0),
            schema_version=d.get("schema_version", 1),
        )

    def save(self, path: Path | str | None = None) -> Path:
        """持久化到 JSON."""
        p = Path(path) if path else state_path_default()
        p.parent.mkdir(parents=True, exist_ok=True)
        # atomic write: write to .tmp then rename
        tmp = p.with_suffix(p.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        tmp.replace(p)
        return p

    @classmethod
    def load(cls, path: Path | str | None = None) -> OrchestratorState:
        """从 JSON 加载 (不存在则返回空状态)."""
        p = Path(path) if path else state_path_default()
        if not p.exists():
            return cls()
        try:
            with open(p, "r", encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except (json.JSONDecodeError, OSError) as e:
            # corrupted file: 备份并返回空状态 (不抛, 避免阻塞)
            backup = p.with_suffix(p.suffix + ".bak")
            try:
                p.replace(backup)
            except OSError:
                pass
            return cls()

    def record_strategy_run(self, name: str, signal_count: int,
                              daily_return: float | None = None) -> None:
        """记录单次 run 中策略的表现."""
        if name not in self.strategies:
            self.strategies[name] = StrategyRecord(name=name)
        rec = self.strategies[name]
        rec.last_signal_count = signal_count
        rec.cum_signals += signal_count
        rec.last_update = datetime.now().isoformat()
        if daily_return is not None:
            rec.daily_returns.append(float(daily_return))
            if len(rec.daily_returns) > 60:
                rec.daily_returns = rec.daily_returns[-60:]
            if len(rec.daily_returns) >= 5:
                import statistics
                arr = rec.daily_returns
                mean = sum(arr) / len(arr)
                var = sum((x - mean) ** 2 for x in arr) / len(arr)
                std = var ** 0.5
                rec.sharpe = (mean / std * (252 ** 0.5)) if std > 0 else 0.0
                # max drawdown
                cum = []
                acc = 1.0
                for r in arr:
                    acc *= (1 + r)
                    cum.append(acc)
                peak = cum[0]
                max_dd = 0.0
                for v in cum:
                    if v > peak:
                        peak = v
                    dd = (peak - v) / peak if peak > 0 else 0.0
                    if dd > max_dd:
                        max_dd = dd
                rec.max_drawdown = max_dd

    def record_run(self, run_date: date, n_strategies: int,
                    n_signals: int, n_orders: int,
                    regime: str, macro_regime: str,
                    notes: str = "") -> None:
        """记录一次完整 run."""
        self.last_run_date = run_date.isoformat()
        self.last_run_at = datetime.now().isoformat()
        self.total_runs += 1
        rec = RunRecord(
            run_date=run_date.isoformat(),
            run_at=datetime.now().isoformat(),
            n_strategies=n_strategies,
            n_signals=n_signals,
            n_orders=n_orders,
            regime=regime,
            macro_regime=macro_regime,
            notes=notes,
        )
        self.history.append(rec)
        if len(self.history) > 200:  # keep last 200
            self.history = self.history[-200:]
