# v7-shared

v7 横切关注点包。

包含:
- `ids.py` — 强类型 ID(GoalId, PlanId, ...)
- `errors.py` — V7Error 基类与子类
- `errors_catalog.py` — 完整 50+ V7Error 子类
- `config.py` — HarnessConfig(BaseSettings)
- `logging.py` — structlog 配置
- `time.py` — UTC 时间工具
- `validation.py` — Pydantic 公共类型