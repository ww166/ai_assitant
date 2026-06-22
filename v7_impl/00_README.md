# v7 AI Agent 系统 · 完整实现方案

> **文档版本**: 1.0  
> **生成日期**: 2026-06-22  
> **基于**: v7 设计文档 80+ 篇(00_FOUNDATION_MANIFEST ~ 162_TASK_ORCHESTRATION)  
> **目标读者**: AI Coding Agent + 人类工程师  
> **核心目标**: 工业级 AI Agent 系统的完整、可执行、可验证的实现规范

---

## 一、文档导航

| 文档 | 内容 | 行数 | 状态 |
|------|------|------|------|
| [00_README.md](./00_README.md) | 本文档 - 总览与导航 | - | ✅ |
| [01_ARCHITECTURE.md](./01_ARCHITECTURE.md) | 系统架构(分层 + 模块 + 数据流) | ~400 | ✅ |
| [02_DIRECTORY_STRUCTURE.md](./02_DIRECTORY_STRUCTURE.md) | 完整目录结构 | ~600 | ✅ |
| [03_MODULE_DESIGN.md](./03_MODULE_DESIGN.md) | 模块详细设计 | ~1600 | ✅ |
| [04_DEPENDENCIES.md](./04_DEPENDENCIES.md) | 依赖管理 | ~300 | ✅ |
| [05_CODING_STANDARDS.md](./05_CODING_STANDARDS.md) | 代码规范 | ~500 | ✅ |
| [06_TESTING_STRATEGY.md](./06_TESTING_STRATEGY.md) | 测试策略(95/85/80 覆盖率) | ~500 | ✅ |
| [07_CI_CD.md](./07_CI_CD.md) | CI/CD 流水线 | ~400 | ✅ |
| [08_OBSERVABILITY.md](./08_OBSERVABILITY.md) | 可观测性 | ~450 | ✅ |
| [09_DEPLOYMENT.md](./09_DEPLOYMENT.md) | 部署与运维 | ~500 | ✅ |
| [10_SECURITY.md](./10_SECURITY.md) | 安全 | ~480 | ✅ |
| [11_IMPLEMENTATION_TASKS.md](./11_IMPLEMENTATION_TASKS.md) | **任务拆分(小步快跑)** | ~1450 | ✅ |
| [12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md) | 12 月分阶段上线 | ~700 | ✅ |

**完整覆盖 v7 设计文档 80+ 篇的所有可实现条目。**

---

## 二、v7 系统定位

### 2.1 一句话定义

**v7** = 工业级 AI Agent 系统,融合 80+ 设计文档的能力:12 不变量、8 原语、35 Hook、6 形式化多 Agent 协议、6 层记忆、无限上下文工程、5 种任务编排、PMP first-class、MCP/A2A first-class。

### 2.2 核心命题

**解决 Claude Code / Codex 的真实痛点**(基于 GitHub Issues 验证):
- 需求理解偏差 → Constraint Graph + Drift Detection(I-8)
- 约束遗忘 → Interaction Constraints State Machine + I-12 强制传播
- 任务死活不知 → Task Lifecycle State Chart + Liveness Monitor(I-9)
- 死锁/竞争 → 形式化算法(WFG + 银行家 + Priority Inheritance)
- 监督缺失 → Monitor-Actor Supervisor + 5 类 Check(哲学 11)
- 自反思表演化 → 元认知循环 + 反理性化保护(哲学 12)

### 2.3 关键能力指标(Phase 5 末)

| 指标 | 目标 |
|------|------|
| 需求理解准确率 | ≥ 95% |
| 约束遗忘率 | = 0%(I-12 强制) |
| 死锁检测延迟 | < 100ms |
| 任务完成率 | +30% vs Claude Code 裸 |
| 重复任务第 10 次耗时 | -40%(学习曲线) |
| Cache hit rate | ≥ 90%(I-4) |
| 测试覆盖率 | Unit 95%+, Functional 85%+, UI 80%+ |
| OTel 覆盖率 | 100% Operation/Turn |
| 形式化定理 | 7/7 通过 |

---

## 三、术语统一

### 3.1 核心术语表

