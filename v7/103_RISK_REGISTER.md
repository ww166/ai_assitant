# 103 · 风险登记册(Risk Register)

> v7 风险登记册 first-class 实施 PMP 风险管理。FMEA + Monte Carlo + 实时监控。

---

## 一、风险定义

### 1.1 风险 = 不确定事件 × 影响

风险 = 概率 P × 影响 I:
- **低 P + 低 I**:可接受
- **中 P + 中 I**:需应对
- **高 P + 高 I**:必须规避 / 转移

### 1.2 风险类型

| 类型 | 描述 |
|------|------|
| **技术风险** | 技术方案不可行 |
| **资源风险** | 资源不足 / 不可用 |
| **时间风险** | 进度延期 |
| **成本风险** | 预算超支 |
| **质量风险** | 产出质量低 |
| **外部风险** | 第三方依赖 |
| **安全风险** | 安全漏洞 |
| **合规风险** | 法规合规 |

---

## 二、Risk Register Schema

```python
@dataclass
class Risk:
    """v7 风险条目。"""
    
    id: RiskId
    
    # 内容
    name: str
    description: str
    
    # 分类
    category: Literal['technical', 'resource', 'schedule', 'cost', 'quality', 'external', 'security', 'compliance']
    
    # 概率与影响(0.0-1.0)
    probability: float                              # 发生概率
    impact: float                                   # 影响程度(0.0-1.0)
    
    # 综合风险值
    risk_score: float                               # = probability * impact
    risk_level: RiskLevel                           # low / medium / high / critical
    
    # 时间维度
    likelihood_over_time: dict[datetime, float]     # 概率随时间变化
    
    # 应对策略
    strategy: Literal['avoid', 'mitigate', 'transfer', 'accept', 'exploit']
    response_plan: str
    
    # 应对行动
    contingency_actions: list[Action]
    
    # 触发器(何时风险变成问题)
    triggers: list[RiskTrigger]
    
    # 责任
    owner: AgentId                                  # 风险负责人
    
    # 状态
    status: Literal['identified', 'analyzing', 'planned', 'active', 'mitigated', 'occurred', 'closed']
    
    # 元数据
    created_at: datetime
    identified_by: ComponentId
    last_reviewed: datetime

class RiskLevel(str, Enum):
    LOW = 'low'                  # < 0.2
    MEDIUM = 'medium'            # 0.2 - 0.5
    HIGH = 'high'                # 0.5 - 0.8
    CRITICAL = 'critical'        # > 0.8
```

---

## 三、风险识别

### 3.1 识别方法

```python
class RiskIdentifier:
    """v7 风险识别器。"""
    
    async def identify(
        self,
        project_charter: ProjectCharter,
        wbs: WBS,
        historical_data: list[HistoricalProject],
    ) -> list[Risk]:
        """识别项目风险。"""
        
        # 1. LLM 识别(基于历史)
        prompt = RISK_IDENTIFICATION_PROMPT.format(
            charter=project_charter,
            wbs=wbs,
            historical=historical_data,
        )
        
        response = await llm.generate(prompt, schema=RiskListSchema)
        llm_risks = [Risk(**r) for r in response.risks]
        
        # 2. 模板识别(常见风险)
        template_risks = self._apply_risk_templates(project_charter)
        
        # 3. 历史项目识别
        historical_risks = self._analyze_historical(historical_data, project_charter)
        
        # 4. 合并去重
        all_risks = llm_risks + template_risks + historical_risks
        unique_risks = self._deduplicate(all_risks)
        
        # 5. 评估
        for risk in unique_risks:
            risk.risk_score = risk.probability * risk.impact
            risk.risk_level = self._compute_level(risk.risk_score)
        
        return unique_risks
```

### 3.2 风险模板

