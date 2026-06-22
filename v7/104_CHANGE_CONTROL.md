# 104 · 变更控制(Change Control)

> v7 变更控制 first-class 实施 PMP 基线管理与变更流程,直接解决"需求理解经常出现偏差"问题。

---

## 一、变更控制定义

### 1.1 经典 PMP Change Control

```
1. 识别变更(Identify)
2. 评估影响(Assess Impact)
3. 提交 CCB(Change Control Board)审批
4. 批准/拒绝(Approve/Reject)
5. 实施变更(Implement)
6. 验证变更(Verify)
7. 更新基线(Update Baseline)
```

### 1.2 v7 与经典的区别

| 维度 | 经典 PMP | v7 |
|------|---------|-----|
| 变更来源 | 人 | 人 + AI 推断 + Drift |
| 评估速度 | 天 | 秒 |
| CCB 决策 | 会议 | 自动 + 升级 |
| 实施 | 人工 | 自动 + 监督 |

---

## 二、Baseline(基线)

### 2.1 Baseline 定义

```python
@dataclass
class Baseline:
    """v7 项目基线。"""
    
    id: BaselineId
    project_id: ProjectId
    version: int                                   # 1, 2, 3...
    
    # 三类基线
    scope_baseline: ScopeBaseline                  # 范围(WBS)
    schedule_baseline: ScheduleBaseline            # 进度
    cost_baseline: CostBaseline                    # 成本
    
    # 状态
    status: Literal['draft', 'approved', 'superseded', 'archived']
    
    # 时间
    created_at: datetime
    approved_at: datetime | None
    approved_by: ComponentId | None
    
    # 关联
    charter_id: ProjectCharterId
    change_log: list[ChangeId]

@dataclass
class ScopeBaseline:
    """范围基线(WBS 快照)。"""
    
    wbs_snapshot: dict[WBSNodeId, WBSNode]
    deliverables: list[Deliverable]
    exclusions: list[str]
    
    # Acceptance criteria
    acceptance_criteria: list[AcceptanceCriterion]

@dataclass
class ScheduleBaseline:
    """进度基线。"""
    
    milestones: list[Milestone]
    gantt_chart: GanttChart
    critical_path: list[WBSNodeId]
    baseline_finish_date: datetime
    
@dataclass
class CostBaseline:
    """成本基线。"""
    
    budget_by_phase: dict[str, float]
    budget_by_category: dict[str, float]
    cost_breakdown: list[CostItem]
    total_budget: float
    contingency: float
```

---

## 三、变更请求(Change Request)

### 3.1 Schema

```python
@dataclass
class ChangeRequest:
    """v7 变更请求。"""
    
    id: ChangeRequestId
    project_id: ProjectId
    
    # 内容
    title: str
    description: str
    reason: str                                    # 为什么变更
    
    # 类别
    category: Literal[
        'scope_change',           # 范围
        'schedule_change',        # 进度
        'cost_change',            # 成本
        'quality_change',         # 质量
        'risk_change',            # 风险
        'requirement_change',     # 需求(我设计)
    ]
    
    # 影响分析
    impact: ChangeImpact
    
    # 来源
    source: Literal['user', 'agent', 'drift_detected', 'risk_triggered', 'change_control']
    triggered_by: ChangeTrigger | None
    
    # 状态
    status: ChangeStatus                           # submitted|analyzing|pending_approval|approved|rejected|implementing|verified|closed
    
    # 审批
    submitted_by: ComponentId
    submitted_at: datetime
    
    # CCB 决策
    ccb_decision: CCBDecision | None
    
    # 实施
    implementation: ChangeImplementation | None
    
    # 元数据
    attachments: list[AttachmentRef]
```

### 3.2 影响分析