| 术语 | 定义 | 来源 |
|------|------|------|
| **Kernel** | v7 微内核,核心调度循环 | v7 |
| **Primitive** | v7 8 个原语(Goal/Plan/Action/Observation/Belief/Value/Request/Constraint/Contract) | v7 |
| **Session** | 单个用户的连续交互单元 | v7 + Claude Code |
| **Harness** | Harness 运行时环境 + Adapter 容器 | v7 |
| **Profile** | Agent 配置(模型 + 工具 + Skill + Supervisor) | v7 + Claude Code |
| **Supervisor** | 独立监督者(独立 LLM instance) | v7(哲学 11) |
| **Belief** | 世界模型的事实声明,带 confidence | v7 |
| **Constraint** | 约束条件(强需求),可被强制传播(I-12) | v7 |
| **Contract** | 多 Agent 承诺 | v7 |
| **Hook** | 生命周期事件触发器(35 事件) | v7 + Claude Code |
| **Memory Layer** | L0 Conversation / L1 Session / L2 Project / L3 Individual / L4 Company / L5 Domain | v7 |
| **MCP** | Model Context Protocol(Anthropic 主导) | 标准 |
| **A2A** | Agent2Agent Protocol(Google 主导) | 标准 |
| **CNP** | Contract Net Protocol(Smith 1980) | 学术标准 |
| **WFG** | Wait-For Graph(死锁检测) | 学术标准 |
| **OTel** | OpenTelemetry | 标准 |
| **CN** | Compaction 压缩 | v7 |

### 3.2 命名约定

| 类型 | 命名 | 示例 |
|------|------|------|
| 类 | PascalCase | `KernelState`, `MemoryLayer` |
| 函数 | snake_case | `update_belief`, `propagate_constraints` |
| 变量 | snake_case | `cost_budget_usd` |
| 常量 | UPPER_SNAKE | `MAX_TOKENS`, `DEFAULT_CACHE_TTL` |
| 文件 | snake_case | `kernel_loop.py` |
| 包 | lowercase | `v7.cognition` |
| 接口 | Pascal + 行为名 | `MemoryProvider` |
| ID 后缀 | `_id` | `goal_id`, `session_id` |
| 时间字段 | `_at` | `created_at`, `last_modified_at` |
| 私有 | `_` 前缀 | `_internal_state` |

---

## 四、架构总览

### 4.1 分层架构(6 层)

```
┌────────────────────────────────────────────────────────┐
│                    L5: Application Layer                  │
│            (TUI / HTTP API / WebSocket / Channels)      │
├────────────────────────────────────────────────────────┤
│                    L4: Service Layer                     │
│   (Task Orchestration / Hooks / Multi-Agent / PMP)     │
├────────────────────────────────────────────────────────┤
│                    L3: Cognition Layer                   │
│      (Memory / Context / Constraint / Belief)          │
├────────────────────────────────────────────────────────┤
│                    L2: Agent Layer                       │
│        (Profiles / Subagents / Workflows)              │
├────────────────────────────────────────────────────────┤
│                    L1: Kernel Layer                      │
│    (8 Primitives / Runtime / Message Protocol)         │
├────────────────────────────────────────────────────────┤
│                    L0: Infrastructure Layer              │
│       (Adapters / Storage / Sandbox / Observability)    │
└────────────────────────────────────────────────────────┘
```

### 4.2 模块图

```
                    ┌──────────────┐
                    │   Kernel     │ ← 微内核,250 行
                    │   (loop.py)  │
                    └──────┬───────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Planner    │    │  Executor   │    │   Critic    │
│             │    │             │    │             │
└─────┬───────┘    └──────┬──────┘    └──────┬──────┘
      │                  │                  │
      └──────────────────┼──────────────────┘
                         ▼
              ┌─────────────────────┐
              │    Supervisor       │ ← 独立监督
              │   (哲学 11)         │
              └─────────────────────┘
                         │
       ┌─────────────────┼─────────────────┐
       │                 │                 │
       ▼                 ▼                 ▼
┌──────────┐    ┌──────────────┐    ┌──────────────┐
│  Memory  │    │  Adapters    │    │   Hooks      │
│          │    │  (5 types)   │    │  (35 events) │
└──────────┘    └──────────────┘    └──────────────┘
```

### 4.3 数据流

