"""Test generate_param_combinations 接受 list 或 dict."""

import pytest
from quant_fund.optimization.walk_forward import generate_param_combinations


class TestParamCombinations:
    def test_dict_input(self) -> None:
        result = generate_param_combinations({
            "fast": [5, 10], "slow": [60, 120]
        })
        assert len(result) == 4  # 2x2

    def test_list_input(self) -> None:
        presets = [{"fast": 10, "slow": 60}, {"fast": 20, "slow": 120}]
        result = generate_param_combinations(presets)
        assert result == presets

    def test_empty_list(self) -> None:
        assert generate_param_combinations([]) == [{}]

    def test_empty_dict(self) -> None:
        assert generate_param_combinations({}) == [{}]

    def test_none(self) -> None:
        assert generate_param_combinations(None) == [{}]
