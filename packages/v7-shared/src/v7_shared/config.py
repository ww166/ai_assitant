"""v7 Harness 配置(BaseSettings)。

从环境变量、.env 文件、命令行参数加载,统一配置入口。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class HarnessConfig(BaseSettings):
    """v7 Harness 配置。

    加载顺序(优先级从高到低):
    1. 命令行参数(显式传入)
    2. 环境变量(前缀 V7_)
    3. .env 文件
    4. 默认值
    """

    model_config = SettingsConfigDict(
        env_prefix="V7_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Model ---
    primary_model: str = "anthropic/claude-sonnet-4-6"
    fallback_model: str = "anthropic/claude-haiku-4-5"
    model_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=8192, ge=1)

    # --- Persistence ---
    persistence_backend: Literal["sqlite", "postgres", "redis", "memory"] = "sqlite"
    database_url: str = "sqlite:///./v7.db"

    # --- Memory / Vector ---
    memory_backend: Literal["v7-local", "qdrant", "mem0", "memory"] = "v7-local"
    vector_url: str = "http://localhost:6333"
    embedding_model: str = "voyage-large-2"

    # --- Sandbox ---
    sandbox_backend: Literal["local", "docker", "firecracker", "podman", "wasm"] = "local"
    sandbox_image: str = "v7/sandbox:latest"
    sandbox_timeout_seconds: int = Field(default=30, ge=1)

    # --- Channels ---
    enabled_channels: list[str] = Field(default_factory=lambda: ["cli", "http"])
    http_host: str = "0.0.0.0"
    http_port: int = Field(default=8080, ge=1, le=65535)

    # --- Supervisor ---
    supervisor_strategy: Literal["passive", "active", "invasive"] = "active"
    supervisor_checks: list[str] = Field(
        default_factory=lambda: ["invariant", "cost", "progress", "quality", "safety"]
    )

    # --- Cost ---
    cost_budget_per_session_usd: float = Field(default=10.0, ge=0.0)
    cost_budget_per_goal_usd: float = Field(default=50.0, ge=0.0)
    cache_hit_rate_target: float = Field(default=0.9, ge=0.0, le=1.0)

    # --- Security ---
    secret_management: Literal["env", "kms"] = "env"
    require_auth: bool = True
    jwt_secret: str = Field(default="change-me-in-production", min_length=8)

    # --- Observability ---
    otel_endpoint: str = "http://localhost:4317"
    otel_enabled: bool = True
    prometheus_port: int = Field(default=9090, ge=1, le=65535)
    log_level: str = Field(default="INFO")

    # --- Iteration budgets ---
    default_iteration_budget: int = Field(default=50, ge=1)
    default_token_budget: int = Field(default=1_000_000, ge=1)
    default_wall_clock_seconds: int = Field(default=3600, ge=1)


__all__ = ["HarnessConfig"]