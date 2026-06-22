# 71 · 自反思架构(Self-Reflection Architecture)

> **v7 哲学 12 + 核心创新**——形式化元认知循环 + 反理性化保护。

---

## 一、为什么需要元认知

### 1.1 LLM 反思的局限

LLM 的"自我反思"经常是:
- 表面反思("我做得不够好")
- 缺乏依据(没有 file:line 证据)
- 自我欺骗(rationalization)

### 1.2 v7 解法

```
v7 Self-Reflection = 
  4 类元认知信号(Flavell 1979)
  + 形式化证据要求
  + 反理性化保护
  + 独立 Supervisor 交叉验证
```

---

## 二、元认知 4 类信号(Flavell 1979)

### 2.1 Monitoring(监控)

观察自己的认知过程:
- 当前推理到哪一步?
- 是否偏离目标?
- 资源使用情况?

### 2.2 Evaluation(评估)

评估推理质量:
- 这个结论可信吗?
- 有没有反证?
- 信心水平多高?

### 2.3 Planning(规划)

规划下一步:
- 下一步应该做什么?
- 是否需要重规划?
- 需要哪些信息?

### 2.4 Adjustment(调整)

调整策略:
- 改用其他方法
- 重读提示
- 请求更多信息

### 2.5 v7 实现

```python
@dataclass
class MetacognitiveState:
    """v7 元认知状态。"""
    
    # Monitoring
    current_step: str
    steps_completed: int
    steps_total: int
    deviation_detected: bool
    deviation_reason: str | None
    
    # Evaluation
    current_confidence: float                       # 0.0-1.0
    evidence_for: list[EvidenceRef]
    evidence_against: list[EvidenceRef]
    
    # Planning
    next_action_plan: str
    replan_needed: bool
    
    # Adjustment
    strategy: str
    strategy_history: list[str]
    adjustment_count: int
    
    # v7 增强
    supervisor_challenge: list[SupervisorChallenge]
    rationalization_detected: bool
```

---

## 三、自反思循环

### 3.1 循环结构

```python
async def metacognitive_loop(
    agent: Actor,
    state: KernelState,
) -> KernelState:
    """v7 元认知循环。"""
    
    while not goal_achieved(state):
        # 1. 执行
        new_state = await agent.step(state)
        
        # 2. Monitoring(监控执行)
        monitoring = await monitor_execution(new_state)
        new_state.metacognitive = monitoring
        
        # 3. Evaluation(评估质量)
        evaluation = await evaluate_step(new_state)
        new_state.metacognitive.evaluation = evaluation
        
        # 4. 反理性化检查
        if detect_rationalization(evaluation):
            await handle_rationalization(agent, new_state)
        
        # 5. Planning(规划下一步)
        if evaluation.confidence < 0.7 or monitoring.deviation_detected:
            new_plan = await replan(new_state, evaluation)
            new_state.plan = new_plan
        
        # 6. Adjustment(调整策略)
        if should_adjust_strategy(evaluation):
            new_strategy = await choose_strategy(new_state)
            new_state.metacognitive.strategy = new_strategy
        
        state = new_state
    
    return state
```

### 3.2 触发时机

| 触发 | 频率 |
|------|------|
| 每 Operation 完成 | 必须 |
| 关键决策前 | 必须 |
| 失败后 | 必须 |
| 用户询问"为什么" | 立即 |
| Supervisor 挑战 | 立即 |

---

## 四、形式化证据要求

### 4.1 反思必须有证据

```python
@dataclass
class Reflection:
    """v7 反思(必须有 file:line 证据)。"""
    
    id: ReflectionId
    agent_id: AgentId
    trigger: Literal['failure', 'deviation', 'user_request', 'periodic', 'supervisor_challenge']
    
    # 4 类信号
    monitoring: MonitoringObservation
    evaluation: EvaluationResult
    planning: PlanningResult
    adjustment: AdjustmentResult | None
    
    # 证据(关键:必须有 file:line)
    evidence: list[FileLineEvidence]
    
    # 时间
    timestamp: datetime
    
    # 关联
    goal_id: GoalId
    observation_ids: list[ObservationId]
    
    # v7 增强
    supervisor_challenge_response: str | None

@dataclass
class FileLineEvidence:
    """文件:行 证据(借 Flue F-ENG-5)。"""
    
    file: str
    line: int
    snippet: str
    interpretation: str
```