```python
@dataclass
class ChangeImpact:
    """v7 变更影响分析。"""
    
    # 范围影响
    scope_delta: list[WBSNodeChange]               # 增/删/改的 WBS 节点
    new_requirements: list[RequirementId]
    removed_requirements: list[RequirementId]
    modified_requirements: list[RequirementChange]
    
    # 进度影响
    schedule_delta_days: float                     # +或-
    new_critical_path: list[WBSNodeId]
    affected_milestones: list[MilestoneId]
    
    # 成本影响
    cost_delta_usd: float                          # +或-
    new_total_budget: float
    
    # 质量影响
    quality_impact: Literal['improved', 'neutral', 'degraded']
    
    # 风险影响
    new_risks: list[RiskId]
    removed_risks: list[RiskId]
    modified_risks: list[RiskChange]
    
    # 资源影响
    resource_changes: list[ResourceChange]
    
    # 综合评估
    overall_impact: Literal['low', 'medium', 'high', 'critical']
    recommendation: Literal['approve', 'reject', 'modify', 'defer']
    rationale: str
```

### 3.3 自动影响分析

```python
class ChangeImpactAnalyzer:
    """v7 变更影响分析器。"""
    
    async def analyze(
        self,
        change: ChangeRequest,
        baseline: Baseline,
        wbs: WBS,
        schedule: Schedule,
        risks: list[Risk],
    ) -> ChangeImpact:
        """自动分析变更影响。"""
        
        impact = ChangeImpact()
        
        # 1. 范围影响
        impact.scope_delta = self._compute_scope_delta(change, wbs)
        impact.new_requirements = self._extract_new_requirements(change)
        impact.removed_requirements = self._extract_removed_requirements(change)
        
        # 2. 进度影响(CPM 重算)
        if impact.scope_delta:
            new_wbs = self._apply_wbs_change(wbs, impact.scope_delta)
            new_critical_path = compute_critical_path(new_wbs)
            impact.new_critical_path = new_critical_path
            impact.schedule_delta_days = self._compute_schedule_delta(
                schedule, new_critical_path
            )
        
        # 3. 成本影响
        impact.cost_delta_usd = self._compute_cost_delta(impact.scope_delta, wbs)
        impact.new_total_budget = baseline.cost_baseline.total_budget + impact.cost_delta_usd
        
        # 4. 风险影响
        impact.new_risks, impact.removed_risks, impact.modified_risks = self._compute_risk_delta(
            change, risks
        )
        
        # 5. 综合评估
        impact.overall_impact = self._assess_overall(impact)
        impact.recommendation = await self._recommend(impact)
        
        return impact
```

---

## 四、CCB(Change Control Board)

### 4.1 CCB 角色

```python
class CCBDecision(BaseModel):
    """CCB 决策。"""
    
    decision: Literal['approved', 'rejected', 'modified', 'deferred']
    
    decided_by: ComponentId                        # 谁决策
    decided_at: datetime
    
    rationale: str
    
    # 修改后的变更(若 decision=modified)
    modified_change: ChangeRequest | None
    
    # 条件(若有)
    conditions: list[str]
    
    # 后续行动
    follow_up_actions: list[ActionId]
```

### 4.2 自动 CCB

```python
class AutoCCB:
    """v7 自动 CCB(基于规则的预审)。"""
    
    # 自动批准规则
    AUTO_APPROVE_RULES = [
        # 低影响 + 低成本 + 小范围
        lambda impact: impact.overall_impact == 'low' and 
                       abs(impact.cost_delta_usd) < 100 and 
                       impact.schedule_delta_days < 1,
    ]
    
    # 自动拒绝规则
    AUTO_REJECT_RULES = [
        # critical 影响 + 触及伦理
        lambda impact, change: impact.overall_impact == 'critical' and 
                               change.category == 'requirement_change' and
                               change.involves_ethics,
    ]
    
    async def evaluate(
        self,
        change: ChangeRequest,
        impact: ChangeImpact,
    ) -> CCBDecision:
        """评估变更。"""
        
        # 1. 自动批准检查
        for rule in self.AUTO_APPROVE_RULES:
            if rule(impact):
                return CCBDecision(
                    decision='approved',
                    decided_by='auto_ccb',
                    decided_at=utcnow(),
                    rationale='meets auto-approve criteria',
                )
        
        # 2. 自动拒绝检查
        for rule in self.AUTO_REJECT_RULES:
            if rule(impact, change):
                return CCBDecision(
                    decision='rejected',
                    decided_by='auto_ccb',
                    decided_at=utcnow(),
                    rationale='violates policy',
                )
        
        # 3. 否则升级到用户
        return CCBDecision(
            decision='deferred',
            decided_by='auto_ccb',
            decided_at=utcnow(),
            rationale='requires human approval',
            conditions=['user_approval_required'],
        )
```

