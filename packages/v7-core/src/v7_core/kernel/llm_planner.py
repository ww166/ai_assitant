"""v7 LLM Planner(基于 LiteLLM 真实 LLM 调用)。

替代 MockPlanner,使用真实 LLM 决策下一个 Action。
"""

from __future__ import annotations

import json
from typing import Any

from v7_core.kernel.planner import Planner
from v7_core.kernel.state import KernelState
from v7_core.primitives import Action, ActionType, Plan, RiskLevel
from v7_infra.llm import LLMClient, LLMResponse, LLMRunStats
from v7_shared.ids import generate_id


SYSTEM_PROMPT = """You are v7, an industrial-grade AI agent. Analyze the current state and decide the next action.

Available action types:
- TOOL_CALL: invoke a tool (specify {"tool": "<name>", "args": {...}})
- ASK_USER: ask user for clarification
- SUBGOAL: create sub-goal
- OBSERVE_ONLY: just observe (no action)

Output JSON:
{
  "action_type": "TOOL_CALL|ASK_USER|SUBGOAL|OBSERVE_ONLY",
  "risk_level": "READ|LOCAL_WRITE|REMOTE_WRITE|IRREVERSIBLE",
  "specification": {...},
  "rationale": "why this action"
}

If no action needed (goal achieved), output: {"action_type": null, "rationale": "..."}
"""


class LLMPlanner(Planner):
    """基于 LLM 的 Planner。"""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm = llm_client or LLMClient()
        self._plan_history: list[Plan] = []

    async def next_action(self, state: KernelState) -> Action | None:
        """让 LLM 决策下一个 Action。"""
        # 构建 prompt
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": self._state_to_prompt(state)},
        ]

        response, stats = await self._llm.complete(messages)
        decision = self._parse_response(response.content)

        if decision is None or decision.get("action_type") is None:
            return None

        # 更新 state 的 cost
        state.cost_so_far_usd += stats.cost_usd
        state.tokens_used += stats.total_tokens.total

        return Action(
            id=generate_id("action"),
            plan_step_id=state.plan_id or "main",
            goal_id=state.goal.id,
            type=ActionType(decision["action_type"].lower()),
            specification=decision.get("specification", {}),
            risk_level=RiskLevel(decision.get("risk_level", "read").lower()),
            cost_usd=stats.cost_usd,
            tokens_in=stats.total_tokens.input_tokens,
            tokens_out=stats.total_tokens.output_tokens,
        )

    async def replan(self, state: KernelState) -> Plan | None:
        """让 LLM 重新规划。"""
        messages = [
            {"role": "system", "content": "Re-plan the task based on current state."},
            {"role": "user", "content": self._state_to_prompt(state)},
        ]
        response, _ = await self._llm.complete(messages)
        return Plan(
            id=generate_id("plan"),
            goal_id=state.goal.id,
            steps=[],
            description=f"LLM replan: {response.content[:100]}",
        )

    def _state_to_prompt(self, state: KernelState) -> str:
        """把 state 序列化为 prompt。"""
        return json.dumps(
            {
                "goal": state.goal.description,
                "success_criteria": [
                    c.description for c in state.goal.success_criteria
                ],
                "iterations_used": state.iterations_used,
                "completed_actions": len(state.completed_actions),
                "observations_count": len(state.observations),
                "cost_so_far": state.cost_so_far_usd,
                "last_observation": (
                    state.observations[-1].interpretation
                    if state.observations
                    else None
                ),
            },
            ensure_ascii=False,
            indent=2,
        )

    def _parse_response(self, content: str) -> dict[str, Any] | None:
        """解析 LLM 响应。"""
        # 尝试提取 JSON
        content = content.strip()
        # 处理 markdown code block
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(l for l in lines if not l.startswith("```"))

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # 尝试提取 JSON 子串
            import re

            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    return None
        return None


__all__ = ["LLMPlanner", "SYSTEM_PROMPT"]
