# =============================================================================
# v7 Production Dockerfile(multi-stage)
# =============================================================================

# --- Builder stage ---
FROM python:3.11-slim-bookworm AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    UV_LINK_MODE=copy

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        git \
        curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv==0.5.0

WORKDIR /build

# Copy dependency files first(优化缓存)
COPY pyproject.toml uv.lock ./
COPY packages/v7-shared/pyproject.toml packages/v7-shared/
COPY packages/v7-core/pyproject.toml packages/v7-core/
COPY packages/v7-agents/pyproject.toml packages/v7-agents/
COPY packages/v7-cognition/pyproject.toml packages/v7-cognition/
COPY packages/v7-services/pyproject.toml packages/v7-services/
COPY packages/v7-infra/pyproject.toml packages/v7-infra/
COPY packages/v7-channels/pyproject.toml packages/v7-channels/
COPY packages/v7-cli/pyproject.toml packages/v7-cli/
COPY packages/v7-testing/pyproject.toml packages/v7-testing/
COPY packages/v7-benchmarks/pyproject.toml packages/v7-benchmarks/

# Sync deps into virtual environment
RUN uv sync --frozen --no-dev --no-install-project

# Copy source
COPY packages/ packages/

# Install project itself
RUN uv sync --frozen --no-dev

# --- Runtime stage ---
FROM python:3.11-slim-bookworm AS runtime

ENV PATH="/home/v7/.venv/bin:$PATH" \
    PYTHONPATH="/home/v7/packages/v7-cli/src:/home/v7/packages/v7-shared/src:/home/v7/packages/v7-core/src" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/*

# 非 root 用户
RUN groupadd -r v7 && useradd -r -g v7 -u 1000 -m -s /bin/bash v7

# 从 builder 复制虚拟环境与项目
COPY --from=builder --chown=v7:v7 /build/.venv /home/v7/.venv
COPY --chown=v7:v7 packages /home/v7/packages
COPY --chown=v7:v7 pyproject.toml uv.lock /home/v7/
COPY --chown=v7:v7 README.md /home/v7/

USER v7
WORKDIR /home/v7

EXPOSE 8080 9090

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8080/health/live || exit 1

ENTRYPOINT ["python", "-m", "v7_cli"]
CMD ["serve"]