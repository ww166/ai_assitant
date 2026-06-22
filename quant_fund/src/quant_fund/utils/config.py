"""Configuration system.

Loads config from YAML files + environment variables, with pydantic
validation. Supports multi-environment setup (dev/staging/prod).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent.parent / "config" / "default.yaml"


class DataSourceConfig(BaseModel):
    """Configuration for a single data source."""

    name: str
    enabled: bool = True
    rate_limit_per_second: float = 5.0
    max_retries: int = 3
    timeout_seconds: float = 30.0
    extra: dict[str, Any] = Field(default_factory=dict)


class DataConfig(BaseModel):
    """Data layer configuration."""

    sources: list[DataSourceConfig] = Field(default_factory=list)
    storage_path: Path = Path("data")
    cache_enabled: bool = True
    calendar: str = "XSHG"  # Shanghai exchange calendar by default


class RiskConfig(BaseModel):
    """Risk management configuration."""

    max_position_pct: float = 0.10  # max 10% in one position
    max_strategy_pct: float = 0.30  # max 30% from one strategy
    max_total_leverage: float = 1.0
    max_drawdown_pct: float = 0.25  # hard stop at 25% drawdown
    max_daily_loss_pct: float = 0.05  # 5% daily loss limit
    max_correlation: float = 0.7  # reject if positions correlate above this
    max_orders_per_day: int = 100
    max_order_value_cny: float = 1_000_000.0
    enable_kill_switch: bool = True
    kill_switch_drawdown_pct: float = 0.20


class BacktestConfig(BaseModel):
    """Backtest configuration."""

    initial_capital: float = 1_000_000.0
    commission_rate: float = 0.0003  # 万三
    commission_min: float = 5.0  # 最低 5 元
    stamp_tax_rate: float = 0.001  # 印花税千一 (only sell)
    slippage_bps: float = 5.0  # default 5bps
    allow_fractional: bool = False  # A 股整百股
    benchmark: str = "000300.SH"  # CSI 300 by default
    start: str = "2020-01-01"
    end: str = "2024-12-31"


class ExecutionConfig(BaseModel):
    """Execution configuration."""

    paper_mode: bool = True
    broker: str = "paper"
    default_order_type: str = "LIMIT"
    default_time_in_force: str = "DAY"
    max_slippage_bps: float = 20.0


class MonitoringConfig(BaseModel):
    """Monitoring configuration."""

    dashboard_enabled: bool = True
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8765
    log_level: str = "INFO"
    log_path: Path = Path("logs")
    alert_webhook: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""


class AppConfig(BaseModel):
    """Top-level application config."""

    env: str = "dev"
    debug: bool = False
    data: DataConfig = Field(default_factory=DataConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    backtest: BacktestConfig = Field(default_factory=BacktestConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)

    @field_validator("env")
    @classmethod
    def validate_env(cls, v: str) -> str:
        if v not in ("dev", "staging", "prod", "test"):
            raise ValueError(f"env must be one of dev/staging/prod/test, got {v}")
        return v


class EnvSettings(BaseSettings):
    """Environment variable overrides."""

    model_config = SettingsConfigDict(env_prefix="QNT_", case_sensitive=False, extra="ignore")

    env: str = "dev"
    config_path: Path = DEFAULT_CONFIG_PATH
    log_level: str = "INFO"
    data_storage_path: Path = Path("data")
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    alpaca_api_key: str = ""
    alpaca_secret_key: str = ""


def load_config(path: Path | str | None = None) -> AppConfig:
    """Load config from YAML, with env vars overriding.

    Lookup order (later wins):
    1. config/default.yaml
    2. config/{env}.yaml (e.g., prod.yaml)
    3. environment variables (QNT_*)
    """
    settings = EnvSettings()
    config_path = Path(path) if path else settings.config_path
    env = settings.env

    raw: dict[str, Any] = {}

    if config_path.exists():
        with config_path.open() as f:
            raw = yaml.safe_load(f) or {}

    env_path = config_path.parent / f"{env}.yaml"
    if env_path.exists():
        with env_path.open() as f:
            env_raw = yaml.safe_load(f) or {}
        raw = _deep_merge(raw, env_raw)

    # Env var overrides
    for k in ("env", "log_level"):
        v = getattr(settings, k, "")
        if v:
            raw[k] = v

    if settings.data_storage_path and settings.data_storage_path != Path("data"):
        raw.setdefault("data", {})["storage_path"] = str(settings.data_storage_path)

    return AppConfig(**raw)


def _deep_merge(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge b into a; b wins."""
    out = dict(a)
    for k, v in b.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def save_config(config: AppConfig, path: Path | str) -> None:
    """Persist config to YAML (used by tooling)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w") as f:
        yaml.safe_dump(config.model_dump(mode="json"), f, allow_unicode=True, sort_keys=False)
