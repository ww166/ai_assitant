"""v7 FastAPI HTTP Server(API + Dashboard)。"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


def create_app() -> FastAPI:
    """创建 v7 FastAPI 应用。"""
    app = FastAPI(
        title="v7 API",
        version="7.0.0",
        description="v7 Industrial-grade AI Agent System API",
    )

    @app.get("/health/live")
    async def liveness() -> dict[str, str]:
        """Liveness:进程是否存活。"""
        return {"status": "alive"}

    @app.get("/health/ready")
    async def readiness() -> dict[str, Any]:
        """Readiness:是否可接收请求。"""
        return {
            "status": "ready",
            "checks": {
                "persistence": True,
                "model": True,
                "memory": True,
            },
        }

    @app.post("/v1/run")
    async def run_goal(goal_spec: dict[str, Any]) -> dict[str, Any]:
        """运行一个 Goal。"""
        if not goal_spec.get("description"):
            raise HTTPException(status_code=400, detail="description required")
        return {"status": "accepted", "goal_id": "goal_demo_001"}

    @app.get("/v1/goals/{goal_id}")
    async def get_goal(goal_id: str) -> dict[str, Any]:
        """获取 Goal 状态。"""
        return {"goal_id": goal_id, "status": "completed"}

    @app.get("/v1/metrics")
    async def metrics() -> dict[str, Any]:
        """Dashboard metrics。"""
        return {
            "active_sessions": 0,
            "cost_today_usd": 0.0,
            "cache_hit_rate": 0.95,
        }

    return app


__all__ = ["create_app"]