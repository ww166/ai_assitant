"""v7 MessageType + Message(50+ 类型)。

对齐 Claude Code 35 Hook 事件 + v7 扩展 15 事件。
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import generate_id


class MessageType(str, Enum):
    """v7 消息类型(50+)。"""

    # --- Kernel / Goal ---
    GOAL_SUBMITTED = "goal_submitted"
    GOAL_ACTIVATED = "goal_activated"
    GOAL_ACHIEVED = "goal_achieved"
    GOAL_FAILED = "goal_failed"
    GOAL_ABANDONED = "goal_abandoned"

    # --- Plan ---
    PLAN_DRAFTED = "plan_drafted"
    PLAN_APPROVED = "plan_approved"
    PLAN_REPLANNING = "plan_replanning"

    # --- Action ---
    ACTION_PENDING = "action_pending"
    ACTION_RUNNING = "action_running"
    ACTION_COMPLETED = "action_completed"
    ACTION_FAILED = "action_failed"
    ACTION_DENIED = "action_denied"

    # --- Observation ---
    OBSERVATION_RECORDED = "observation_recorded"

    # --- Belief ---
    BELIEF_UPDATED = "belief_updated"
    BELIEF_CONTRADICTED = "belief_contradicted"
    BELIEF_DECAYED = "belief_decayed"

    # --- Constraint ---
    CONSTRAINT_DECLARED = "constraint_declared"
    CONSTRAINT_VIOLATED = "constraint_violated"
    CONSTRAINT_PROPAGATED = "constraint_propagated"
    CONSTRAINT_RESOLVED = "constraint_resolved"

    # --- Supervisor ---
    SUPERVISOR_VIOLATION = "supervisor_violation"
    SUPERVISOR_INTERVENTION = "supervisor_intervention"
    SUPERVISOR_ESCALATION = "supervisor_escalation"

    # --- Multi-Agent ---
    CNP_ANNOUNCEMENT = "cnp_announcement"
    CNP_BID = "cnp_bid"
    CNP_AWARD = "cnp_award"
    CNP_REPORT = "cnp_report"
    AUCTION_BID = "auction_bid"
    AUCTION_AWARD = "auction_award"
    CONSENSUS_PROPOSE = "consensus_propose"
    CONSENSUS_VOTE = "consensus_vote"
    CONSENSUS_DECIDE = "consensus_decide"
    DELEGATE_INVOKE = "delegate_invoke"
    DELEGATE_RESULT = "delegate_result"
    KANBAN_CLAIM = "kanban_claim"
    KANBAN_COMPLETE = "kanban_complete"
    CRON_TRIGGER = "cron_trigger"

    # --- Channels ---
    CHANNEL_RECEIVED = "channel_received"
    CHANNEL_SENT = "channel_sent"

    # --- Hooks ---
    HOOK_PRE_TOOL_USE = "hook_pre_tool_use"
    HOOK_POST_TOOL_USE = "hook_post_tool_use"
    HOOK_POST_TOOL_USE_FAILURE = "hook_post_tool_use_failure"
    HOOK_NOTIFICATION = "hook_notification"
    HOOK_STOP = "hook_stop"
    HOOK_SUBAGENT_START = "hook_subagent_start"
    HOOK_SUBAGENT_STOP = "hook_subagent_stop"
    HOOK_TASK_CREATED = "hook_task_created"
    HOOK_TASK_COMPLETED = "hook_task_completed"
    HOOK_USER_PROMPT_SUBMIT = "hook_user_prompt_submit"

    # --- Errors ---
    ERROR_RAISED = "error_raised"
    ERROR_RECOVERED = "error_recovered"

    # --- Misc ---
    HEARTBEAT = "heartbeat"
    CHECKPOINT = "checkpoint"


class Message(BaseModel):
    """v7 通用消息。"""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: generate_id("msg"))
    type: MessageType
    sender: str
    recipient: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: Any = Field(default_factory=lambda: __import__("datetime").datetime.utcnow())


__all__ = ["MessageType", "Message"]