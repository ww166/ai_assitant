# 34 · Contract Net Protocol(任务分配协议)

> **v7 核心创新**——形式化的多 Agent 任务分配协议。源自 Smith 1980 的 Contract Net Protocol,适配 LLM Agent 场景。

---

## 一、为什么需要 Contract Net

### 1.1 多 Agent 任务分配的挑战

当一个 Agent 需要把子任务分配给其他 Agent 时:
- 不知道哪个 Agent 最适合
- 不确定 Agent 当前负载
- 需要协商而非强分配
- 需要追踪承诺

### 1.2 Contract Net Protocol (CNP)

Smith (1980) "The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver":
- **Manager**:发布任务的 Agent
- **Contractor**:接受任务的 Agent
- **Announcement**:任务公告
- **Bid**:投标
- **Award**:中标
- **Reporting**:报告

### 1.3 v7 CNP 改进

- 加入 LLM 评估
- 加入 Belief / Constraint 上下文
- 加入 Supervisor 监督
- 加入失败重试
- 加入 Deadline

---

## 二、CNP 协议阶段

```
Phase 1: Announcement(公告)
    Manager 向所有 Contractor 发布任务公告
    ↓
Phase 2: Bidding(投标)
    Contractor 评估后投标
    ↓
Phase 3: Awarding(中标)
    Manager 选最优 Contractor,签 Contract
    ↓
Phase 4: Execution(执行)
    Contractor 执行,Manager 监控
    ↓
Phase 5: Reporting(报告)
    Contractor 报告结果
    ↓
Phase 6: Confirmation(确认)
    Manager 验收,Contract fulfilled
```

---

## 三、Phase 1: Announcement

### 3.1 公告消息

```python
@dataclass(frozen=True)
class TaskAnnouncement:
    """v7 任务公告。"""
    
    id: AnnouncementId                            # ULID
    
    # 任务内容
    task_description: str
    task_spec: TaskSpec                           # 详见 §3.2
    
    # 要求
    required_capabilities: list[Capability]
    required_skills: list[SkillId]
    min_confidence: float
    
    # 时间
    announcement_time: datetime
    bid_deadline: datetime                        # 投标截止
    completion_deadline: datetime                 # 完成截止
    
    # 奖励
    reward: Reward | None                          # 可选
    
    # 元数据
    issuer: AgentId
    priority: float
    
    # 选择策略(给 Contractor 提示)
    selection_criteria: list[SelectionCriterion]

@dataclass
class TaskSpec:
    """任务规格。"""
    
    type: TaskType
    inputs: dict                                  # 输入参数
    constraints: list[ConstraintId]                # 关联约束
    success_criteria: list[AcceptanceCriterion]
    
    # 预算
    cost_budget_usd: float | None
    wall_clock_seconds: int | None

@dataclass(frozen=True)
class SelectionCriterion:
    """选择标准。"""
    
    name: str                                     # "lowest_cost", "fastest", "highest_quality"
    weight: float
    description: str
```

### 3.2 公告广播

```python
class ContractNetManager:
    """CNP Manager。"""
    
    async def announce(
        self,
        task_spec: TaskSpec,
        target_contractors: list[AgentId] | None = None,
    ) -> TaskAnnouncement:
        """发布任务公告。"""
        
        announcement = TaskAnnouncement(
            id=AnnouncementId(ulid()),
            task_spec=task_spec,
            announcement_time=utcnow(),
            bid_deadline=utcnow() + timedelta(seconds=300),
            completion_deadline=utcnow() + timedelta(seconds=3600),
            issuer=self.agent_id,
        )
        
        # 广播(目标列表 or 所有)
        recipients = target_contractors or self.registry.all_agents()
        
        for contractor_id in recipients:
            await bus.send(contractor_id, Message(
                type=MessageType.CNP_ANNOUNCEMENT,
                payload=announcement.model_dump(),
            ))
        
        return announcement
```

---

## 四、Phase 2: Bidding

### 4.1 投标评估

每个 Contractor 收到公告后:

```python
class ContractNetContractor:
    """CNP Contractor。"""
    
    async def evaluate_announcement(
        self,
        announcement: TaskAnnouncement,
    ) -> Bid | None:
        """评估并投标。"""
        
        # 1. 检查能力匹配
        if not self.has_capabilities(announcement.required_capabilities):
            return None  # 不投标
        
        # 2. 检查当前负载
        if self.is_overloaded(announcement):
            return None
        
        # 3. 估算成本与时间
        estimate = await self.estimate(announcement.task_spec)
        
        # 4. 评估成功概率
        confidence = await self.estimate_success_probability(announcement)
        
        # 5. 决定是否投标
        if confidence < announcement.min_confidence:
            return None
        
        return Bid(
            id=BidId(ulid()),
            announcement_id=announcement.id,
            contractor_id=self.agent_id,
            estimated_cost=estimate.cost_usd,
            estimated_duration=estimate.duration_seconds,
            confidence=confidence,
            approach_summary=await self.summarize_approach(announcement),
            constraints_accepted=announcement.task_spec.constraints,
            timestamp=utcnow(),
        )
    
    async def submit_bid(self, bid: Bid) -> None:
        """提交投标。"""
        await bus.send(bid.announcement_id.issuer, Message(
            type=MessageType.CNP_BID,
            payload=bid.model_dump(),
        ))
```

