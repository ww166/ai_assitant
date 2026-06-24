"""v7 FastAPI HTTP Server(向后兼容入口)。

**本模块是兼容层,所有真实端点实现都在 ``v7_channels.api``。**

新代码请直接 ``from v7_channels.api import create_app``,得到的是包含
~60 个真实端点的 FastAPI app;本模块 ``create_app()`` 等价转发,保留
向后兼容。

完整端点列表:
- ``/health/live``、``/health/ready`` — K8s 探针
- ``/metrics`` — Prometheus exposition
- ``/v1/terminology`` — 统一术语表
- ``/v1/goal/*`` — Goal 提交/查询/控制 (10 端点)
- ``/v1/belief/*`` — Bayesian Belief Store (6 端点)
- ``/v1/constraint/*`` — Constraint Graph (5 端点)
- ``/v1/memory/*`` — 6 层记忆 (5 端点)
- ``/v1/hook/*`` — Hook 注册 / fire / replay (7 端点)
- ``/v1/skill/*`` — Skill Registry (3 端点)
- ``/v1/multiagent/*`` — 6 协议 (3 端点)
- ``/v1/cost/*`` — 实时成本 (3 端点)
- ``/v1/safety/*`` — PII / Injection 检测 (2 端点)
- ``/v1/slo/*`` — SLO 摘要 (1 端点)
- ``/v1/auth/*`` — 登录 / 当前用户 (2 端点)
- ``/v1/admin/*`` — 审计 / 健康 / 重置 (3 端点)
- ``/v1/events/stream*`` — SSE 实时事件 (5 路由)
- ``/v1/ws/{room}`` — WebSocket 房间 (1 路由)
- ``/v1/metrics/snapshot`` — JSON 形式 metrics 快照
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Response

from v7_channels import metrics as v7_metrics


def create_app() -> FastAPI:
    """创建 v7 FastAPI 应用(完整 ~60 端点实现)。

    委托给 ``v7_channels.api.create_app``,本函数仅做向后兼容。
    """
    # 延迟 import 避免循环依赖
    from v7_channels.api import create_app as _create_app

    return _create_app()


# 保留旧版 stub 端点(向后兼容,仅 /v1/run + /v1/goals/{id})
def create_legacy_app() -> FastAPI:
    """v7 0.x 兼容版 — 只暴露原来的 4 个 stub 端点。生产请用 create_app()。"""
    from fastapi import HTTPException

    app = FastAPI(title="v7 API (legacy)", version="7.0.0")

    @app.get("/health/live")
    async def liveness() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready")
    async def readiness() -> dict[str, Any]:
        return {"status": "ready", "checks": {"persistence": True, "model": True, "memory": True}}

    @app.post("/v1/run")
    async def run_goal(goal_spec: dict[str, Any]) -> dict[str, Any]:
        if not goal_spec.get("description"):
            raise HTTPException(status_code=400, detail="description required")
        return {"status": "accepted", "goal_id": "goal_demo_001"}

    @app.get("/v1/goals/{goal_id}")
    async def get_goal(goal_id: str) -> dict[str, Any]:
        return {"goal_id": goal_id, "status": "completed"}

    @app.get("/v1/metrics")
    async def dashboard_metrics() -> dict[str, Any]:
        m = v7_metrics.get_metrics()
        return {
            "active_sessions": int(m["active_sessions"]._value.get()),  # type: ignore[attr-defined]
            "cost_today_usd": float(m["cost_today_usd"]._value.get()),  # type: ignore[attr-defined]
            "cache_hit_rate": float(m["cache_hit_rate"]._value.get()),  # type: ignore[attr-defined]
        }

    @app.get("/metrics")
    async def prometheus_metrics() -> Response:
        body, content_type = v7_metrics.render_metrics()
        return Response(content=body, media_type=content_type)

    return app


__all__ = ["create_app", "create_legacy_app"]