### 4.3 升级路径

```
Auto CCB
    ↓ (未自动决定)
[CCB Member 1] (Orchestrator Agent)
    ↓ (不同意)
[CCB Member 2] (Senior Supervisor)
    ↓ (不同意)
[User]
    ↓ (最终决定)
```

---

## 五、变更实施

### 5.1 实施流程

```python
class ChangeImplementer:
    """v7 变更实施器。"""
    
    async def implement(self, change: ChangeRequest, decision: CCBDecision) -> ChangeImplementation:
        """实施变更。"""
        
        if decision.decision == 'rejected':
            return ChangeImplementation(status='skipped', reason='rejected')
        
        implementation = ChangeImplementation(
            change_id=change.id,
            started_at=utcnow(),
            actions=[],
            status='in_progress',
        )
        
        try:
            # 1. 应用 WBS 变更
            for delta in change.impact.scope_delta:
                await self._apply_wbs_delta(delta)
            
            # 2. 应用 Requirement 变更(触发 I-12)
            for new_req in change.impact.new_requirements:
                await propagate_constraints(NewRequirementEvent(new_req))
            for removed in change.impact.removed_requirements:
                await propagate_constraints(RemovedRequirementEvent(removed))
            
            # 3. 更新 Schedule
            await self._update_schedule(change)
            
            # 4. 更新 Budget
            await self._update_budget(change)
            
            # 5. 通知相关方
            await self._notify_stakeholders(change)
            
            implementation.status = 'completed'
            implementation.completed_at = utcnow()
        
        except Exception as e:
            implementation.status = 'failed'
            implementation.error = str(e)
            
            # 回滚(若可能)
            await self._rollback(change)
        
        return implementation
```

### 5.2 回滚

```python
class ChangeRollback:
    """v7 变更回滚。"""
    
    async def rollback(self, change: ChangeRequest) -> RollbackResult:
        """回滚变更。"""
        
        # 1. 找到变更前的 checkpoint
        checkpoint = await find_pre_change_checkpoint(change)
        
        # 2. 恢复
        await restore_from_checkpoint(checkpoint)
        
        # 3. 通知
        await notify_stakeholders(f'change {change.id} rolled back')
        
        return RollbackResult(success=True)
```

---

## 六、变更验证

```python
class ChangeVerifier:
    """v7 变更验证器。"""
    
    async def verify(
        self,
        change: ChangeRequest,
        implementation: ChangeImplementation,
    ) -> ChangeVerification:
        """验证变更是否达到预期。"""
        
        # 1. 验收标准检查
        acceptance_results = []
        for criterion in change.acceptance_criteria:
            result = await evaluate_criterion(criterion)
            acceptance_results.append(result)
        
        # 2. 影响对比(预期 vs 实际)
        impact_comparison = {
            'predicted_cost_delta': change.impact.cost_delta_usd,
            'actual_cost_delta': compute_actual_cost_delta(change),
            'predicted_schedule_delta': change.impact.schedule_delta_days,
            'actual_schedule_delta': compute_actual_schedule_delta(change),
        }
        
        # 3. 利益相关者反馈
        feedback = await collect_stakeholder_feedback(change)
        
        # 4. 综合判定
        overall_passed = all(r.passed for r in acceptance_results)
        
        return ChangeVerification(
            change_id=change.id,
            passed=overall_passed,
            acceptance_results=acceptance_results,
            impact_comparison=impact_comparison,
            feedback=feedback,
        )
```