### 4.2 无证据反思视为无效

```python
def validate_reflection(reflection: Reflection) -> bool:
    """v7 反思必须有证据。"""
    
    if not reflection.evidence:
        return False  # 无证据 = 无效反思
    
    for ev in reflection.evidence:
        if not (ev.file and ev.line and ev.snippet):
            return False
    
    return True
```

---

## 五、反理性化保护(关键)

### 5.1 什么是理性化

LLM 经常:
- 编造理由("我这样做是因为...")
- 选择性忽视反证
- 过度自信
- 拒绝承认错误

### 5.2 v7 检测方法

```python
class RationalizationDetector:
    """v7 反理性化检测器。"""
    
    async def detect(self, evaluation: EvaluationResult) -> RationalizationReport:
        """检测 evaluation 是否是理性化。"""
        
        indicators = []
        
        # 1. 缺乏反证
        if not evaluation.evidence_against:
            indicators.append('no_counter_evidence')
        
        # 2. 信心过高 + 实际结果差
        if evaluation.confidence > 0.8 and evaluation.actual_outcome < 0.5:
            indicators.append('overconfident')
        
        # 3. 选择性引用
        if self._cherry_picks(evaluation.evidence_for, evaluation.evidence_against):
            indicators.append('cherry_picking')
        
        # 4. 缺乏 file:line 证据
        if not all(hasattr(e, 'file') for e in evaluation.evidence_for):
            indicators.append('no_specific_evidence')
        
        # 5. 结论与证据不一致
        if self._conclusion_contradicts_evidence(evaluation):
            indicators.append('contradicts_evidence')
        
        # 6. "听起来对"检测
        if await self._sounds_right_but_wrong(evaluation):
            indicators.append('sounds_right_but_wrong')
        
        return RationalizationReport(
            detected=bool(indicators),
            indicators=indicators,
            severity=self._compute_severity(indicators),
        )
    
    async def _sounds_right_but_wrong(
        self,
        evaluation: EvaluationResult,
    ) -> bool:
        """用 LLM 检测"听起来对但实际错"。"""
        
        prompt = RATIONALIZATION_CHECK_PROMPT.format(
            evaluation=evaluation.model_dump(),
            counter_evidence=evaluation.evidence_against,
        )
        
        response = await llm.generate(prompt, schema=RationalCheckSchema)
        return response.is_rationalization
```

### 5.3 应对策略

```python
async def handle_rationalization(
    agent: Actor,
    state: KernelState,
    report: RationalizationReport,
) -> None:
    """v7 反理性化处理。"""
    
    # 1. 强制 Supervisor 介入
    await supervisor.intervene(
        reason=f'rationalization_detected: {report.indicators}',
        severity='high',
    )
    
    # 2. 强制 Devil's Advocate(反方观点)
    devil_argument = await generate_devil_advocate(state)
    state.add_annotation(devil_argument)
    
    # 3. 强制反方 Agent 评判
    adversarial_check = await adversarial_verify(state)
    state.add_annotation(adversarial_check)
    
    # 4. 强制证据补充
    await require_evidence(state)
    
    # 5. 严重时强制重规划
    if report.severity == 'critical':
        state.plan = await planner.replan(state.goal, state.beliefs, reason='rationalization')
```

---

## 六、Devil's Advocate(魔鬼代言人)

### 6.1 角色

专门的 LLM 调用,负责反驳当前决策:

```python
DEVIL_ADVOCATE_PROMPT = """
You are Devil's Advocate. Your job is to OPPOSE the current decision.

Current decision: {decision}
Reasoning: {reasoning}
Evidence: {evidence}

Generate the strongest possible counterargument:
1. Why might this be wrong?
2. What evidence contradicts this?
3. What are the risks if this is wrong?
4. What alternative should be considered?

Be brutally honest. If you can't find a flaw, say so with confidence.
"""

async def generate_devil_advocate(state: KernelState) -> DevilArgument:
    """生成反方观点。"""
    
    prompt = DEVIL_ADVOCATE_PROMPT.format(
        decision=state.last_decision,
        reasoning=state.last_decision.reasoning,
        evidence=state.last_decision.evidence,
    )
    
    return await llm.generate(prompt, schema=DevilArgumentSchema)
```

