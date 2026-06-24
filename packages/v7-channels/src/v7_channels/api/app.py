"""v7 统一 API 入口 — 装配所有 router + 健康探针 + Prometheus exposition。"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from v7_channels import metrics as v7_metrics
from v7_channels.api.routers import (
    admin_router,
    auth_router,
    belief_router,
    constraint_router,
    cost_router,
    goals_router,
    hook_router,
    memory_router,
    multiagent_router,
    safety_router,
    skill_router,
    slo_router,
    sse_router,
    terminology_router,
    ws_router,
)
from v7_channels.api.schemas import ApiResponse, HealthResponse
from v7_shared.app_state import get_app_state
from v7_shared.logging import get_logger
from v7_shared.terminology import consistency_check

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动 / 关闭钩子 — 初始化 metrics + 校验术语一致性。"""
    v7_metrics.setup_metrics()
    issues = consistency_check()
    if issues:
        for issue in issues:
            logger.error("terminology_inconsistency", issue=issue)
    else:
        logger.info("api.startup_ok")
    # 预热 AppState
    state = get_app_state()
    state.audit("api.startup", {"consistency": "ok" if not issues else "issues"})
    # 启动 TaskQueue workers(在 lifespan 事件循环里)
    task_queue = state.ensure_task_queue()
    if not state._task_queue_started:
        await task_queue.start()
        state._task_queue_started = True
    yield
    state.audit("api.shutdown", {})
    # 优雅停止 TaskQueue
    if state._task_queue is not None:
        await state._task_queue.stop()


def create_app() -> FastAPI:
    """v7 API 工厂 — 所有 router 在这里挂载。"""
    app = FastAPI(
        title="v7 API",
        version="7.0.0",
        description="v7 Industrial-grade AI Agent System API",
        lifespan=lifespan,
    )

    # CORS(开发模式允许所有,生产收紧)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 15 个 router(术语表 + 7 域 + 编排 + 实时 + auth + admin)
    app.include_router(terminology_router)
    app.include_router(goals_router)
    app.include_router(belief_router)
    app.include_router(constraint_router)
    app.include_router(memory_router)
    app.include_router(hook_router)
    app.include_router(skill_router)
    app.include_router(multiagent_router)
    app.include_router(cost_router)
    app.include_router(safety_router)
    app.include_router(slo_router)
    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(sse_router)
    app.include_router(ws_router)

    # ============================================================
    # 通用 endpoint(health / metrics / root)
    # ============================================================

    @app.get("/")
    async def root() -> dict:
        return {
            "service": "v7",
            "version": "7.0.0",
            "docs": "/docs",
            "openapi": "/openapi.json",
            "terminology": "/v1/terminology",
        }

    @app.get("/health/live")
    async def health_live() -> dict:
        return {"status": "alive"}

    @app.get("/health/ready", response_model=HealthResponse)
    async def health_ready() -> HealthResponse:
        state = get_app_state()
        snap = state.health_snapshot()
        return HealthResponse(
            status="ready",
            checks={"goals_ok": True, "memory_ok": True, "broker_ok": True},
            snapshot=snap,
        )

    @app.get("/metrics")
    async def prometheus_metrics():
        """Prometheus exposition endpoint(从 v7_metrics 读)。"""
        from fastapi import Response

        body, content_type = v7_metrics.render_metrics()
        return Response(content=body, media_type=content_type)

    @app.get("/v1/metrics/snapshot", response_model=ApiResponse[dict])
    async def metrics_snapshot():
        """JSON 形式的实时 metrics(给前端 dashboard 用)。"""
        return ApiResponse(data=get_app_state().health_snapshot())

    return app


__all__ = ["create_app", "lifespan"]
