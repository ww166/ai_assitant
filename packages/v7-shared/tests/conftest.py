"""v7-shared 测试 fixture 与配置。"""

import pytest


@pytest.fixture(autouse=True)
def _reset_module_state() -> None:
    """每个测试前重置模块级状态(若存在)。"""
    yield