### 4.2 Bid Schema

```python
@dataclass(frozen=True)
class Bid:
    """v7 投标。"""
    
    id: BidId                                     # ULID
    announcement_id: AnnouncementId
    contractor_id: AgentId
    
    # 估算
    estimated_cost_usd: float
    estimated_duration_seconds: int
    confidence: float                             # 0.0-1.0
    
    # 方案
    approach_summary: str                         # 简短方案描述
    alternative_approaches: list[str]              # 备选
    
    # 接受约束
    constraints_accepted: list[ConstraintId]
    
    # 时间
    timestamp: datetime
    valid_until: datetime                         # 投标有效期
    
    # 元数据
    metadata: dict
```

---

## 五、Phase 3: Awarding(中标选择)

### 5.1 选择策略

```python
class AwardSelector:
    """v7 中标选择器。"""
    
    def select(
        self,
        announcement: TaskAnnouncement,
        bids: list[Bid],
        criteria: list[SelectionCriterion],
    ) -> Bid | None:
        """根据选择标准选最优 bid。"""
        
        if not bids:
            return None
        
        # 评分
        scored_bids = []
        for bid in bids:
            score = self._score(bid, criteria)
            scored_bids.append((score, bid))
        
        # 排序
        scored_bids.sort(key=lambda x: x[0], reverse=True)
        
        return scored_bids[0][1] if scored_bids else None
    
    def _score(self, bid: Bid, criteria: list[SelectionCriterion]) -> float:
        """计算 bid 的综合分。"""
        total_score = 0.0
        total_weight = 0.0
        
        for c in criteria:
            if c.name == 'lowest_cost':
                # 假设 cost 越低分越高(需归一化)
                ...
            elif c.name == 'fastest':
                # 假设 duration 越短分越高
                ...
            elif c.name == 'highest_confidence':
                score = bid.confidence
                ...
            elif c.name == 'best_approach':
                # 用 LLM 评估 approach_summary
                ...
            
            total_score += c.weight * score
            total_weight += c.weight
        
        return total_score / total_weight if total_weight > 0 else 0.0
```

### 5.2 中标与签约

```python
async def award(
    self,
    announcement: TaskAnnouncement,
    winning_bid: Bid,
) -> Contract:
    """中标并签 Contract。"""
    
    # 创建 Contract
    contract = Contract(
        id=ContractId(ulid()),
        parties=[announcement.issuer, winning_bid.contractor_id],
        terms=[
            ContractTerm(
                id=TermId(ulid()),
                description='Execute task per spec',
                obligation='must',
                preconditions=[],
                postconditions=announcement.task_spec.success_criteria,
                deadline=announcement.completion_deadline,
                breach_consequence='penalty',
            ),
        ],
        created_at=utcnow(),
        expires_at=announcement.completion_deadline,
        status=ContractStatus.ACTIVE,
        goal_ids=[announcement.task_spec.goal_id] if announcement.task_spec.goal_id else [],
    )
    
    # 持久化
    await contract_store.save(contract)
    
    # 通知中标
    await bus.send(winning_bid.contractor_id, Message(
        type=MessageType.CNP_AWARD,
        payload=ContractAward(
            contract=contract,
            announcement=announcement,
            bid=winning_bid,
        ).model_dump(),
    ))
    
    # 通知未中标(礼貌)
    for bid in bids:
        if bid.id != winning_bid.id:
            await bus.send(bid.contractor_id, Message(
                type=MessageType.CNP_REJECT,
                payload={'announcement_id': announcement.id, 'reason': 'not_selected'},
            ))
    
    return contract
```

---

## 六、Phase 4: Execution

### 6.1 Contractor 执行

```python
async def execute_contract(contract: Contract) -> TaskResult:
    """执行 contract 任务。"""
    
    # 1. 创建子 session(隔离)
    sub_session = await self.harness.create_session(
        name=f"contract_{contract.id}",
        inherit_constraints=False,                 # 隔离
    )
    
    # 2. 执行任务
    result = await sub_session.execute_task(
        task_spec=contract.goal_ids[0].task_spec,
    )
    
    # 3. 持续报告进度
    async def report_progress():
        while not result.done:
            await bus.send(contract.parties[0], Message(
                type=MessageType.CNP_REPORT,
                payload=ProgressReport(
                    contract_id=contract.id,
                    progress=result.progress,
                    timestamp=utcnow(),
                ).model_dump(),
            ))
            await asyncio.sleep(30)
    
    asyncio.create_task(report_progress())
    
    return result
```