```python
AI_PROJECT_RISK_TEMPLATES = [
    Risk(
        name='LLM API outage',
        description='LLM provider API down or rate-limited',
        category='external',
        probability=0.1,
        impact=0.9,
        strategy='mitigate',
        response_plan='Switch to fallback LLM provider',
        triggers=['llm_error_rate > 0.5'],
    ),
    Risk(
        name='Budget exhaustion',
        description='Project cost exceeds budget',
        category='cost',
        probability=0.3,
        impact=0.7,
        strategy='mitigate',
        response_plan='Reduce scope or extend timeline',
        triggers=['cost_ratio > 0.8'],
    ),
    Risk(
        name='Requirement drift',
        description='Requirements change significantly mid-project',
        category='quality',
        probability=0.5,
        impact=0.6,
        strategy='mitigate',
        response_plan='Change control process',
        triggers=['drift_detection > threshold'],
    ),
    Risk(
        name='Security vulnerability',
        description='Generated code has security issues',
        category='security',
        probability=0.4,
        impact=1.0,
        strategy='mitigate',
        response_plan='Mandatory security scan + audit',
        triggers=['security_scan_fails > 0'],
    ),
    # ... 更多
]
```

---

## 四、风险评估

### 4.1 概率 × 影响 矩阵

```
Impact →
P       0.1   0.3   0.5   0.7   0.9
↓
0.9    [M]   [H]   [C]   [C]   [C]
0.7    [M]   [M]   [H]   [H]   [C]
0.5    [L]   [M]   [M]   [H]   [H]
0.3    [L]   [L]   [M]   [M]   [H]
0.1    [L]   [L]   [L]   [M]   [M]
```

L = Low, M = Medium, H = High, C = Critical

### 4.2 Monte Carlo 模拟

```python
class MonteCarloSimulator:
    """v7 Monte Carlo 风险模拟。"""
    
    async def simulate(
        self,
        risks: list[Risk],
        project_plan: ProjectPlan,
        n_simulations: int = 1000,
    ) -> MonteCarloResult:
        """运行 Monte Carlo 模拟。"""
        
        results = []
        
        for _ in range(n_simulations):
            # 每个风险按概率决定是否发生
            occurred = []
            for risk in risks:
                if random.random() < risk.probability:
                    occurred.append(risk)
            
            # 模拟影响
            duration = project_plan.baseline_duration
            cost = project_plan.baseline_cost
            
            for risk in occurred:
                duration *= (1 + risk.impact * 0.5)        # 影响:时间增加
                cost *= (1 + risk.impact * 0.7)             # 影响:成本增加
            
            results.append({
                'duration': duration,
                'cost': cost,
                'occurred_risks': [r.id for r in occurred],
            })
        
        # 统计分析
        durations = [r['duration'] for r in results]
        costs = [r['cost'] for r in results]
        
        return MonteCarloResult(
            p50_duration=percentile(durations, 50),
            p90_duration=percentile(durations, 90),
            p95_duration=percentile(durations, 95),
            p50_cost=percentile(costs, 50),
            p90_cost=percentile(costs, 90),
            p95_cost=percentile(costs, 95),
            probability_of_success=sum(1 for r in results if r['duration'] < project_plan.deadline) / n_simulations,
        )
```

---

## 五、风险应对

### 5.1 5 种应对策略

| 策略 | 描述 | 适用 |
|------|------|------|
| **Avoid** | 消除风险 | 改方案 |
| **Mitigate** | 降低概率或影响 | 加防护 |
| **Transfer** | 转移给他方 | 保险 / 外包 |
| **Accept** | 接受风险 | 低影响 |
| **Exploit** | 利用机会(正向风险) | 高收益 |

### 5.2 v7 应对自动化

```python
class RiskResponder:
    """v7 风险自动响应。"""
    
    async def respond(self, risk: Risk, state: ProjectState) -> ResponseResult:
        """自动响应风险。"""
        
        if risk.strategy == 'avoid':
            return await self._avoid(risk, state)
        
        elif risk.strategy == 'mitigate':
            return await self._mitigate(risk, state)
        
        elif risk.strategy == 'transfer':
            return await self._transfer(risk, state)
        
        elif risk.strategy == 'accept':
            return await self._accept(risk, state)
        
        return ResponseResult.no_action()
    
    async def _mitigate(self, risk: Risk, state: ProjectState) -> ResponseResult:
        """Mitigate:执行 contingency_actions。"""
        
        for action in risk.contingency_actions:
            await execute_action(action)
        
        return ResponseResult.mitigated(risk.id)
```

---

## 六、风险监控

### 6.1 触发器监控

