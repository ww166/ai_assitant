"""Orchestrator & Override API endpoints.

新增:
- GET  /api/orchestrator/status         - orchestrator 状态 (最近 run, regime, macro)
- GET  /api/orchestrator/strategies     - 各策略表现 (Sharpe, drawdown, signals)
- GET  /api/orchestrator/history        - 运行历史
- POST /api/orchestrator/run            - 触发一次 daily cycle
- GET  /api/override/status             - kill switch / pause / blacklist
- POST /api/override/stop               - 触发 kill switch
- POST /api/override/pause              - 暂停
- POST /api/override/resume             - 恢复
- POST /api/override/blacklist          - 加入黑名单
- DELETE /api/override/blacklist/{sym}  - 移除黑名单
- GET  /api/override/blacklist          - 查看黑名单
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from quant_fund.ops.override import (
    Blacklist, KillSwitch, OverrideController, OverrideAction,
)
from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
from quant_fund.orchestrator.state import OrchestratorState, state_path_default
from quant_fund.risk.kill_switch import KillSwitch as RealKillSwitch
from quant_fund.ops.alerter import Alerter


def build_override_controller() -> OverrideController:
    """构造默认 override 控制器 (用 logs/ 下的状态文件)."""
    return OverrideController(
        kill_switch=RealKillSwitch.load("logs/kill_switch.json"),
        blacklist=Blacklist.load("logs/blacklist.json"),
        alerter=Alerter(log_path="logs/alerts.log"),
        audit_log_path="logs/audit.log",
        actor="dashboard",
        state_path="logs/override_state.json",
    )


class BlacklistAddRequest(BaseModel):
    symbol: str
    reason: str = ""
    days: int = 0  # 0 = 永不过期


def register_orchestrator_routes(app: FastAPI) -> None:
    """注册 orchestrator + override 路由."""

    @app.get("/api/orchestrator/status")
    def orchestrator_status() -> dict[str, Any]:
        s = OrchestratorState.load()
        d = s.to_dict()
        # 加一个简短 summary
        d["regime_history"] = [
            {"date": h.run_date, "regime": h.regime, "macro": h.macro_regime}
            for h in s.history[-30:]
        ]
        return d

    @app.get("/api/orchestrator/strategies")
    def orchestrator_strategies() -> list[dict[str, Any]]:
        s = OrchestratorState.load()
        return [
            {**r.to_dict(), "rank_by_sharpe": 0}
            for r in s.strategies.values()
        ]

    @app.get("/api/orchestrator/history")
    def orchestrator_history(n: int = 50) -> list[dict[str, Any]]:
        s = OrchestratorState.load()
        return [h.to_dict() for h in s.history[-n:]]

    @app.post("/api/orchestrator/run")
    def orchestrator_run(asof: str | None = None,
                            max_single: float = 0.10,
                            max_position: float = 0.95) -> dict[str, Any]:
        """触发一次 daily cycle (asof: ISO date, 默认今天)."""
        asof_dt = datetime.fromisoformat(asof) if asof else None
        cfg = DailyCycleConfig(
            max_single_weight=max_single,
            max_position_pct=max_position,
        )
        dc = DailyCycle(cfg)
        res = dc.run(asof=asof_dt)
        return res.to_dict()

    @app.get("/api/override/status")
    def override_status() -> dict[str, Any]:
        ctrl = build_override_controller()
        return {
            "kill_switch_engaged": ctrl.kill_switch.is_engaged,
            "kill_switch_reason": (
                ctrl.kill_switch.reason.value if ctrl.kill_switch.reason else None
            ),
            "kill_switch_message": ctrl.kill_switch.message,
            "kill_switch_engaged_at": (
                ctrl.kill_switch.engaged_at.isoformat()
                if ctrl.kill_switch.engaged_at else None
            ),
            "paused": ctrl.is_paused(),
            "blacklist_size": len(ctrl.blacklist_list()),
        }

    @app.post("/api/override/stop")
    def override_stop(reason: str = "dashboard stop") -> dict[str, Any]:
        ctrl = build_override_controller()
        ok = ctrl.stop(reason=reason)
        try:
            ctrl.kill_switch.save("logs/kill_switch.json")
        except Exception:
            pass
        return {"ok": ok, "engaged": ctrl.kill_switch.is_engaged,
                "reason": reason}

    @app.post("/api/override/pause")
    def override_pause(reason: str = "dashboard pause") -> dict[str, Any]:
        ctrl = build_override_controller()
        ctrl.pause(reason=reason)
        return {"ok": True, "paused": True, "reason": reason}

    @app.post("/api/override/resume")
    def override_resume() -> dict[str, Any]:
        ctrl = build_override_controller()
        ctrl.resume()
        return {"ok": True, "paused": ctrl.is_paused()}

    @app.get("/api/override/blacklist")
    def override_blacklist_list() -> dict[str, Any]:
        ctrl = build_override_controller()
        return ctrl.blacklist_list()

    @app.post("/api/override/blacklist")
    def override_blacklist_add(req: BlacklistAddRequest) -> dict[str, Any]:
        ctrl = build_override_controller()
        until = None
        if req.days > 0:
            until = datetime.now() + timedelta(days=req.days)
        ctrl.blacklist_add(req.symbol, reason=req.reason, until=until)
        try:
            ctrl.blacklist.save("logs/blacklist.json")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"save failed: {e}")
        return {"ok": True, "symbol": req.symbol,
                "until": until.isoformat() if until else None}

    @app.delete("/api/override/blacklist/{symbol}")
    def override_blacklist_remove(symbol: str) -> dict[str, Any]:
        ctrl = build_override_controller()
        ok = ctrl.blacklist_remove(symbol)
        try:
            ctrl.blacklist.save("logs/blacklist.json")
        except Exception:
            pass
        return {"ok": ok, "symbol": symbol}

    @app.post("/api/override/kill_switch/disengage")
    def override_kill_switch_disengage() -> dict[str, Any]:
        ctrl = build_override_controller()
        ok = ctrl.kill_switch_disengage()
        try:
            ctrl.kill_switch.save("logs/kill_switch.json")
        except Exception:
            pass
        return {"ok": ok, "engaged": ctrl.kill_switch.is_engaged}
