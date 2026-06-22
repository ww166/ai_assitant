"""Pytest configuration and shared fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

# Add src to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import pytest

from quant_fund.utils.logging import setup_logging


@pytest.fixture(autouse=True)
def _setup_logging() -> None:
    """Configure logging for each test."""
    setup_logging(log_level="WARNING", log_path=Path("/tmp/quant_fund_test_logs"))


@pytest.fixture
def tmp_data_dir(tmp_path: Path) -> Path:
    """Provide an isolated data directory."""
    d = tmp_path / "data"
    d.mkdir()
    return d
