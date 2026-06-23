"""v7-shared IDs 测试。"""

from __future__ import annotations

import re

import pytest

from v7_shared.ids import (
    KNOWN_PREFIXES,
    ActionId,
    AgentInstanceId,
    BeliefId,
    ChannelId,
    ComponentId,
    ConstraintId,
    ContractId,
    GoalId,
    ObservationId,
    OperationId,
    PlanId,
    RequestId,
    SandboxId,
    SessionId,
    TaskId,
    TurnId,
    ValueId,
    extract_prefix,
    generate_id,
)

# ULID 标准格式:Crockford Base32 26 字符
ULID_RE = re.compile(r"^[0-9A-HJKMNP-TV-Z]{26}$")


class TestGenerateId:
    """generate_id() 函数测试。"""

    def test_no_prefix_returns_pure_ulid(self) -> None:
        """无 prefix 时,返回纯 ULID。"""
        result = generate_id()
        assert ULID_RE.match(result), f"invalid ULID: {result!r}"

    def test_with_prefix_returns_prefixed_ulid(self) -> None:
        """带 prefix 时,返回 `{prefix}_{ulid}`。"""
        result = generate_id("goal")
        assert result.startswith("goal_")
        ulid_part = result.removeprefix("goal_")
        assert ULID_RE.match(ulid_part)

    def test_multiple_calls_yield_unique_ids(self) -> None:
        """多次调用产生不同 ID。"""
        ids = {generate_id("goal") for _ in range(100)}
        assert len(ids) == 100, "duplicate IDs generated"

    def test_ulids_are_monotonically_increasing(self) -> None:
        """ULID 时间戳部分保证单调递增(跨毫秒)。"""
        import time as _time
        ids: list[str] = []
        for _ in range(50):
            ids.append(generate_id())
            _time.sleep(0.001)  # 1ms 间隔保证不同 millisecond
        assert ids == sorted(ids), "ULIDs should be sortable in time order"

    def test_invalid_prefix_raises_value_error(self) -> None:
        """非法 prefix(非 snake_case)抛出 ValueError。"""
        with pytest.raises(ValueError, match="snake_case"):
            generate_id("Goal")  # 大写
        with pytest.raises(ValueError, match="snake_case"):
            generate_id("goal-A")  # 连字符
        with pytest.raises(ValueError, match="snake_case"):
            generate_id("goal name")  # 空格


class TestExtractPrefix:
    """extract_prefix() 函数测试。"""

    def test_known_prefix_extracted(self) -> None:
        """已知 prefix 被正确提取。"""
        assert extract_prefix("goal_01HXYZ...") == "goal"
        assert extract_prefix("plan_01ABC...") == "plan"
        assert extract_prefix("session_01DEF...") == "session"

    def test_no_prefix_returns_none(self) -> None:
        """无下划线时返回 None。"""
        assert extract_prefix("01HXYZ...") is None

    def test_unknown_prefix_returned_anyway(self) -> None:
        """未知 prefix(不在 KNOWN_PREFIXES)仍返回。"""
        # extract_prefix 不强制 KNOWN_PREFIXES,以便支持扩展
        assert extract_prefix("custom_01ABC") == "custom"


class TestNewType:
    """NewType 行为测试。"""

    def test_newtype_is_str_at_runtime(self) -> None:
        """NewType 在运行时是 str(零开销)。"""
        # mypy 会认为 GoalId("goal_01HXYZ") 是 GoalId
        # 运行时它就是 str
        gid: GoalId = GoalId("goal_01HXYZ")
        assert isinstance(gid, str)
        assert gid == "goal_01HXYZ"

    def test_all_id_types_are_compatible(self) -> None:
        """所有 ID 类型都与 str 兼容。"""
        ids = {
            "goal": GoalId("g"),
            "plan": PlanId("p"),
            "action": ActionId("a"),
            "obs": ObservationId("o"),
            "belief": BeliefId("b"),
            "value": ValueId("v"),
            "request": RequestId("r"),
            "constraint": ConstraintId("c"),
            "contract": ContractId("k"),
            "session": SessionId("s"),
            "agent": AgentInstanceId("ai"),
            "op": OperationId("op"),
            "turn": TurnId("t"),
            "task": TaskId("tk"),
            "comp": ComponentId("co"),
            "channel": ChannelId("ch"),
            "sandbox": SandboxId("sb"),
        }
        for kind, id_val in ids.items():
            assert isinstance(id_val, str)


class TestKnownPrefixes:
    """KNOWN_PREFIXES 完整性测试。"""

    def test_known_prefixes_covers_core_entities(self) -> None:
        """KNOWN_PREFIXES 包含核心实体。"""
        expected = {
            "goal",
            "plan",
            "action",
            "obs",
            "belief",
            "value",
            "request",
            "constraint",
            "contract",
            "session",
            "agent",
            "op",
            "turn",
            "task",
            "comp",
            "channel",
            "sandbox",
        }
        assert expected <= KNOWN_PREFIXES


class TestIdRoundTrip:
    """prefix + ID + 提取 round-trip。"""

    @pytest.mark.parametrize("prefix", sorted(KNOWN_PREFIXES))
    def test_round_trip_all_known_prefixes(self, prefix: str) -> None:
        """每个已知 prefix 都能正确 round-trip。"""
        full_id = generate_id(prefix)
        assert extract_prefix(full_id) == prefix