### 6.2 应用

```python
# 每次关键决策
async def critical_decision_with_devil_advocate(decision: Decision) -> Decision:
    """关键决策走 Devil's Advocate。"""
    
    devil = await generate_devil_advocate(decision.context)
    
    if devil.has_strong_counter_argument:
        # 反方论据强 → 询问用户 / 重新考虑
        return await escalate_to_user(decision, devil)
    
    return decision
```

---

## 七、Counterfactual Analysis(反事实分析)

### 7.1 原理

模拟"如果当时选 B 而非 A,会怎样"。

### 7.2 v7 实施

```python
async def counterfactual_analysis(
    state: KernelState,
    counterfactual_action: Action,
) -> CounterfactualResult:
    """反事实分析。"""
    
    # 1. 从 checkpoint 重建
    cf_state = await rebuild_state(state.checkpoint_id)
    
    # 2. 用 counterfactual 替换实际 action
    cf_state.history.append(counterfactual_action)
    
    # 3. 模拟执行(limited)
    cf_result = await simulate(cf_state, max_steps=10)
    
    # 4. 比较
    return CounterfactualResult(
        actual_outcome=state.outcome,
        counterfactual_outcome=cf_result.outcome,
        difference=cf_result.outcome - state.outcome,
        insight=extract_insight(state, cf_result),
    )
```

### 7.3 何时用

- 关键决策失败后,理解为什么
- 选择困难时,模拟多个选项
- 教学场景

---

## 八、Reflection 持久化与学习

### 8.1 存储

```python
class ReflectionStore:
    """v7 Reflection 存储。"""
    
    async def save(self, reflection: Reflection) -> None:
        # 1. 校验(必须有证据)
        assert validate_reflection(reflection), "reflection must have evidence"
        
        # 2. 索引
        await self.index(reflection)
        
        # 3. 持久化
        await self.persistence.save(reflection)
        
        # 4. 提取 Skill(若适用)
        if reflection.adjustment and reflection.adjustment.creates_skill:
            skill = await extract_skill_from_reflection(reflection)
            await self.skill_store.add(skill)
    
    async def find_relevant(
        self,
        context: dict,
        k: int = 5,
    ) -> list[Reflection]:
        """检索相关 reflection。"""
        return await self.vector_index.search(context, k=k)
```

### 8.2 Effectiveness 追踪

```python
@dataclass
class ReflectionEffectiveness:
    """反思有效性追踪(I-12 + Supervisor)。"""
    
    reflection_id: ReflectionId
    
    # 后续表现
    later_actions: list[ActionId]
    later_success_rate: float
    cost_change: float
    quality_change: float
    
    # 评估
    helpful: bool
    supervisor_judgment: str
    
    # 元数据
    timestamp: datetime
```

---

## 九、Meta-Cognition Loop(整体)

### 9.1 完整循环

```
Operation 完成
    ↓
[Monitoring] 观察执行过程
    ↓
[Evaluation] 评估结果质量
    ↓
[Rationalization Check] 检查是否合理化
    ↓
[Planning] 规划下一步(若需要)
    ↓
[Adjustment] 调整策略
    ↓
[Reflection] 写反思(带证据)
    ↓
[Supervisor Review] 独立监督
    ↓
[Persist] 持久化反思 + 学习
```

### 9.2 频率控制

| 反思类型 | 频率 | 触发 |
|---------|------|------|
| **Periodic** | 每 Operation | 必须 |
| **Failure** | 失败后 | 必须 |
| **User Request** | 用户问"为什么" | 立即 |
| **Supervisor Challenge** | Supervisor 挑战 | 立即 |
| **Pre-Decision** | 关键决策前 | 推荐 |
| **Post-Decision** | 关键决策后 | 推荐 |

---

## 十、与 Supervisor 集成

### 10.1 Supervisor 监督反思

