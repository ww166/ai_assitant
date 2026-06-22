# 110 · 失败模式分析(Failure Modes and Effects Analysis, FMEA)

> v7 用 FMEA 系统化识别潜在失败模式,提前预防。

---

## 一、FMEA 简介

### 1.1 定义

FMEA(Failure Modes and Effects Analysis):
- 系统化识别组件潜在失败
- 评估失败影响
- 优先排序风险
- 制定预防措施

### 1.2 FMEA vs FTA

| 维度 | FMEA | FTA |
|------|------|-----|
| 视角 | 自下而上(组件→系统) | 自上而下(系统→组件) |
| 适用 | 组件已知 | 灾难已知 |
| 输出 | RPN 排序 | 故障树 |

v7 用 FMEA + FTA 互补。

---

## 二、v7 FMEA 实施

### 2.1 FMEA 评分

| 维度 | 范围 | 含义 |
|------|------|------|
| **S**everity(严重度) | 1-10 | 失败对系统的影响 |
| **O**ccurrence(发生率) | 1-10 | 失败发生频率 |
| **D**etection(检测度) | 1-10 | 失败被检测的难度(10=最难) |
| **RPN**(风险优先数) | S × O × D | 综合风险 |

### 2.2 v7 主要失败模式

#### (a) LLM 相关失败

| 失败模式 | S | O | D | RPN | 缓解 |
|---------|---|---|---|---|------|
| **Hallucination**(幻觉) | 9 | 6 | 7 | 378 | RAG + source citation + LLM-as-judge + 反理性化 |
| **Reasoning error** | 8 | 5 | 6 | 240 | CoT + Critic + Supervisor |
| **Bias**(偏见) | 7 | 6 | 8 | 336 | 多 LLM 投票 + 公平性测试 |
| **Jailbreak**(越狱) | 10 | 3 | 7 | 210 | 输入过滤 + 输出审计 |
| **Context overflow** | 7 | 4 | 3 | 84 | T-6 Compaction |
| **Slow inference** | 5 | 5 | 2 | 50 | 限流 + 降级 + 备用模型 |
| **Rate limit** | 6 | 6 | 1 | 36 | 限流 + retry + backoff |
| **API outage** | 8 | 3 | 1 | 24 | 多 provider fallback |

#### (b) 系统失败

| 失败模式 | S | O | D | RPN | 缓解 |
|---------|---|---|---|---|------|
| **Deadlock**(死锁) | 9 | 5 | 4 | 180 | T-3 检测 + 银行家 + Wound-Wait |
| **Race condition** | 8 | 6 | 6 | 288 | T-4 优先级继承 + OCC |
| **Cache miss**(缓存失效) | 5 | 4 | 2 | 40 | I-4 强制 + 监控 |
| **Memory leak** | 6 | 3 | 5 | 90 | OOM 监控 + restart |
| **Disk full** | 7 | 2 | 3 | 42 | 监控 + 自动清理 |
| **Network partition** | 8 | 3 | 4 | 96 | Quorum + retry |
| **Byzantine agent** | 9 | 4 | 8 | 288 | PBFT(P2) + 多 LLM 投票 |
| **Schema migration** | 7 | 3 | 5 | 105 | 版本化 + 双写 |

#### (c) 用户相关失败

| 失败模式 | S | O | D | RPN | 缓解 |
|---------|---|---|---|---|------|
| **Requirement drift** | 8 | 6 | 5 | 240 | I-8 / I-12 |
| **Constraint forgetting** | 7 | 7 | 5 | 245 | 13_INTERACTION_CONSTRAINTS + I-12 |
| **Ambiguous request** | 6 | 7 | 5 | 210 | 17_INTENT + 澄清 |
| **User cancel** | 4 | 4 | 1 | 16 | Saga rollback |
| **User error input** | 6 | 5 | 4 | 120 | 输入验证 + 提示 |

#### (d) 安全失败

| 失败模式 | S | O | D | RPN | 缓解 |
|---------|---|---|---|---|------|
| **Prompt injection** | 9 | 6 | 6 | 324 | 检测 + sanitize + 沙箱 |
| **PII leak** | 10 | 4 | 6 | 240 | PII 检测 + 加密 + 审计 |
| **Sandbox escape** | 10 | 2 | 7 | 140 | 强化沙箱 + seccomp |
| **Secret leak** | 10 | 3 | 6 | 180 | Secret manager + audit |
| **Unauthorized access** | 9 | 4 | 5 | 180 | IAM + 认证 |
| **MCP server malicious** | 9 | 3 | 7 | 189 | 白名单 + sandbox |

---

## 三、FMEA 自动化

