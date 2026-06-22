.PHONY: help install dev-install test test-unit test-integration test-cov lint clean run-backtest run-dashboard data-sync format

help:
	@echo "Quant Fund - A-share quantitative trading"
	@echo ""
	@echo "Usage:"
	@echo "  make install        - Install package + dependencies"
	@echo "  make dev-install    - Install with dev tools"
	@echo "  make test           - Run all tests"
	@echo "  make test-unit      - Run unit tests only"
	@echo "  make test-integration - Run integration tests (requires network)"
	@echo "  make test-cov       - Run tests with coverage"
	@echo "  make lint           - Run linters"
	@echo "  make format         - Auto-format code"
	@echo "  make data-sync      - Download A-share data"
	@echo "  make run-backtest   - Run a backtest"
	@echo "  make run-dashboard  - Start monitoring dashboard"
	@echo "  make clean          - Remove build artifacts"

install:
	uv pip install -e .

dev-install:
	uv pip install -e ".[dev]"

test:
	pytest

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -m integration -v

test-cov:
	pytest --cov=quant_fund --cov-report=html --cov-report=term

lint:
	ruff check src/ tests/
	mypy src/

format:
	ruff format src/ tests/

data-sync:
	python scripts/download_data.py --universe hs300 --start 2020-01-01

run-backtest:
	python scripts/run_backtest.py --strategies trend_following,mean_reversion,momentum,factor_model --start 2022-01-01

run-dashboard:
	python scripts/start_dashboard.py --port 8765

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .ruff_cache .mypy_cache htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
