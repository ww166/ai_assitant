.PHONY: help install sync lint format type-check test-unit test-all coverage clean run benchmark docs

help:
	@echo "v7 Makefile"
	@echo ""
	@echo "  install        uv sync (all deps)"
	@echo "  sync           uv sync"
	@echo "  lint           ruff check + format check"
	@echo "  format         ruff format (auto-fix)"
	@echo "  type-check     mypy strict"
	@echo "  test-unit      run unit tests only"
	@echo "  test-all       run all tests"
	@echo "  coverage       run tests with HTML coverage report"
	@echo "  benchmark      run performance benchmarks"
	@echo "  clean          remove caches"
	@echo "  run            run v7 CLI"
	@echo "  docs           build docs"

install:
	uv sync --all-extras --dev

sync:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

type-check:
	uv run mypy packages/v7-shared/src packages/v7-infra/src packages/v7-testing/src

test-unit:
	uv run pytest packages/*/tests/unit -m unit -v --tb=short

test-all:
	uv run pytest packages/*/tests -v --tb=short

coverage:
	uv run pytest packages/*/tests/unit -m unit \
		--cov=packages \
		--cov-report=term-missing \
		--cov-report=html:htmlcov \
		--cov-fail-under=80
	@echo "open htmlcov/index.html"

benchmark:
	uv run pytest packages/v7-benchmarks -m benchmark --benchmark-only

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov coverage.xml
	find packages -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

run:
	uv run python -m v7_cli

docs:
	uv run mkdocs build --strict

docker-build:
	docker build -f docker/Dockerfile -t v7:dev .

docker-run:
	docker run --rm -it -p 8080:8080 v7:dev