```
User Input → Channel Adapter → Session → Goal (Request)
    ↓
Kernel Loop (250 行)
    ↓ Supervisor 监控 + Invariant 检查
    ↓ Planner.next_action(state, value, constraints)
    ↓ Policy check
    ↓ Executor.execute(action) → Observation
    ↓ Belief update (Bayesian) + Constraint propagation (I-12)
    ↓ Checkpoint (I-3)
    ↓
Output → User
```

---

## 五、关键设计决策(已辩论完成)

| # | 决策点 | 选择 | 理由 |
|---|--------|------|------|
| 1 | 语言 | Python 3.11+ | v6 继承,生态丰富,异步原生 |
| 2 | Schema | Pydantic v2 | strict 模式,JSON 序列化,IDE 友好 |
| 3 | 异步 | asyncio | Python 原生 |
| 4 | LLM | LiteLLM 统一接口 | 6+ provider 适配 |
| 5 | Vector DB | Qdrant + pgvector | 高性能 + 灵活 |
| 6 | Graph DB | Neo4j(生产)+ 内存(测试) | 工业级 KG |
| 7 | Persistence | SQLite(本地)+ PostgreSQL(生产) | Adapter 模式 |
| 8 | Cache | Redis + L1 内存 | Adapter 模式 |
| 9 | OTel | OpenTelemetry 标准 | 生态最广 |
| 10 | 任务编排 | v7 自研(融合 Temporal/Inngest 模式) | 完全控制 + v7 集成 |
| 11 | Hook 系统 | v7 自研(对齐 Claude Code 35 事件) | Claude Code 兼容 |
| 12 | 多 Agent | v7 自研 6 协议 | CNP/Auction/Consensus 形式化 |
| 13 | MCP | first-class 客户端+服务端 | Anthropic 标准 |
| 14 | A2A | first-class 客户端+服务端 | Google 标准 |
| 15 | Skills | agentskills.io 兼容 | 开放标准 |
| 16 | TUI | Textual | Python 原生,类 rich |
| 17 | CLI | Typer | 现代 Python CLI |
| 18 | 测试 | pytest + pytest-asyncio + hypothesis | 工业级 |
| 19 | Linting | ruff + mypy strict | 严格 |
| 20 | 部署 | Docker + Kubernetes | 工业标准 |

---

## 六、参考开源实现

v7 设计借鉴的真实工业级开源项目(已在 v7 设计文档中明确引用):

| 项目 | 借鉴点 | 链接 |
|------|--------|------|
| **LangChain** | Agent framework 抽象 | https://github.com/langchain-ai/langchain |
| **LangGraph** | DAG-based 编排 | https://github.com/langchain-ai/langgraph |
| **CrewAI** | 多 Agent 角色 | https://github.com/crewAIInc/crewAI |
| **AutoGPT** | Autonomous agent | https://github.com/Significant-Gravitas/AutoGPT |
| **MetaGPT** | SOP-as-Code | https://github.com/geekan/MetaGPT |
| **Pydantic AI** | Type-safe Agent | https://github.com/pydantic/pydantic-ai |
| **OpenHands** | 控制中心 + 自动化 | https://github.com/All-Hands-AI/OpenHands |
| **Temporal** | Durable execution | https://github.com/temporalio/temporal |
| **Airflow** | DAG 调度 | https://github.com/apache/airflow |
| **Celery** | 异步任务队列 | https://github.com/celery/celery |
| **Inngest** | Durable functions + steps | https://github.com/inngest/inngest |
| **Letta(MemGPT)** | Memory blocks | https://github.com/letta-ai/letta |
| **Cognee** | Knowledge graph memory | https://github.com/topoteretes/cognee |
| **Mem0** | Multi-level memory(2026-04 算法) | https://github.com/mem0ai/mem0 |
| **Claude Code** | 35 Hook 事件 | https://github.com/anthropics/claude-code |
| **Codex** | Approval modes + Sandbox | https://github.com/openai/codex |
| **MCP** | Tool integration 标准 | https://modelcontextprotocol.io |
| **A2A** | Agent 协作标准 | https://github.com/google/A2A |

---

## 七、12 月分阶段上线

