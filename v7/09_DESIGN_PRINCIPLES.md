# 09 · 设计原则与反模式(Design Principles & Anti-Patterns)

> v7 设计原则总结 + 必须避免的反模式。

---

## 一、12 条设计原则

### 原则 1:单一职责(Single Responsibility)

每个组件只有一个变更理由。
- Kernel 只调度,不实现 LLM
- Executor 只执行,不决策
- Critic 只评估,不强制

### 原则 2:开闭原则(Open-Closed)

对扩展开放,对修改关闭。
- Plugin 系统允许新功能
- Adapter 接口允许新 backend
- Blueprint 允许新生态

### 原则 3:里氏替换(Liskov Substitution)

子类型必须可替换父类型。
- 所有 ModelAdapter 必须可替换
- 所有 SandboxAdapter 必须可替换

### 原则 4:接口隔离(Interface Segregation)

多个专用接口优于一个通用接口。
- Model / Sandbox / Memory 各自独立 Adapter

### 原则 5:依赖倒置(Dependency Inversion)

依赖抽象,不依赖具体。
- Kernel 依赖 Adapter 接口,不依赖 SQLite / Postgres

### 原则 6:DRY(Don't Repeat Yourself)

避免重复代码/逻辑。
- 共享 BeliefStore / SkillLibrary

### 原则 7:YAGNI(You Aren't Gonna Need It)

不实现未明确需要的功能。
- v7 Phase 1 只做最小可用版本

### 原则 8:KISS(Keep It Simple)

简单优于复杂。
- 形式化方法,但不过度工程

### 原则 9:Composition Over Inheritance

组合优于继承。
- Agent Profile 组合能力,不继承

### 原则 10:Fail Fast, Fail Safe

早失败,安全失败。
- 严格类型校验
- Saga 回滚

### 原则 11:Defense in Depth

纵深防御。
- Schema 校验 + Policy 检查 + Invariant 强制 + 监督者

### 原则 12:Observability First

可观测性优先。
- OTel first-class(I-6)
- 每个 Operation 必有 span

---

## 二、20 个反模式(必须避免)

### 2.1 LLM 相关反模式

| 反模式 | 后果 | v7 避免 |
|--------|------|---------|
| 信任 LLM 自评 | 同源偏差 | 独立 Supervisor |
| 单 prompt 包打天下 | 难维护 | 组件化 Prompt |
| 不验证 LLM 输出 | 幻觉传播 | 5 级校验 |
| 频繁重建 system prompt | Cache miss | 字节稳定(I-4) |
| 把 context 塞 system prompt | Cache 失效 | user message prefix |

### 2.2 系统设计反模式

| 反模式 | 后果 | v7 避免 |
|--------|------|---------|
| 单点故障 | 全局不可用 | 多 instance + Supervisor |
| 无形式化保证 | 不可验证 | 7 定理 + 12 不变量 |
| 隐式状态 | 不可重放 | append-only log(I-3) |
| 字符串错误 | 不可编程 | V7Error class(I-7) |
| Magic numbers | 不可理解 | 配置 + schema |
| 深度继承 | 难调试 | 组合 |
| 同步阻塞 | 性能差 | async everywhere |
| 资源无锁 | race condition | Priority Inheritance(I-11) |
| 无超时 | hang | Durability settings |
| 单一 language | 难扩展 | Adapter |

### 2.3 多 Agent 反模式

| 反模式 | 后果 | v7 避免 |
|--------|------|---------|
| 循环等待 | 死锁 | WFG 检测(I-10) |
| 资源竞争 | race | 资源仲裁(I-11) |
| 决策冲突 | 不一致 | Consensus 协议 |
| 经验式任务分配 | 不可靠 | CNP 形式化 |
| 隐式契约 | 不可追溯 | Contract first-class |

### 2.4 PMP 反模式

| 反模式 | 后果 | v7 避免 |
|--------|------|---------|
| 无 RACI | 责任不清 | RACI matrix |
| 无风险登记 | 风险失控 | Risk Register + FMEA |
| 无变更控制 | 范围蠕变 | Change Control |
| 无基线 | 不可比 | 3 类 Baseline |
| 无 WBS | 任务不清 | WBS + 8/80 规则 |

---

## 三、决策框架

### 3.1 何时选 Workflow / Agent

| 任务特征 | 选择 |
|---------|------|
| 步骤数已知 | Workflow |
| 步骤顺序固定 | Workflow |
| 需 deterministic gate | Workflow |
| 需 SLA | Workflow |
| 步骤不可预测 | Agent |
| 任务开放 | Agent |

**默认推 Workflow**(Anthropic 哲学)。

### 3.2 何时选 MemoryProvider backend

| 场景 | 选择 |
|------|------|
| 单机,小规模 | v7-local(SQLite) |
| 跨 session personalization | Honcho |
| 自动记忆提取 | mem0 |
| 长期 + 检索 | supermemory |
| 时序记忆 | Zep |

### 3.3 何时用 Monitor-Actor

| 场景 | 策略 |
|------|------|
| 低风险高频 | passive |
| 标准任务 | active |
| 高风险低频 | invasive |

---

## 四、详细反模式:详细讨论

### 4.1 反模式:信任 LLM 自评

```python
# ❌ 反模式
result = await llm.generate(prompt)
if "good" in result.lower():           # 字符串匹配!
    return "success"

# ✅ v7 推荐
result = await llm.generate(prompt)
supervisor_judgment = await supervisor.evaluate(result)
if supervisor_judgment.passed:
    return "success"
```

### 4.2 反模式:不验证 LLM 输出

```python
# ❌ 反模式
response = await llm.generate(prompt)
return response.content

# ✅ v7 推荐
response = await llm.generate(prompt, schema=ExpectedSchema)
parsed = ExpectedSchema.model_validate_json(response.content)  # 强制 schema
return parsed
```

### 4.3 反模式:频繁重建 system prompt

```python
# ❌ 反模式
def make_system_prompt(beliefs):
    parts = [BASE, *beliefs]                # 每次 belief 变 → rebuild
    return '\n'.join(parts)

# ✅ v7 推荐
def build_user_message(text, beliefs):
    # 静态 system prompt 锁定
    # 动态 belief 走 user message
    prefix = f"<beliefs>{beliefs}</beliefs>\n\n"
    return prefix + text
```

### 4.4 反模式:无形式化保证

```python
# ❌ 反模式
async def process(task):
    """希望一切顺利"""
    ...

# ✅ v7 推荐
async def process(task):
    # I-8 检查需求一致
    await assert_requirement_consistency(task)
    # I-9 检查 liveness
    assert_task_liveness(task)
    # I-10 检查 deadlock
    await assert_deadlock_free(state)
    # I-11 检查 race
    await assert_race_safe(resource)
    # I-12 propagation
    await propagate_constraints(...)
    ...
```

---

## 五、反思

**反思 1**:原则数量
- 12 原则 = 适中
- 多了记不住,少了不全面

**反思 2**:反模式
- 20 个覆盖主要风险
- 实践会暴露新的

**反思 3**:违反原则的代价
- 短期:看起来简单
- 长期:维护灾难

**反思 4**:原则 vs 实践
- 原则是指导,不是教条
- v7 在适当处灵活

---

> **下一篇**:[25_STRUCTURED_ERRORS.md](./25_STRUCTURED_ERRORS.md) — 结构化错误