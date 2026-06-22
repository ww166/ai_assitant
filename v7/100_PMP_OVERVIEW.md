# 100 · PMP 项目管理总览(PMP Overview)

> **v7 核心创新**——把 PMP/PMBOK 7th Edition 的成熟项目管理框架 first-class 集成到 AI 系统。
> AI 不只是"任务执行器",更是"项目管理者"。

---

## 一、为什么 AI 需要 PMP

### 1.1 AI Agent 任务的"项目"特性

复杂 AI 任务具备:
- 多阶段(规划 → 执行 → 监控 → 收尾)
- 多角色(planner / executor / critic / supervisor)
- 多约束(成本 / 时间 / 范围)
- 多风险(技术 / 资源 / 外部)
- 多变更(需求变化)

这些都是经典项目管理范畴。

### 1.2 PMBOK 7th Edition 概览

PMI (Project Management Institute) 2021 发布的 PMBOK 7th Edition:
- **12 Principles of Project Management**(12 原则)
- **8 Performance Domains**(8 绩效域)
- 抛弃 Process Groups 范式(更灵活)

### 1.3 v7 与 PMP 集成

v7 将 PMP 12 原则 + 8 域 first-class 集成,与 v7 现有架构对齐。

---

## 二、PMBOK 12 原则 → v7 映射

| # | PMBOK 原则 | v7 实施 |
|---|-----------|---------|
| 1 | **Be a diligent, respectful, and caring steward** | v7 Supervisor 监督伦理 + 公平 |
| 2 | **Create a collaborative project team environment** | v7 多 Agent 协作(CNP / Consensus) |
| 3 | **Effectively engage with stakeholders** | v7 Channel Adapter + Profile |
| 4 | **Focus on value** | v7 Goal.success_criteria + Value 评估 |
| 5 | **Recognize, evaluate, and respond to system interactions** | v7 Constraint Graph + I-12 |
| 6 | **Demonstrate leadership behaviors** | v7 Supervisor + Orchestrator |
| 7 | **Tailor based on context** | v7 Agent Profile 适配 |
| 8 | **Build quality into processes and deliverables** | v7 5 级校验 |
| 9 | **Navigate complexity** | v7 形式化协议(死锁/竞争/共识) |
| 10 | **Optimize risk responses** | v7 Risk Register + FMEA |
| 11 | **Embrace adaptability and resiliency** | v7 Saga + Fallback + Recovery |
| 12 | **Enable change to achieve the envisioned future state** | v7 Change Control + Drift Detection |

---

## 三、PMBOK 8 Performance Domains → v7 映射

### 3.1 8 个绩效域

| # | Domain | v7 实施 |
|---|--------|---------|
| 1 | **Stakeholders**(利益相关者) | v7 Channel + Profile + I-9 |
| 2 | **Team**(团队) | v7 多 Agent + 反递归 |
| 3 | **Development Approach & Life Cycle**(开发方法与生命周期) | v7 Workflow / Agent 范式 |
| 4 | **Planning**(规划) | v7 Plan + WBS + Schedule |
| 5 | **Project Work**(项目工作) | v7 Kernel + Executor |
| 6 | **Delivery**(交付) | v7 Acceptance + Validation |
| 7 | **Measurement**(度量) | v7 OTel + Cost + Quality |
| 8 | **Uncertainty**(不确定性) | v7 Risk Register + Fallback |

### 3.2 v7 详细映射

```python
class PMPIntegration:
    """v7 PMP 集成总控。"""
    
    def __init__(self):
        self.stakeholders = StakeholderRegistry()       # Domain 1
        self.team = TeamRegistry()                     # Domain 2
        self.lifecycle = ProjectLifecycle()             # Domain 3
        self.planning = ProjectPlanning()               # Domain 4
        self.work = ProjectWork()                       # Domain 5
        self.delivery = ProjectDelivery()               # Domain 6
        self.measurement = ProjectMeasurement()         # Domain 7
        self.uncertainty = UncertaintyManager()         # Domain 8
```

---

## 四、Project Lifecycle(项目生命周期)

### 4.1 5 Process Groups(经典 PMP)

虽然 PMBOK 7 抛弃 Process Groups 命名,但实践中仍用:

```
1. Initiating(启动) → v7 Requirement Capture + Project Charter
2. Planning(规划) → v7 WBS + Schedule + Risk Register + Plan
3. Executing(执行) → v7 Kernel Loop + Executor
4. Monitoring & Controlling(监控与控制) → v7 Supervisor + Drift Detection
5. Closing(收尾) → v7 Lessons Learned + Verification
```

### 4.2 v7 Project Charter