---

## 七、Phase 5: Reporting

```python
@dataclass(frozen=True)
class TaskReport:
    """v7 任务报告。"""
    
    id: ReportId
    contract_id: ContractId
    contractor_id: AgentId
    
    # 结果
    task_result: TaskResult
    success: bool
    
    # 度量
    actual_cost_usd: float
    actual_duration_seconds: int
    artifacts: list[ArtifactRef]
    
    # 时间
    timestamp: datetime
    
    # 备注
    notes: str | None
```

---

## 八、Phase 6: Confirmation

```python
async def confirm_completion(
    self,
    contract: Contract,
    report: TaskReport,
) -> ContractStatus:
    """验收 contract 履行。"""
    
    # 1. 验证 success criteria
    validation = await validate_task(
        spec=contract.terms[0].postconditions,
        result=report.task_result,
    )
    
    if validation.all_passed:
        # 更新 contract 为 fulfilled
        contract = contract.update(status=ContractStatus.FULFILLED)
        await contract_store.save(contract)
        
        return ContractStatus.FULFILLED
    
    else:
        # 处理失败
        breach = ContractBreach(
            contract_id=contract.id,
            term_id=contract.terms[0].id,
            breaching_party=contract.parties[1],  # contractor
            timestamp=utcnow(),
            reason=validation.failures,
            consequence_triggered=True,
        )
        contract = contract.update(
            status=ContractStatus.BREACHED,
            breach_history=[*contract.breach_history, breach],
        )
        await contract_store.save(contract)
        
        # 触发后果
        await execute_consequence(breach)
        
        return ContractStatus.BREACHED
```

---

## 九、CNP 在 v7 中的集成

### 9.1 与 Orchestrator 集成

```python
class OrchestratorAgent:
    """v7 Orchestrator Agent(用 CNP 分配任务)。"""
    
    async def orchestrate(
        self,
        goal: Goal,
        workers: list[AgentId],
    ) -> Goal:
        """用 CNP 编排目标。"""
        
        # 1. 分解 goal 为子任务
        subtasks = await self.decompose(goal)
        
        # 2. 每个子任务走 CNP
        contracts = []
        for subtask in subtasks:
            announcement = await self.announce(subtask, target=workers)
            bids = await self.collect_bids(announcement, timeout=300)
            winning_bid = self.select_winner(announcement, bids)
            
            if winning_bid:
                contract = await self.award(announcement, winning_bid)
                contracts.append(contract)
            else:
                # 无中标 → fallback 到自己执行
                contracts.append(await self.execute_self(subtask))
        
        # 3. 等待所有 contract 完成
        results = await asyncio.gather(*[
            self.wait_for_contract(c) for c in contracts
        ])
        
        # 4. 综合结果
        return await self.synthesize(goal, results)
```

### 9.2 与 Workflow 集成

```python
@workflow
def cnp_workflow() -> Workflow:
    """v7 CNP 风格的 Workflow。"""
    
    async def run(ctx: RunContext, input: CNPInput) -> CNPOutput:
        # Phase 1: Announcement
        announcement = await ctx.manager.announce(input.task_spec)
        
        # Phase 2: Bidding
        bids = await ctx.manager.collect_bids(announcement, timeout=300)
        
        # Phase 3: Awarding
        contract = await ctx.manager.award(announcement, bids)
        
        # Phase 4-5: Execution + Reporting
        result = await ctx.manager.wait_for_contract(contract)
        
        # Phase 6: Confirmation
        status = await ctx.manager.confirm(contract, result)
        
        if status == ContractStatus.FULFILLED:
            return CNPOutput(success=True, result=result)
        else:
            return CNPOutput(success=False, error='contract_breach')
    
    return Workflow(name='cnp_workflow', run=run)
```

---

## 十、CNP 的失败处理

### 10.1 失败模式

| 失败模式 | 描述 | 处理 |
|---------|------|------|
| 无 bid | 没有 Contractor 投标 | Manager 重新公告 or 自行执行 |
| Bid 超时 | Contractor 未及时投标 | 等到 deadline 后选最优 |
| Contract 失败 | Contractor 失败 | 重试 / 重新分配 |
| Contractor 失联 | Contractor 不响应 | Timeout 后重新分配 |
| 死锁 | 见 [37_DEADLOCK.md](./37_DEADLOCK.md) | 算法检测 + 恢复 |

### 10.2 重试与重新分配

