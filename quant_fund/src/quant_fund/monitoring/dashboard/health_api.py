"""Health & Recovery API endpoints.

新增:
- GET  /api/health/all         - 运行所有 health check
- GET  /api/health/{name}      - 单个 check
- GET  /api/health/overall     - 整体状态
- GET  /api/health/alerts      - 需要告警的 check
- GET  /api/recovery/status    - recovery actions 状态
- POST /api/recovery/run/{name} - 触发 recovery action
- POST /api/recovery/run_all   - 触发所有可用的
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException

from quant_fund.ops.health import HealthMonitor, HealthStatus
from quant_fund.ops.health.monitor import default_recovery_manager


def _get_monitor() -> HealthMonitor:
    return HealthMonitor()


def register_health_routes(app: FastAPI) -> None:
    """注册 health + recovery 路由."""

    @app.get("/api/health/overall")
    def health_overall() -> dict[str, Any]:
        m = _get_monitor()
        m.run()
        s = m.overall_status()
        return {
            "status": s.value,
            "is_healthy": s == HealthStatus.OK,
            "components": {
                comp: ch.to_dict()
                for comp, ch in m.summary().items()
            },
        }

    @app.get("/api/health/all")
    def health_all() -> dict[str, Any]:
        m = _get_monitor()
        results = m.run()
        return {
            name: ck.to_dict() for name, ck in results.items()
        }

    @app.get("/api/health/alerts")
    def health_alerts() -> list[dict[str, Any]]:
        m = _get_monitor()
        m.run()
        return [ck.to_dict() for ck in m.should_alert()]

    # 注意: /{name} 必须放在最后 (FastAPI 路由匹配)
    @app.get("/api/health/{name}")
    def health_one(name: str) -> dict[str, Any]:
        m = _get_monitor()
        results = m.run(name)
        if name not in results:
            raise HTTPException(status_code=404,
                                detail=f"check '{name}' not found")
        return results[name].to_dict()

    @app.get("/api/recovery/status")
    def recovery_status() -> dict[str, Any]:
        rm = default_recovery_manager()
        return rm.status()

    @app.post("/api/recovery/run/{name}")
    def recovery_run(name: str) -> dict[str, Any]:
        rm = default_recovery_manager()
        try:
            ok = rm.run(name)
        except KeyError:
            raise HTTPException(status_code=404,
                                detail=f"recovery '{name}' not found")
        return {"name": name, "ok": ok}

    @app.post("/api/recovery/run_all")
    def recovery_run_all() -> dict[str, Any]:
        rm = default_recovery_manager()
        results = rm.run_all_available()
        return {name: ok for name, ok in results}
