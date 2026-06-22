#!/usr/bin/env bash
# 停止所有 quant_fund 进程

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

[ -f logs/dashboard.pid ] && kill $(cat logs/dashboard.pid) 2>/dev/null
[ -f logs/scheduler.pid ] && kill $(cat logs/scheduler.pid) 2>/dev/null

# 兜底: 杀剩余
pkill -f "uvicorn.*quant_fund" 2>/dev/null
pkill -f "run_scheduler" 2>/dev/null

echo "[$(date +%H:%M:%S)] production stopped"
