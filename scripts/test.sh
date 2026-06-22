#!/usr/bin/env bash
# v7 一键测试脚本
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> [1/4] Lint (ruff check + format)"
uv run ruff check .
uv run ruff format --check .

echo "==> [2/4] Type check (mypy strict)"
uv run mypy packages/v7-shared/src packages/v7-infra/src packages/v7-testing/src

echo "==> [3/4] Unit tests"
uv run pytest packages/*/tests/unit -m unit -v --tb=short

echo "==> [4/4] Coverage"
uv run pytest packages/*/tests/unit -m unit \
    --cov=packages \
    --cov-report=term \
    --cov-fail-under=80

echo "==> All checks passed ✓"