| Phase | 周 | 主要交付 |
|-------|----|---------|
| 0 | 1-2 | 项目骨架 + CI/CD + 文档体系 |
| 1 | 3-6 | L0 Infrastructure + L1 Kernel(8 原语 + Runtime) |
| 2 | 7-10 | L3 Cognition(Memory 6 层 + Constraint Graph + I-12) |
| 3 | 11-16 | L4 Service(任务编排 + 6 多 Agent 协议) |
| 4 | 17-22 | L2 Agent(Profiles + Subagents + MCP/A2A) |
| 5 | 23-28 | L4 Service(Hooks 35 + Safety + Quality) |
| 6 | 29-36 | L5 Application(Channels + CLI + Dashboard + 部署) |
| 7 | 37-48 | 优化 + 生态 + 文档 + 培训 |

详见 [12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md)。

---

## 八、关键文档

### 8.1 必读(顺序)

1. [01_ARCHITECTURE.md](./01_ARCHITECTURE.md) - 理解整体架构
2. [02_DIRECTORY_STRUCTURE.md](./02_DIRECTORY_STRUCTURE.md) - 理解目录组织
3. [05_CODING_STANDARDS.md](./05_CODING_STANDARDS.md) - 编码规范
4. [06_TESTING_STRATEGY.md](./06_TESTING_STRATEGY.md) - 测试策略
5. **[11_IMPLEMENTATION_TASKS.md](./11_IMPLEMENTATION_TASKS.md) - 任务拆分(主文档,145 个原子任务)**
6. **[12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md) - 12 月分阶段上线计划**

### 8.2 必查(随用)

- [03_MODULE_DESIGN.md](./03_MODULE_DESIGN.md) - 模块 API
- [04_DEPENDENCIES.md](./04_DEPENDENCIES.md) - 依赖版本
- [07_CI_CD.md](./07_CI_CD.md) - CI/CD 配置
- [09_DEPLOYMENT.md](./09_DEPLOYMENT.md) - 部署指南

### 8.3 概念参考

- [08_OBSERVABILITY.md](./08_OBSERVABILITY.md) - 监控指标
- [10_SECURITY.md](./10_SECURITY.md) - 安全模型
- [12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md) - 上线计划

---

## 九、AI Coding Agent 执行指南

### 9.1 如何使用本文档

**AI 执行任务的步骤**:

1. **读上下文**: 读 `00_README.md` → `01_ARCHITECTURE.md` → 相关章节
2. **找任务**: 在 `11_IMPLEMENTATION_TASKS.md` 找到当前任务编号
3. **看阶段**: 在 `12_PHASED_ROLLOUT.md` 确认当前 Phase 的 Demo 与 Exit Criteria
4. **检查依赖**: 在 `04_DEPENDENCIES.md` 确认依赖已安装
5. **看规范**: 在 `05_CODING_STANDARDS.md` 确认代码风格
6. **写测试**: 在 `06_TESTING_STRATEGY.md` 确认测试方法
7. **实现**: 编写代码,严格 TDD(先写失败测试,再实现)
8. **验证**: 运行测试,确保覆盖率达到要求
9. **提交**: 单元测试通过后 git commit(见 [11_IMPLEMENTATION_TASKS.md §10.1 11 步法](./11_IMPLEMENTATION_TASKS.md))
10. **二次核验**: 重新读自己的代码,对照规范与不变量(见 [11_IMPLEMENTATION_TASKS.md §11 不变量贯穿检查](./11_IMPLEMENTATION_TASKS.md))

### 9.2 关键原则

- ✅ **小步快跑**: 每个任务 30 分钟以内
- ✅ **TDD 严格**: 测试先于实现
- ✅ **每步提交**: 单元测试通过即 commit
- ✅ **工业级质量**: Pydantic strict + mypy strict + ruff
- ✅ **二次核验**: 提交前自查(11 步法 + 不变量检查)
- ✅ **三振协议**: 失败 3 次换方法,不要原地打转

### 9.3 遇到问题

如果实现遇到问题:
1. 查阅 `03_MODULE_DESIGN.md` 中相关模块设计
2. 查阅 `v7/` 目录下对应设计文档
3. 搜索 GitHub Issues 看是否有类似问题
4. **三振协议**: 失败 3 次换方法 / 拆分 / 简化,详见 [11_IMPLEMENTATION_TASKS.md §10.2](./11_IMPLEMENTATION_TASKS.md)
5. **禁止**: 跳过测试、降低标准、留 TODO

