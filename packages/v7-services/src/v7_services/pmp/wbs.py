"""v7 PMP — WBS + RACI + Risk Register + Change Control。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class WBSNode:
    """WBS 节点(Work Breakdown Structure)。"""

    id: str
    name: str
    description: str = ""

    parent_id: str | None = None
    children: list[str] = field(default_factory=list)

    estimated_hours: float = 0.0
    actual_hours: float = 0.0

    status: str = "pending"  # pending | in_progress | done | blocked
    assigned_to: str | None = None

    # 时间
    start_date: datetime | None = None
    end_date: datetime | None = None
    due_date: datetime | None = None


@dataclass
class WBS:
    """WBS 树。"""

    root_id: str
    nodes: dict[str, WBSNode] = field(default_factory=dict)

    def add_node(self, node: WBSNode, parent_id: str | None = None) -> None:
        """添加节点。"""
        self.nodes[node.id] = node
        if parent_id and parent_id in self.nodes:
            node.parent_id = parent_id
            self.nodes[parent_id].children.append(node.id)


@dataclass
class RACI:
    """RACI 责任分配。"""

    task_id: str
    responsible: str  # 执行
    accountable: str  # 最终负责
    consulted: list[str] = field(default_factory=list)  # 咨询
    informed: list[str] = field(default_factory=list)  # 知情


class RACIMatrix:
    """RACI 矩阵。"""

    def __init__(self) -> None:
        self._entries: dict[str, RACI] = {}

    def set(self, raci: RACI) -> None:
        self._entries[raci.task_id] = raci

    def get(self, task_id: str) -> RACI | None:
        return self._entries.get(task_id)

    def get_tasks_for_person(self, person: str, role: str) -> list[str]:
        """查询某人在某 role 下的所有 task。"""
        results = []
        for task_id, raci in self._entries.items():
            if role == "responsible" and raci.responsible == person:
                results.append(task_id)
            elif role == "accountable" and raci.accountable == person:
                results.append(task_id)
            elif role == "consulted" and person in raci.consulted:
                results.append(task_id)
            elif role == "informed" and person in raci.informed:
                results.append(task_id)
        return results


@dataclass
class RiskItem:
    """风险条目。"""

    id: str
    name: str
    probability: float  # 0-1
    impact: float  # 0-1

    # FMEA
    severity: int = 1
    occurrence: int = 1
    detectability: int = 1  # 越低越容易检测
    rpn: int = 0  # Risk Priority Number = S * O * D

    # 缓解
    mitigation: str = ""
    owner: str | None = None

    # 状态
    status: str = "open"  # open | mitigated | closed | accepted

    def compute_rpn(self) -> int:
        """计算 RPN。"""
        self.rpn = self.severity * self.occurrence * self.detectability
        return self.rpn

    @property
    def score(self) -> float:
        """综合评分(probability * impact)。"""
        return self.probability * self.impact


class RiskRegister:
    """v7 Risk Register。"""

    def __init__(self) -> None:
        self._risks: dict[str, RiskItem] = {}

    def add(self, risk: RiskItem) -> None:
        risk.compute_rpn()
        self._risks[risk.id] = risk

    def get(self, risk_id: str) -> RiskItem | None:
        return self._risks.get(risk_id)

    def high_risks(self, threshold: float = 0.5) -> list[RiskItem]:
        """高分险项。"""
        return [r for r in self._risks.values() if r.score >= threshold]

    def monte_carlo_expected_loss(self, iterations: int = 1000) -> float:
        """Monte Carlo 模拟(简化):期望损失 = Σ p_i × impact_i × value。"""
        # 简化:实际应采样分布
        return sum(r.probability * r.impact for r in self._risks.values())


@dataclass
class ChangeRequest:
    """变更请求。"""

    id: str
    title: str
    description: str

    # 影响
    affected_scope: list[str] = field(default_factory=list)
    cost_impact_usd: float = 0.0
    schedule_impact_days: int = 0

    # 审批
    status: str = "draft"  # draft | submitted | approved | rejected | implemented
    approver: str | None = None

    # Baseline(变更前)
    baseline_version: str = "1.0"

    # 时间
    created_at: datetime = field(default_factory=lambda: datetime.utcnow())
    approved_at: datetime | None = None
    implemented_at: datetime | None = None


class ChangeControlBoard:
    """v7 变更控制委员会(CCB)。"""

    def __init__(self) -> None:
        self._requests: dict[str, ChangeRequest] = {}
        self._baselines: dict[str, str] = {}  # version -> checksum

    def submit(self, request: ChangeRequest) -> None:
        """提交变更请求。"""
        request.status = "submitted"
        self._requests[request.id] = request

    def approve(self, request_id: str, approver: str) -> bool:
        """审批变更。"""
        request = self._requests.get(request_id)
        if request is None or request.status != "submitted":
            return False
        request.status = "approved"
        request.approver = approver
        request.approved_at = datetime.utcnow()
        return True

    def implement(self, request_id: str) -> bool:
        """实施变更(创建新 baseline)。"""
        request = self._requests.get(request_id)
        if request is None or request.status != "approved":
            return False
        request.status = "implemented"
        request.implemented_at = datetime.utcnow()
        # 新 baseline
        new_version = f"{float(request.baseline_version) + 0.1:.1f}"
        self._baselines[new_version] = f"baseline-{new_version}"
        return True

    def set_baseline(self, version: str, checksum: str) -> None:
        self._baselines[version] = checksum


__all__ = [
    "WBS",
    "WBSNode",
    "RACI",
    "RACIMatrix",
    "RiskItem",
    "RiskRegister",
    "ChangeRequest",
    "ChangeControlBoard",
]