```python
class SupervisorReflectionCheck:
    """v7 Supervisor 检查反思质量。"""
    
    async def evaluate(self, reflection: Reflection) -> CheckResult:
        """评估反思质量。"""
        
        violations = []
        
        # 1. 必须有 evidence
        if not reflection.evidence:
            violations.append('no_evidence')
        
        # 2. 4 类信号必须齐全
        if not all([reflection.monitoring, reflection.evaluation, reflection.planning]):
            violations.append('incomplete_metacognition')
        
        # 3. 反理性化检查
        report = await RationalizationDetector.detect(reflection.evaluation)
        if report.detected:
            violations.append(f'rationalization:{",".join(report.indicators)}')
        
        # 4. supervisor 自己的评判
        supervisor_judgment = await self.supervisor_judge(reflection)
        if not supervisor_judgment.acceptable:
            violations.append(f'supervisor_disagree:{supervisor_judgment.reason}')
        
        if violations:
            return CheckResult(violation=True, details=violations, severity='warning')
        
        return CheckResult.ok()
```

### 10.2 Reflection 作为 Supervisor 输入

Supervisor 用 reflection 改进判断:

```python
class SupervisorWithReflections:
    """使用 reflection 的 Supervisor。"""
    
    async def make_judgment(self, state: KernelState) -> SupervisorJudgment:
        """判断时参考历史 reflection。"""
        
        # 检索相关反思
        relevant_reflections = await reflection_store.find_relevant({
            'goal': state.goal.description,
            'context': state.context,
        })
        
        # 综合当前 state + 历史反思
        prompt = SUPERVISOR_WITH_REFLECTIONS_PROMPT.format(
            state=state.model_dump(),
            reflections=relevant_reflections,
        )
        
        return await llm.generate(prompt, schema=SupervisorJudgmentSchema)
```

---

## 十一、案例研究

### 11.1 案例:失败反思

```
任务: 实现 user authentication
结果: 失败(单元测试 70% 通过)

Reflection:
  Monitoring: "代码生成后测试未全过"
  Evaluation:
    confidence_before: 0.9
    actual_success: 0.7
    evidence_for: [测试用例存在]
    evidence_against: [
      file_line: src/auth.py:45 "missing input validation",
      file_line: src/auth.py:78 "SQL injection risk",
    ]
  Planning: "重做 auth.py 中的输入验证和 SQL 防护"
  Adjustment: "使用 parameterized queries, 添加 input sanitization"
  
  反思触发 Skill 提取:
    skill: 'security-input-validation'
    description: 'Always validate and sanitize user input'
    
Rationalization Check:
  - 评估有具体文件:行证据 ✓
  - confidence 调整合理 ✓
  - Adjustment 有具体方案 ✓
  - 无 cherry-picking ✓
  → 通过
```

### 11.2 案例:反理性化捕获

```
Agent 输出: "我确信这个实现正确"
实际: 代码有 bug

Rationalization Detector:
  - confidence 0.95 但实际失败
  - 无反证
  - 缺乏 file:line 证据
  
→ 触发反理性化
→ Supervisor 介入
→ 强制 Devil's Advocate
→ Agent 重新审视
→ 发现 bug
```

---

## 十二、反思与 4 类学习信号(v5/v6)

### 12.1 4 类学习信号(v5/v6 继承)

| 信号 | 触发 | v7 增强 |
|------|------|---------|
| Skill | 成功方法 | 提取 + Curator + 反理性化 |
| Reflection | 异常 | 形式化证据要求 |
| Belief | 新事实 | Bayesian 更新 + I-12 |
| Strategy | 反馈 | 调整策略 + 持久化 |

### 12.2 v7 反思就是 Reflection 信号的形式化

v7 的 self_reflection.md 是 v5/v6 Reflection 的严格化版本。

---

## 十三、反思

**反思 1**:LLM 反思的真实性
- LLM 反思可能是表演(perfunctory)
- v7 用反理性化 + Supervisor 验证
- 必须有 file:line 证据

**反思 2**:反思成本
- 每 Operation 反思增加 1 次 LLM 调用
- v7 用低频高质量策略(关键节点反思)

**反思 3**:反思的有效性
- 反思 → Skill → 重复任务更快
- v7 用 Effectiveness 追踪持续评估

**反思 4**:过度反思
- 反思频繁会拖慢执行
- v7 用 Supervisor 控制频率

---

> **下一篇**:[70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md) — 4 类学习信号 + Curator