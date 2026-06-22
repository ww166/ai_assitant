#!/usr/bin/env bash
# Quant Fund 生产启动脚本
# 启动: dashboard + scheduler + 必要的 health check 周期

set -euo pipefail

# 切到项目根
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

# 加载 venv
if [ -d .venv ]; then
    source .venv/bin/activate
fi

# 准备目录
mkdir -p logs data/parquet

# 环境变量
export QUANT_FUND_ENV="${QUANT_FUND_ENV:-production}"
export LOGURU_LEVEL="${LOGURU_LEVEL:-INFO}"

# 配置
DASHBOARD_HOST="${DASHBOARD_HOST:-0.0.0.0}"
DASHBOARD_PORT="${DASHBOARD_PORT:-8765}"
SCHEDULER_CRON_DATA_SYNC="${SCHEDULER_CRON_DATA_SYNC:-0 16 * * 1-5}"  # 工作日 16:00
SCHEDULER_CRON_DAILY_CYCLE="${SCHEDULER_CRON_DAILY_CYCLE:-30 9 * * 1-5}"  # 工作日 09:30
SCHEDULER_CRON_HEALTH="${SCHEDULER_CRON_HEALTH:-*/5 * * * *}"  # 每 5 分钟
SCHEDULER_CRON_RECOVERY="${SCHEDULER_CRON_RECOVERY:-0 * * * *}"  # 每小时

# 启动 dashboard
echo "[$(date +%H:%M:%S)] starting dashboard on $DASHBOARD_HOST:$DASHBOARD_PORT"
.venv/bin/python -m uvicorn quant_fund.monitoring.dashboard.app:create_app \
    --host "$DASHBOARD_HOST" --port "$DASHBOARD_PORT" \
    --log-level info \
    > logs/dashboard.log 2>&1 &
DASH_PID=$!
echo "dashboard pid=$DASH_PID"

# 启动 scheduler
echo "[$(date +%H:%M:%S)] starting scheduler"
.venv/bin/python -m quant_fund.scripts.run_scheduler \
    --cron-data-sync "$SCHEDULER_CRON_DATA_SYNC" \
    --cron-daily-cycle "$SCHEDULER_CRON_DAILY_CYCLE" \
    --cron-health "$SCHEDULER_CRON_HEALTH" \
    --cron-recovery "$SCHEDULER_CRON_RECOVERY" \
    > logs/scheduler.log 2>&1 &
SCH_PID=$!
echo "scheduler pid=$SCH_PID"

# 写 PID 文件
echo $DASH_PID > logs/dashboard.pid
echo $SCH_PID > logs/scheduler.pid

echo "[$(date +%H:%M:%S)] production started. dashboard=http://$DASHBOARD_HOST:$DASHBOARD_PORT"
echo "  - dashboard log: logs/dashboard.log"
echo "  - scheduler log: logs/scheduler.log"
echo "  - stop: scripts/stop_production.sh"