```python
@dataclass
class ProjectCharter:
    """v7 项目章程(PMP 启动)。"""
    
    id: ProjectId
    
    # 项目基本信息
    name: str
    description: str
    sponsor: ComponentId                           # 项目发起人
    manager: ComponentId                          # 项目经理(= Orchestrator Agent)
    
    # 目标
    objectives: list[ProjectObjective]
    success_criteria: list[AcceptanceCriterion]
    
    # 范围
    scope: ProjectScope
    out_of_scope: list[str]
    
    # 利益相关者
    stakeholders: list[Stakeholder]
    
    # 高层级时间 / 成本
    high_level_schedule: Schedule
    high_level_budget: Budget
    
    # 关键里程碑
    milestones: list[Milestone]
    
    # 风险概要
    top_risks: list[Risk]
    
    # 治理
    governance: GovernanceModel
    
    # 签发
    approved_by: ComponentId
    approved_at: datetime
```

### 4.3 v7 Project Lifecycle

```python
class ProjectLifecycle:
    """v7 项目生命周期。"""
    
    PHASES = [
        'initiating',
        'planning',
        'executing',
        'monitoring_controlling',
        'closing',
    ]
    
    def __init__(self, project_id: ProjectId):
        self.project_id = project_id
        self.current_phase = 'initiating'
        self.phase_history: list[PhaseTransition] = []
    
    async def transition_to(self, new_phase: str, gate_review: GateReview) -> None:
        """阶段转换(必须过 Gate Review)。"""
        
        # 1. 验证 Gate Review 通过
        if not gate_review.approved:
            raise PhaseGateNotPassedError(gate_review.reason)
        
        # 2. 记录
        self.phase_history.append(PhaseTransition(
            from_phase=self.current_phase,
            to_phase=new_phase,
            timestamp=utcnow(),
            gate_review=gate_review,
        ))
        
        self.current_phase = new_phase
        
        # 3. 触发下一阶段启动
        await self.on_phase_start(new_phase)
    
    async def gate_review(self) -> GateReview:
        """Gate Review(检查上阶段完成度)。"""
        
        # 检查 deliverable 完成度
        # 检查 success criteria 满足度
        # 检查 cost / schedule 状态
        # 检查 risk status
        
        return await self._evaluate_gate()
```

---

## 五、WBS(Work Breakdown Structure)

详见 [101_WBS.md](./101_WBS.md)。

WBS = 把项目分解为可管理的工作包。

---

## 六、RACI Matrix

详见 [102_RACI.md](./102_RACI.md)。

RACI = 责任分配矩阵:
- **R**esponsible:执行
- **A**ccountable:最终负责
- **C**onsulted:咨询
- **I**nformed:知情

---

## 七、Risk Register

详见 [103_RISK_REGISTER.md](./103_RISK_REGISTER.md)。

Risk Register = 风险登记册 + 应对策略。

---

## 八、Change Control

详见 [104_CHANGE_CONTROL.md](./104_CHANGE_CONTROL.md)。

Change Control = 变更控制 + 基线管理。

---

## 九、Schedule & Critical Path

v7 任务调度(详见 [14_TASK_MODELING.md §5](./14_TASK_MODELING.md)):
- CPM(Critical Path Method)
- PERT(Program Evaluation Review Technique)
- Resource Leveling

---

## 十、Quality Management

v7 5 级校验(详见 [16_TASK_VALIDATION.md](./16_TASK_VALIDATION.md))对应 PMP Quality Management:
- Plan Quality → v7 Plan 阶段定校验标准
- Manage Quality → v7 Executor 阶段持续质量
- Control Quality → v7 Validation 阶段验收

---

## 十一、Resource Management

v7 多 Agent = 项目资源:
- Resource Allocation → v7 Resource Manager(详见 [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md))
- Resource Leveling → v7 Scheduler
- Resource Optimization → v7 Auction / CNP

---

## 十二、Communication Management

v7 多 Channel = 项目沟通:
- Communication Plan → v7 Channel Configuration
- Communication Channels = n*(n-1)/2 → v7 自动建立
- Stakeholder Engagement → v7 Profile + ChannelAdapter

---

## 十三、Procurement Management

v7 Blueprint Ecosystem(详见 [93_BLUEPRINT_ECOSYSTEM.md](./93_BLUEPRINT_ECOSYSTEM.md))对应 PMP Procurement:
- Make-or-Buy → v7 自建 vs Blueprint
- Procurement Planning → v7 Blueprint 目录
- Contract Administration → v7 Blueprint 配置

---

## 十四、Stakeholder Management

v7 Stakeholder = Channel Adapter 用户 + Profile:
- Identify Stakeholders → v7 Profile 自动识别
- Plan Engagement → v7 Channel 路由
- Manage Engagement → v7 实时监控

---

## 十五、Project Integration

v7 Kernel 是 Project Integration:
- Develop Project Charter → 启动
- Develop Project Plan → 规划
- Direct & Manage Project Work → 执行
- Manage Project Knowledge → 记忆
- Monitor & Control Project Work → 监控
- Perform Integrated Change Control → I-12 + Drift Detection
- Close Project or Phase → 收尾