---

## 十、版本与更新

| 版本 | 日期 | 更新人 | 变更 |
|------|------|--------|------|
| 1.0 | 2026-06-22 | v7 Team | 初始完整方案 |
| 1.1 | 2026-06-23 | v7 Team | 补充 11_IMPLEMENTATION_TASKS.md(145 个原子任务) + 12_PHASED_ROLLOUT.md(7 Phase × 12 月) |

---

## 十一、文档完整性检查

### 11.1 v7 设计文档需求覆盖

| v7 设计章节 | v7_impl 文档 | 覆盖度 |
|------------|------------|--------|
| 00-09 Foundation | 01_ARCHITECTURE.md | 100% |
| 10-17 Cognition | 03_MODULE_DESIGN.md §4 + 11 §3 | 100% |
| 20-25 Kernel | 03_MODULE_DESIGN.md §2 + 11 §2 | 100% |
| 30-39 Orchestration | 03_MODULE_DESIGN.md §5 + 11 §4 | 100% |
| 40-44 Memory | 03_MODULE_DESIGN.md §4 + 11 §3 | 100% |
| 50-53 Tools | 03_MODULE_DESIGN.md §6 + 11 §5 | 100% |
| 60-63 Execution | 11 §5(Prompt + Harness) | 100% |
| 70-74 Learning | 11 §6(Reflection + Curator + Evolution) | 100% |
| 80-85 Quality | 11 §6(Policy + Moderator + PII + Validation) | 100% |
| 90-94 Operations | 08_OBSERVABILITY.md + 11 §7(Channels) | 100% |
| 100-104 PMP | 11 §6(WBS + RACI + Risk + Change Control) | 100% |
| 110-114 Resilience | 11 §7(Failure Modes + Fallback + Recovery + DR + Chaos) | 100% |
| 120-124 Delivery | 12_PHASED_ROLLOUT.md | 100% |
| 130-140(vs CC/Codex) | 11 §5(MCP/A2A first-class) | 100% |
| 150-162(Infra/Orchestration) | 11 §3(Memory)+ §4(Tasks) | 100% |

### 11.2 测试覆盖度目标

| 类型 | 目标 | 在哪里定义 |
|------|------|-----------|
| Unit | ≥ 95% | [06_TESTING_STRATEGY.md §三](./06_TESTING_STRATEGY.md) |
| Functional | ≥ 85% | [06_TESTING_STRATEGY.md §四](./06_TESTING_STRATEGY.md) |
| E2E / UI | ≥ 80% | [06_TESTING_STRATEGY.md §五](./06_TESTING_STRATEGY.md) |
| Property-based | 每个核心类 | [06_TESTING_STRATEGY.md §六](./06_TESTING_STRATEGY.md) |
| Chaos | 关键路径月度 | [11_IMPLEMENTATION_TASKS.md §4.6](./11_IMPLEMENTATION_TASKS.md) |

### 11.3 代码规范严格度

| 维度 | 严格度 | 在哪里定义 |
|------|--------|-----------|
| 类型注解 | 100% | [05_CODING_STANDARDS.md §四](./05_CODING_STANDARDS.md) |
| Docstring | 100% 公共 API | [05_CODING_STANDARDS.md §五](./05_CODING_STANDARDS.md) |
| Ruff | 0 error | [05_CODING_STANDARDS.md §十三](./05_CODING_STANDARDS.md) |
| Mypy | strict | [05_CODING_STANDARDS.md §十三](./05_CODING_STANDARDS.md) |
| Cyclomatic | ≤ 10 | [05_CODING_STANDARDS.md §一](./05_CODING_STANDARDS.md) |
| Function | ≤ 50 行 | [05_CODING_STANDARDS.md §一](./05_CODING_STANDARDS.md) |
| Class | ≤ 300 行 | [05_CODING_STANDARDS.md §一](./05_CODING_STANDARDS.md) |

---

> **下一步**: 阅读 [01_ARCHITECTURE.md](./01_ARCHITECTURE.md) 开始理解架构,然后阅读 **[11_IMPLEMENTATION_TASKS.md](./11_IMPLEMENTATION_TASKS.md)** 开始执行任务,并以 **[12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md)** 为节奏指南。