```python
class V7FMEA:
    """v7 Failure Modes and Effects Analysis。"""
    
    async def identify_failure_modes(
        self,
        component: ComponentSpec,
    ) -> list[FailureMode]:
        """识别组件的失败模式。"""
        
        prompt = FMEA_IDENTIFICATION_PROMPT.format(
            component=component,
            historical_failures=await self._get_historical_failures(),
        )
        
        response = await llm.generate(prompt, schema=FMEAListSchema)
        
        failure_modes = []
        for fm in response.failure_modes:
            failure_modes.append(FailureMode(
                component=component.name,
                name=fm.name,
                description=fm.description,
                severity=fm.severity,
                occurrence=fm.occurrence,
                detection=fm.detection,
                rpn=fm.severity * fm.occurrence * fm.detection,
                mitigation=fm.mitigation,
                owner=fm.owner,
            ))
        
        return failure_modes
    
    async def prioritize(self, failure_modes: list[FailureMode]) -> list[FailureMode]:
        """按 RPN 排序。"""
        return sorted(failure_modes, key=lambda fm: fm.rpn, reverse=True)
    
    async def track_mitigation(
        self,
        failure_mode: FailureMode,
        action: MitigationAction,
    ) -> MitigationStatus:
        """跟踪缓解措施。"""
        ...
```

---

## 四、运行时 FMEA

### 4.1 实时失败检测

```python
class RuntimeFMEA:
    """v7 运行时 FMEA(检测正在发生的失败)。"""
    
    DETECTORS = {
        'hallucination': HallucinationDetector(),
        'deadlock': DeadlockDetector(),
        'race': RaceDetector(),
        'drift': DriftDetector(),
        'cost_overrun': CostOverrunDetector(),
        'time_overrun': TimeOverrunDetector(),
    }
    
    async def check(self, state: SystemState) -> list[FailureEvent]:
        """检查所有失败模式。"""
        
        events = []
        for detector_name, detector in self.DETECTORS.items():
            try:
                result = await detector.detect(state)
                if result.detected:
                    events.append(FailureEvent(
                        detector=detector_name,
                        severity=result.severity,
                        details=result.details,
                        timestamp=utcnow(),
                    ))
            except Exception as e:
                log.error(f'detector {detector_name} error: {e}')
        
        return events
```

---

## 五、FMEA → Risk Register

```python
async def fmea_to_risks(
    failure_modes: list[FailureMode],
) -> list[Risk]:
    """FMEA 转化为 Risk Register 条目。"""
    
    risks = []
    for fm in failure_modes:
        if fm.rpn > 100:  # 高 RPN
            risks.append(Risk(
                name=fm.name,
                description=fm.description,
                category=classify_category(fm),
                probability=fm.occurrence / 10,
                impact=fm.severity / 10,
                strategy='mitigate',
                response_plan=fm.mitigation,
                owner=fm.owner,
            ))
    
    return risks
```

---

## 六、案例研究

### 6.1 案例:LLM Agent 系统 FMEA

```
Component: PlannerAgent
Failure Modes:
1. "Hallucinates method not in Skill Library" (S=9, O=6, D=7, RPN=378)
   Mitigation: Constraint check before action
   
2. "Infinite replanning loop" (S=7, O=5, D=3, RPN=105)
   Mitigation: Replan budget + supervisor detection
   
3. "Cost explosion" (S=8, O=4, D=2, RPN=64)
   Mitigation: Cost budget enforcement + alert at 80%

Component: ExecutorAgent
Failure Modes:
1. "Tool returns wrong format" (S=8, O=4, D=4, RPN=128)
   Mitigation: Schema validation + retry
   
2. "Concurrent access to shared file" (S=8, O=6, D=6, RPN=288)
   Mitigation: File lock + OCC

Component: ConstraintGraph
Failure Modes:
1. "Cycle not detected" (S=8, O=3, D=5, RPN=120)
   Mitigation: T-2 DFS verification

2. "Propagation failure" (S=7, O=4, D=4, RPN=112)
   Mitigation: Supervisor I-12 check
```

---

## 七、与其他不变量集成

| 不变量 | FMEA 关系 |
|--------|----------|
| I-8 需求一致 | DriftDetector |
| I-9 Liveness | Stall detector |
| I-10 Deadlock-free | DeadlockDetector |
| I-11 Race-safe | RaceDetector |
| I-12 Propagation | PropagationChecker |
| I-7 Structured | Failure event |

---

## 八、反思

**反思 1**:FMEA 主观性
- S/O/D 评分主观
- v7 用历史数据校准

**反思 2**:运行时 vs 设计 FMEA
- 设计 FMEA 静态
- 运行时 FMEA 动态
- v7 两者结合

**反思 3**:RPN 阈值
- 100 是常用阈值
- v7 允许项目级配置

**反思 4**:FMEA 更新
- 新失败模式应加入
- v7 用 Curator 类似机制

---

> **下一篇**:[111_FALLBACK.md](./111_FALLBACK.md) — Fallback 策略