---

## 十六、PMP 与 v7 不变量

| PMP | v7 不变量 |
|-----|----------|
| Scope Management | I-8(需求一致) |
| Schedule Management | I-9(任务活性) |
| Resource Management | I-11(无竞争) |
| Risk Management | I-10(无死锁) + Risk Register |
| Communication | I-6(OTel) |
| Quality | I-7(结构化错误) + 5 级校验 |
| Integration | I-3(可重建) + I-12(传播) |

---

## 十七、Project Manager Agent

v7 中,**Orchestrator Agent = Project Manager**:

```python
class ProjectManagerAgent:
    """v7 Orchestrator 即 PMP 意义上的 PM。"""
    
    def __init__(self, charter: ProjectCharter):
        self.charter = charter
        self.team = TeamRegistry()
        self.wbs = WBS()
        self.schedule = Schedule()
        self.risk_register = RiskRegister()
        self.changes = ChangeLog()
    
    async def initiate(self) -> ProjectCharter:
        """启动项目。"""
        ...
    
    async def plan(self) -> ProjectPlan:
        """规划。"""
        wbs = await self.decompose_wbs()
        schedule = await self.build_schedule(wbs)
        risks = await self.identify_risks()
        budget = await self.estimate_budget(wbs)
        
        return ProjectPlan(wbs, schedule, risks, budget)
    
    async def execute(self) -> None:
        """执行(用 CNP 分配任务)。"""
        for work_package in self.wbs.work_packages:
            contract = await self.contract_net(work_package, self.team)
            await self.execute_contract(contract)
    
    async def monitor_control(self) -> None:
        """监控与控制。"""
        while not self.is_complete():
            # EVM(Earned Value Management)
            evm_metrics = await self.compute_evm()
            
            # Drift Detection
            drift = await self.detect_drift()
            if drift:
                await self.handle_change(drift)
            
            # Risk Update
            await self.update_risks()
            
            # Report to stakeholders
            await self.report_status()
    
    async def close(self) -> LessonsLearned:
        """收尾。"""
        # 收集 Lessons Learned
        # 验收
        # 归档
        ...
```

---

## 十八、Lessons Learned(经验教训库)

v7 实施 PMP 的 Lessons Learned:

```python
@dataclass
class LessonsLearned:
    """v7 经验教训。"""
    
    id: LessonsLearnedId
    project_id: ProjectId
    
    # 分类
    category: Literal['success', 'failure', 'risk', 'process', 'technical', 'communication']
    
    # 内容
    what_happened: str
    why_it_happened: str
    what_was_learned: str
    recommendation: str
    
    # 传播
    should_propagate: bool                          # 传播到全局 Skill Library
    
    # 证据
    evidence: list[FileLineEvidence]
    
    timestamp: datetime
```

---

## 十九、案例研究:PMP 集成到代码生成项目

```
Project: 部署新的支付系统
Charter:
  - Manager: orchestrator_agent
  - Sponsor: CTO
  - Duration: 30 days
  - Budget: $50K

WBS:
  1.1 Requirements Analysis
  1.2 API Design
  1.3 Database Schema
  1.4 Backend Implementation
  1.5 Frontend Implementation
  1.6 Integration Testing
  1.7 Security Audit
  1.8 Deployment
  1.9 Monitoring Setup

RACI:
  - Backend impl: R=dev_agent_a, A=orchestrator, C=architect, I=cto
  - Security audit: R=security_agent, A=orchestrator, C=external_auditor, I=cto

Risk Register:
  - R1: Third-party API delay (P=0.3, I=0.7)
  - R2: Database migration failure (P=0.2, I=0.9)
  - R3: Security vulnerability (P=0.4, I=1.0)

Change Control:
  - C1: Change payment provider from Stripe to Adyen
    - Impact: Schedule +5 days, Cost +$3K
    - Approved by: CTO
    - Baseline updated

Lessons Learned:
  - L1: "Always do security audit before deployment" (Should propagate)
  - L2: "Use feature flags for gradual rollout"
```

---

## 二十、反思

**反思 1**:PMP 与 AI 的契合度
- PMP 经典场景是"人 + 时间"
- AI Agent 把"人"换成"LLM"
- 原则仍适用

**反思 2**:5 Process Groups vs 8 Performance Domains
- v7 两者都用
- Process Groups 用于阶段
- Domains 用于并行关注点

**反思 3**:Project Manager Agent 能力
- LLM Orchestrator 是否能做好 PM?
- 答:在监督下可以(Supervisor 验证)

**反思 4**:PMP 学习曲线
- PMP 内容多
- v7 用模板 + 自动推荐降低门槛

---

> **下一篇**:[101_WBS.md](./101_WBS.md) — WBS 实施