```python
class RiskTriggerMonitor:
    """v7 风险触发器监控。"""
    
    async def monitor(self, risks: list[Risk], state: SystemState) -> list[TriggerEvent]:
        """监控风险触发器。"""
        
        events = []
        
        for risk in risks:
            for trigger in risk.triggers:
                if self._evaluate_trigger(trigger, state):
                    events.append(TriggerEvent(
                        risk_id=risk.id,
                        trigger=trigger,
                        timestamp=utcnow(),
                    ))
        
        return events
    
    def _evaluate_trigger(self, trigger: RiskTrigger, state: SystemState) -> bool:
        """评估触发条件。"""
        
        # 例: cost_ratio > 0.8
        if trigger.type == 'metric':
            metric_value = get_metric(state, trigger.metric_name)
            return eval(f'{metric_value} {trigger.comparator} {trigger.threshold}')
        
        # 例: event_count of X in last N minutes
        elif trigger.type == 'event':
            count = count_events(state, trigger.event_type, trigger.window)
            return count >= trigger.threshold
```

### 6.2 风险状态更新

```python
class RiskStatusUpdater:
    """v7 风险状态自动更新。"""
    
    async def update(
        self,
        risks: list[Risk],
        state: SystemState,
    ) -> list[Risk]:
        """根据当前状态更新风险。"""
        
        for risk in risks:
            # 风险触发 → status = occurred
            if any(t.activated for t in risk.triggers):
                risk.status = RiskStatus.OCCURRED
                await notify_risk_owner(risk)
            
            # 应对完成 → status = mitigated
            elif risk.status == RiskStatus.OCCURRED and self._all_contingencies_done(risk):
                risk.status = RiskStatus.MITIGATED
            
            # 重新评估 P × I
            new_assessment = await self._reassess(risk, state)
            risk.probability = new_assessment.probability
            risk.impact = new_assessment.impact
            risk.risk_score = risk.probability * risk.impact
        
        return risks
```

---

## 七、Risk Register 持久化

```python
class RiskRegister(BaseModel):
    """v7 风险登记册。"""
    
    id: RiskRegisterId
    project_id: ProjectId
    
    risks: dict[RiskId, Risk] = {}
    
    # 索引
    by_category: dict[str, list[RiskId]] = {}
    by_level: dict[RiskLevel, list[RiskId]] = {}
    
    # 元数据
    created_at: datetime
    last_updated: datetime
    
    # 版本化
    version: int
    schema_version: str
```

---

## 八、与其他组件集成

| 组件 | 集成 |
|------|------|
| **Supervisor** | 监控触发器 |
| **Drift Detector** | 需求漂移 = 风险 |
| **Cost Tracker** | 成本超支 = 风险 |
| **Deadline Monitor** | 进度延期 = 风险 |
| **Schedule** | 时间风险 = 关键路径 |

---

## 九、案例研究:AI 项目风险

```python
risks = [
    Risk(
        name='LLM hallucination',
        category='quality',
        probability=0.3,
        impact=0.8,
        strategy='mitigate',
        response_plan='Mandatory LLM-as-judge + human review',
        contingency_actions=[
            Action(type='tool_call', specification={'name': 'llm_judge'}),
            Action(type='ask_user', specification={'question': 'verify output'}),
        ],
        triggers=[RiskTrigger(type='metric', metric='hallucination_rate', comparator='>', threshold=0.1)],
        owner='qa_agent',
    ),
    Risk(
        name='Cost overrun',
        category='cost',
        probability=0.5,
        impact=0.7,
        strategy='mitigate',
        response_plan='Reduce model usage, use smaller models',
        triggers=[RiskTrigger(type='metric', metric='cost_ratio', comparator='>', threshold=0.8)],
    ),
]
```

---

## 十、反思

**反思 1**:AI 项目风险的特殊性
- LLM 输出不确定 → 概率高
- 用户期望高 → 影响大
- 需更严格的应对

**反思 2**:Monte Carlo 假设
- 风险独立(实际可能相关)
- v7 用 copula 处理相关

**反思 3**:概率估计
- LLM 估计概率可能不准
- v7 用 calibration + 历史数据

**反思 4**:实时监控的可行性
- 大量风险 = 大量监控
- v7 用 sampling + threshold

---

> **下一篇**:[104_CHANGE_CONTROL.md](./104_CHANGE_CONTROL.md) — 变更控制