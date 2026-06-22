"""Tests for the Hermes plugin entry point."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

# Load the plugin module from hermes_plugins/quant_fund/__init__.py
PLUGIN_PATH = (Path(__file__).resolve().parent.parent.parent
                / "hermes_plugins" / "quant_fund" / "__init__.py")
_spec = importlib.util.spec_from_file_location("quant_fund_plugin", PLUGIN_PATH)
quant_fund_plugin = importlib.util.module_from_spec(_spec)
sys.modules["quant_fund_plugin"] = quant_fund_plugin
_spec.loader.exec_module(quant_fund_plugin)


class TestHermesPlugin:
    def test_plugin_json_exists(self) -> None:
        p = PLUGIN_PATH.parent / "plugin.json"
        assert p.exists()
        data = json.loads(p.read_text())
        assert data["name"] == "quant_fund"
        assert "commands" in data

    def test_register_returns_manifest(self) -> None:
        m = quant_fund_plugin.register(None)
        assert m["name"] == "quant_fund"
        assert "backtest" in m["commands"]
        assert "data-sync" in m["commands"]
        assert "dashboard" in m["commands"]
        assert "strategies" in m["commands"]

    def test_register_with_registry(self) -> None:
        class FakeRegistry:
            def __init__(self) -> None:
                self.hooks: dict[str, list] = {}
                self.commands: dict[str, object] = {}

            def add_hook(self, name: str, fn: object) -> None:
                self.hooks.setdefault(name, []).append(fn)

            def add_command(self, name: str, fn: object) -> None:
                self.commands[name] = fn

        reg = FakeRegistry()
        quant_fund_plugin.register(reg)
        assert "init" in reg.hooks
        assert "on_load" in reg.hooks
        assert "on_unload" in reg.hooks
        assert "on_tick" in reg.hooks
        assert "backtest" in reg.commands
        assert "data-sync" in reg.commands
        assert "dashboard" in reg.commands
        assert "strategies" in reg.commands

    def test_cmd_strategies(self) -> None:
        result = quant_fund_plugin.cmd_strategies()
        assert "strategies" in result
        assert "trend_following" in result["strategies"]
        assert "mean_reversion" in result["strategies"]

    def test_init_returns_metadata(self) -> None:
        result = quant_fund_plugin.init()
        assert result["name"] == "quant_fund"
        assert "data_sources" in result

    def test_on_tick_when_inactive(self) -> None:
        quant_fund_plugin._state["active"] = False
        result = quant_fund_plugin.on_tick()
        assert result["status"] == "inactive"
