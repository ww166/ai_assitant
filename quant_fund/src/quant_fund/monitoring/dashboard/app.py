"""FastAPI dashboard application.

Endpoints:
- GET  /                          - HTML dashboard
- GET  /api/health                - liveness
- GET  /api/summary               - portfolio + system summary
- GET  /api/positions             - current positions
- GET  /api/equity                - equity curve
- GET  /api/fills                 - recent fills
- GET  /api/alerts                - recent alerts
- GET  /api/backtests             - list of backtest results
- GET  /api/backtest/{name}       - one backtest's metrics
- POST /api/reset_kill_switch     - reset the kill switch
- POST /api/sync_data             - trigger a data sync
- POST /api/run_backtest/{name}   - run a named backtest
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.requests import Request

from quant_fund.monitoring.state import AppState, get_state, reset_state


DASHBOARD_DIR = Path(__file__).parent
TEMPLATE_DIR = DASHBOARD_DIR / "templates"
STATIC_DIR = DASHBOARD_DIR / "static"

# Optional: only create templates dir if it doesn't exist
TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)


def create_app(state: AppState | None = None) -> FastAPI:
    """Create the FastAPI app."""
    app = FastAPI(
        title="Quant Fund Dashboard",
        version="0.1.0",
        description="Real-time A-share quantitative trading dashboard",
    )
    if state is None:
        state = get_state()
    app.state.qf_state = state

    # Static + templates
    try:
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    except RuntimeError:
        pass
    templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

    # 注册 orchestrator + override routes
    from quant_fund.monitoring.dashboard.orchestrator_api import (
        register_orchestrator_routes,
    )
    register_orchestrator_routes(app)
    # 注册 health + recovery routes
    from quant_fund.monitoring.dashboard.health_api import register_health_routes
    register_health_routes(app)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "ts": datetime.now().isoformat()}

    @app.get("/api/summary")
    def summary() -> dict[str, Any]:
        return state.summary()

    @app.get("/api/positions")
    def positions() -> list[dict[str, Any]]:
        return state.positions()

    @app.get("/api/equity")
    def equity() -> list[dict[str, Any]]:
        return state.equity_curve()

    @app.get("/api/fills")
    def fills(n: int = 50) -> list[dict[str, Any]]:
        return state.recent_fills(n)

    @app.get("/api/alerts")
    def alerts(n: int = 20) -> list[dict[str, Any]]:
        return state.alerts_recent(n)

    @app.get("/api/backtests")
    def backtests() -> dict[str, Any]:
        return {
            name: {"n_fills": len(r.fills), "n_orders": len(r.orders),
                   "metrics": r.metrics, "config": r.config}
            for name, r in state.backtest_results.items()
        }

    @app.get("/api/backtest/{name}")
    def backtest_one(name: str) -> dict[str, Any]:
        result = state.backtest_metric(name)
        if result is None:
            raise HTTPException(status_code=404, detail=f"backtest '{name}' not found")
        return result

    @app.post("/api/reset_kill_switch")
    def reset_kill_switch() -> dict[str, Any]:
        if state.kill_switch:
            state.kill_switch.disengage()
        return {"ok": True}

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "index.html")

    return app