---

## 七、Change Log

```python
@dataclass
class ChangeLog:
    """v7 变更日志(完整审计)。"""
    
    project_id: ProjectId
    changes: list[ChangeRequest]
    
    # 索引
    by_status: dict[ChangeStatus, list[ChangeRequestId]]
    by_category: dict[str, list[ChangeRequestId]]
    
    # 统计
    total_changes: int
    approved: int
    rejected: int
    pending: int
    
    # 元数据
    created_at: datetime
    last_updated: datetime
```

---

## 八、基线更新

```python
class BaselineManager:
    """v7 基线管理器。"""
    
    async def update_baseline(
        self,
        project_id: ProjectId,
        reason: str,
    ) -> Baseline:
        """创建新基线。"""
        
        old_baseline = await self.get_current_baseline(project_id)
        
        # 1. 快照当前状态
        new_baseline = Baseline(
            id=BaselineId(ulid()),
            project_id=project_id,
            version=old_baseline.version + 1,
            scope_baseline=await self._snapshot_scope(),
            schedule_baseline=await self._snapshot_schedule(),
            cost_baseline=await self._snapshot_cost(),
            status='draft',
            created_at=utcnow(),
        )
        
        # 2. 关联变更
        new_baseline.change_log = await self._get_changes_since(old_baseline)
        
        # 3. 批准流程
        await self._submit_for_approval(new_baseline)
        
        return new_baseline
```

---

## 九、与 v7 不变量集成

| 不变量 | 与 Change Control 关系 |
|--------|----------------------|
| I-8 需求一致 | 变更前必须检查一致性 |
| I-9 任务活性 | 变更不应破坏 in-progress 任务 |
| I-12 约束传播 | 变更触发 propagation |
| I-3 可重放 | 变更可回滚到基线 |

---

## 十、案例研究:电商系统需求变更

```
场景: 用户要求增加"微信支付"集成

Change Request:
- Title: 增加微信支付集成
- Category: scope_change + requirement_change
- Description: 在现有 Stripe 支付基础上,增加微信支付支持
- Reason: 业务扩张,服务中国客户

影响分析:
- Scope: 新增 WBS 1.7 微信支付集成(3 个 work package)
- Schedule: +10 天
- Cost: +$8K(微信 API 接入 + 测试)
- Risks: 新增 R-微信 API 不稳定(P=0.3, I=0.7)
- Overall: HIGH

CCB 决策: 批准(条件: 用户接受延期 + 增费)

实施:
1. WBS: 添加 1.7 子节点
2. Schedule: 关键路径延长 10 天
3. Budget: 总预算 +$8K
4. 新 Risk 加入 register
5. 通知所有 stakeholders

验证:
- 微信支付可用
- 测试通过
- 实际延期 9 天(略好于预期)
- 实际增费 $7.5K(略好于预期)

Lessons Learned:
- L1: "支付集成预留 2-3 周"
- L2: "提前评估第三方 API 稳定性"
```

---

## 十一、反思

**反思 1**:自动化程度
- 自动 CCB 适合低风险变更
- 关键变更必须人工

**反思 2**:变更频度
- AI 项目需求变更频繁
- 自动化加速,但需纪律

**反思 3**:基线稳定性
- 基线更新太频繁 → 失去基线意义
- v7 默认 1 周或 5 次变更才更新

**反思 4**:与 Drift Detection 集成
- Drift 是特殊变更(自动检测)
- v7 把 drift 转 change request

---

> **下一篇**:[110_FAILURE_MODES.md](./110_FAILURE_MODES.md) — 失败模式分析(FMEA)