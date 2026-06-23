"""v7 Hook 事件(35 事件 + 6 类型 executor)。"""

from __future__ import annotations

from enum import Enum


class HookEvent(str, Enum):
    """v7 35 事件 + 3 v7 扩展 = 38 事件。"""

    # Session(3)
    SESSION_START = "SessionStart"
    SESSION_END = "SessionEnd"
    SETUP = "Setup"

    # User prompts(3)
    USER_PROMPT_SUBMIT = "UserPromptSubmit"
    USER_PROMPT_EXPANSION = "UserPromptExpansion"
    ELICITATION = "Elicitation"
    ELICITATION_RESULT = "ElicitationResult"

    # Tools(5)
    PRE_TOOL_USE = "PreToolUse"
    PERMISSION_REQUEST = "PermissionRequest"
    PERMISSION_DENIED = "PermissionDenied"
    POST_TOOL_USE = "PostToolUse"
    POST_TOOL_USE_FAILURE = "PostToolUseFailure"
    POST_TOOL_BATCH = "PostToolBatch"

    # Notifications(2)
    NOTIFICATION = "Notification"
    MESSAGE_DISPLAY = "MessageDisplay"

    # Subagents(2)
    SUBAGENT_START = "SubagentStart"
    SUBAGENT_STOP = "SubagentStop"

    # Tasks(2)
    TASK_CREATED = "TaskCreated"
    TASK_COMPLETED = "TaskCompleted"

    # Lifecycle(2)
    STOP = "Stop"
    STOP_FAILURE = "StopFailure"

    # Multi-agent(2)
    TEAMMATE_IDLE = "TeammateIdle"
    PRE_COMPACT = "PreCompact"
    POST_COMPACT = "PostCompact"

    # Config(3)
    INSTRUCTIONS_LOADED = "InstructionsLoaded"
    CONFIG_CHANGE = "ConfigChange"
    CWD_CHANGED = "CwdChanged"

    # Files(2)
    FILE_CHANGED = "FileChanged"
    WORKTREE_CREATE = "WorktreeCreate"
    WORKTREE_REMOVE = "WorktreeRemove"

    # v7 扩展(6)
    BELIEF_UPDATED = "BeliefUpdated"
    CONSTRAINT_VIOLATED = "ConstraintViolated"
    GOAL_ACHIEVED = "GoalAchieved"
    DEADLOCK_DETECTED = "DeadlockDetected"
    SUPERVISOR_INTERVENTION = "SupervisorIntervention"
    HOOK_TEST_RUN = "HookTestRun"

    # Errors(2)
    ERROR_OCCURRED = "ErrorOccurred"
    ERROR_RESOLVED = "ErrorResolved"


# 总数:3+4+6+2+2+2+2+3+3+6+2 = 35 + 3 = 38 事件
ALL_HOOK_EVENTS = frozenset(HookEvent)


class HookType(str, Enum):
    """Hook 执行器类型。"""

    COMMAND = "command"
    HTTP = "http"
    PROMPT = "prompt"
    PYTHON = "python"
    WEBHOOK = "webhook"
    AGENT = "agent"


__all__ = ["HookEvent", "HookType", "ALL_HOOK_EVENTS"]