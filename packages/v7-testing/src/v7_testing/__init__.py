"""v7 测试工具包。"""

from v7_testing._version import __version__
from v7_testing.assertions import (
    assert_belief_valid,
    assert_kernel_state_consistent,
    assert_valid_v7_id,
)
from v7_testing.factories import make_constraint, make_goal, make_id, make_session
from v7_testing.mocks.llm import MockLLMClient

__all__ = [
    "__version__",
    # Mocks
    "MockLLMClient",
    # Factories
    "make_id",
    "make_goal",
    "make_constraint",
    "make_session",
    # Assertions
    "assert_belief_valid",
    "assert_valid_v7_id",
    "assert_kernel_state_consistent",
]