```python
async def handle_bid_timeout(
    self,
    announcement: TaskAnnouncement,
    bids_received: list[Bid],
) -> Bid | None:
    """处理投标超时。"""
    
    if bids_received:
        # 选择最优
        return self.select_winner(announcement, bids_received)
    
    # 无 bid → 重新公告(扩大范围)
    return await self.reannounce(announcement, expand=True)

async def handle_contract_breach(
    self,
    contract: Contract,
    breach: ContractBreach,
) -> None:
    """处理 contract 违反。"""
    
    # 1. 记录 breach
    await contract_store.add_breach(contract.id, breach)
    
    # 2. 触发后果
    await execute_consequence(breach)
    
    # 3. 重新分配(若任务仍需完成)
    new_announcement = await self.reannounce(contract, exclude=[breach.breaching_party])
```

---

## 十一、CNP 复杂度与性能

### 11.1 消息复杂度

- Announcement:O(N) 消息(N = Contractors)
- Bid:O(N) 消息
- Award:O(1) 消息(2 个:中标 + 未中标)
- Report:O(M) 消息(M = progress updates)
- Confirmation:O(1)

### 11.2 时间复杂度

- 最佳:1 轮
- 最差:2 轮(reannounce)+ 1 轮(execute)

### 11.3 优化

```python
class OptimizedCNPManager:
    """优化版 CNP Manager。"""
    
    def __init__(self):
        self.contractor_stats: dict[AgentId, ContractorStats] = {}
        self.cache: dict[TaskSpec, list[Bid]] = {}  # Cache 常见任务的 bid
    
    async def select_optimal_contractors(
        self,
        task_spec: TaskSpec,
        required_capabilities: list[Capability],
    ) -> list[AgentId]:
        """选择最优候选(不发全部,只发可能感兴趣的)。"""
        
        # 1. 能力过滤
        candidates = [
            c.agent_id for c in self.contractor_stats.values()
            if required_capabilities <= c.capabilities
        ]
        
        # 2. 历史绩效过滤
        candidates = [
            c for c in candidates
            if self.contractor_stats[c].success_rate > 0.5
        ]
        
        # 3. 负载过滤
        candidates = [
            c for c in candidates
            if self.contractor_stats[c].current_load < 0.8
        ]
        
        return candidates
```

---

## 十二、案例研究

### 12.1 案例:代码生成任务分配

```python
# Orchestrator Agent 协调多个 worker

# 1. Announcement
announcement = TaskAnnouncement(
    id=ann_id,
    task_description='Implement authentication module',
    task_spec=TaskSpec(
        type=TaskType.AGENT,
        inputs={'language': 'python', 'framework': 'flask'},
        constraints=[constraint_tests_required],
        success_criteria=[criterion_unit_tests_pass],
    ),
    required_capabilities=[Capability.CODE_GENERATION, Capability.TESTING],
    bid_deadline=utcnow() + timedelta(seconds=300),
    completion_deadline=utcnow() + timedelta(hours=2),
    issuer=orchestrator_id,
    priority=0.9,
)

# 2. Bidding
# Worker A: estimated_cost=10, estimated_duration=30min, confidence=0.85
# Worker B: estimated_cost=8, estimated_duration=45min, confidence=0.90
# Worker C: estimated_cost=12, estimated_duration=20min, confidence=0.80

# 3. Awarding
# 选 Worker B(高 confidence + 低 cost)

# 4. Execution
# Worker B 执行,定期报告进度

# 5. Reporting
# Worker B 完成后报告

# 6. Confirmation
# Orchestrator 验收
```

### 12.2 案例:多轮重新分配

```
Round 1: Worker B 中标,开始执行
Round 2: Worker B 失败(单元测试不通过)
Round 3: Orchestrator 重新分配 → Worker A(中标,基于历史表现)
Round 4: Worker A 完成,验收通过
```

---

## 十三、CNP 与其他范式的关系

| 范式 | 关系 |
|------|------|
| **Delegate** | Delegate 是简化 CNP(无 bidding,直接指定) |
| **Auction** | Auction 是 CNP 的特例(只用 price 评分) |
| **Consensus** | Consensus 是多 Contract 同时决策 |
| **Kanban** | Kanban 是异步版 CNP(无 bidding,直接拉取) |

详见 [35_AUCTION.md](./35_AUCTION.md) / [36_CONSENSUS.md](./36_CONSENSUS.md)。

---

## 十四、反思

**反思 1**:CNP 复杂度
- 6 个阶段,实施复杂
- v7 提供 SDK 简化

**反思 2**:Bid 准确性
- Contractor 可能夸大能力
- v7 用历史绩效 + 信誉系统

**反思 3**:消息开销
- N 个 Contractor → N 个 announcement
- v7 用 selective announcement(只发给候选)

**反思 4**:Contract 违反
- 如何 enforce consequence?
- v7 用 sandbox 隔离 + 资源回收

---

> **下一篇**:[35_AUCTION.md](./35_AUCTION.md) — 拍卖式任务分配