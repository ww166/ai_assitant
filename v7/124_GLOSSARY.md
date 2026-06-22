# 124 · 术语表(Glossary)

> v7 核心术语定义,统一命名,便于跨文档理解。

---

## A

### Action
v7 原语之一。Plan 步骤的具体执行动作。详见 [21_PRIMITIVES.md](./21_PRIMITIVES.md)。

### Adapter
v7 后端抽象接口。5 个 Adapter: Persistence / Sandbox / Memory / Model / Channel。详见 [40-93 系列](./40_MEMORY_ARCHITECTURE.md)。

### Agent
v7 Agent 是可复用的配置 + 代码模块,通过 `agents/<name>.py` 定义。详见 [22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md)。

### Agent Card (A2A)
A2A 协议中描述 Agent 能力的 JSON manifest。详见 [53_A2A_INTEGRATION.md](./53_A2A_INTEGRATION.md)。

### AgentInstance
v7 Agent 的运行时实例,有 ULID。详见 [22](./22_RUNTIME_HIERARCHY.md)。

### ANN
Approximate Nearest Neighbor。Vector 检索算法。

### Anthropic
Claude LLM 提供方。v7 通过 LiteLLM 集成。

### APM
Application Performance Monitoring。v7 用 OpenTelemetry。

### A2A
Agent2Agent 协议。Google 主导。详见 [53](./53_A2A_INTEGRATION.md)。

### A2AMessage
A2A 协议消息单元。包含 parts(text / file / data)。

### Auction
v7 多 Agent 任务分配机制。详见 [35_AUCTION.md](./35_AUCTION.md)。

---

## B

### Baseline
v7 项目基线。Scope / Schedule / Cost 三类。详见 [104_CHANGE_CONTROL.md](./104_CHANGE_CONTROL.md)。

### Bayesian Update
v7 Belief 更新算法。详见 [42_BELIEF_STORE.md](./42_BELIEF_STORE.md)。

### Belief
v7 原语之一。世界模型的事实声明,带 confidence。详见 [21](./21_PRIMITIVES.md)。

### Bid
v7 拍卖 / CNP 的投标。

### Blueprint
v7 生态扩展模式。Flue 兼容。详见 [93_BLUEPRINT_ECOSYSTEM.md](./93_BLUEPRINT_ECOSYSTEM.md)。

### BDI
Belief-Desire-Intention。认知架构。v7 受其启发。

---

## C

### Cache Hit Rate
v7 不变量 I-4 度量。详见 [08_INVARIANTS.md](./08_INVARIANTS.md)。

### CCB
Change Control Board。v7 变更审批。详见 [104](./104_CHANGE_CONTROL.md)。

### Channel
v7 Adapter 之一。消息通道(CLI / Slack / Web 等)。

### ChatML
OpenAI 风格的对话格式。v7 用类似格式。

### CNP
Contract Net Protocol。v7 多 Agent 任务分配协议。详见 [34](./34_CONTRACT_NET.md)。

### Compaction
v7 I-4 唯一允许的 context 修改。详见 [02_PROTOCOL_IO](../v6/02_protocol_io.md) + [41_CONTEXT_ENGINEERING.md](./41_CONTEXT_ENGINEERING.md)。

### Consensus
v7 多 Agent 共识机制。Raft-inspired。详见 [36_CONSENSUS.md](./36_CONSENSUS.md)。

### Constraint
v7 原语之一(first-class)。约束条件。详见 [21](./21_PRIMITIVES.md)。

### Constraint Graph
v7 约束图。详见 [11](./11_CONSTRAINT_GRAPH.md)。

### Context Window
LLM 单次调用的最大 token 数。

### Contract
v7 原语之一。多 Agent 承诺。

### Cost Budget
v7 Goal 字段。每次任务成本上限。

### CPM
Critical Path Method。v7 任务调度算法。

### Curator
v7 Skill / Reflection 治理。详见 [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md)。

---

## D

### DAG
Directed Acyclic Graph。v7 任务依赖图。

### Deadlock
v7 不变量 I-10。详见 [37_DEADLOCK.md](./37_DEADLOCK.md)。

### Drift Detection
v7 需求漂移检测。T-2 定理。详见 [12](./12_REQUIREMENT_DRIFT.md)。

---

## E

### Episode
v7 L4 长期记忆。任务完整执行历史。详见 [40](./40_MEMORY_ARCHITECTURE.md)。

### EVM
Earned Value Management。PMP 度量。详见 [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md)。

---

## F

### Failure Mode
v7 FMEA 分析单元。详见 [110_FAILURE_MODES.md](./110_FAILURE_MODES.md)。

### FMEA
Failure Modes and Effects Analysis。

### Footprint Ladder
v7 哲学 6。能力扩展的 6 阶阶梯。详见 [01_PHILOSOPHY.md](./01_PHILOSOPHY.md)。

---

## G

### Goal
v7 原语之一。任务的目标。详见 [21](./21_PRIMITIVES.md)。

### Gossip
v7 Skill Library 同步协议。

---

## H

### Harness
v7 运行时环境。详见 [22](./22_RUNTIME_HIERARCHY.md)。

### Hermes
开源 Agent 框架。v7 部分借鉴。

### HTTP
Hypertext Transfer Protocol。v7 Channel Adapter 之一。

---

## I

### I-1 ~ I-12
v7 12 条不变量。详见 [08_INVARIANTS.md](./08_INVARIANTS.md)。

### Intent
v7 用户意图。详见 [17_INTENT_UNDERSTANDING.md](./17_INTENT_UNDERSTANDING.md)。

### Interaction Constraint
v7 用户交互约束。详见 [13](./13_INTERACTION_CONSTRAINTS.md)。

### Invariant
v7 不变量。必须成立的性质。

### Iteration Budget
v7 单次任务最大迭代次数。

---

## K

### Kanban
v6/v7 多 Agent 异步机制。详见 [32_KANBAN.md](./32_KANBAN.md)。

### Kernel
v7 微内核。详见 [20_KERNEL_ARCHITECTURE.md](./20_KERNEL_ARCHITECTURE.md)。

### Knowledge Graph
v7 L5 长期记忆的一部分。详见 [44_KNOWLEDGE_GRAPH.md](./44_KNOWLEDGE_GRAPH.md)。

---

## L

### L1 ~ L5
v7 5 层记忆。

### LLM
Large Language Model。

### LLM-as-Judge
v7 用 LLM 评判输出质量。

---

## M

### MCP
Model Context Protocol。Anthropic 主导。详见 [52](./52_MCP_INTEGRATION.md)。

### MCP Tool
MCP 协议的 Tool 原语。

### MCP Resource
MCP 协议的 Resource 原语。

### MCP Prompt
MCP 协议的 Prompt 原语。

### Monte Carlo
v7 风险模拟。详见 [103_RISK_REGISTER.md](./103_RISK_REGISTER.md)。

### Multi-Agent
v7 多 Agent 协作范式。

---

## N

### Neo4j
图数据库。v7 Knowledge Graph 后端之一。

### NIAH
Needle in a Haystack。Context 检索评估基准。

---

## O

### Observation
v7 原语之一。每次 Action 后的结果。详见 [21](./21_PRIMITIVES.md)。

### OCP
Open-Closed Principle。v7 Plugin 系统遵循。

### OCC
Optimistic Concurrency Control。v7 race resolution 策略之一。详见 [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md)。

### OTel
OpenTelemetry。v7 first-class 追踪标准。

### Orchestrator
v7 协调多 Agent 的中心 Agent。

---

## P

### P0 / P1 / P2
v7 优先级标签(P0 = critical / P1 = important / P2 = nice)。

### Persistence Adapter
v7 Adapter 之一。数据库抽象。

### Petri Net
v7 任务生命周期形式化模型。详见 [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)。

### Phase
v7 实施阶段。

### Philosophy (v7 12 条)
v7 设计哲学。详见 [01_PHILOSOPHY.md](./01_PHILOSOPHY.md)。

### Plan
v7 原语之一。达成目标的步骤。

### Plugin
v7 扩展机制。详见 [50_TOOL_SYSTEM.md](./50_TOOL_SYSTEM.md)。

### PMP
Project Management Professional。PMI 认证。

### PMBOK
Project Management Body of Knowledge。PMI 标准。

### Priority Inheritance
v7 资源竞争协议。T-4 定理。详见 [38](./38_RACE_RESOLUTION.md)。

### Prompt
v7 LLM 输入。

### Prompt Injection
v7 安全威胁。详见 [60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md)。

### Propagation
v7 I-12 约束传播。详见 [10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md)。

---

## Q

### Quality Assurance
v7 QA。详见 [80_QUALITY_ASSURANCE.md](./80_QUALITY_ASSURANCE.md)。

### Quorum
v7 一致性协议。详见 [36_CONSENSUS.md](./36_CONSENSUS.md)。

---

## R

### RACI
Responsible / Accountable / Consulted / Informed。v7 责任矩阵。详见 [102](./102_RACI.md)。

### Raft
共识算法。v7 Consensus 借鉴。详见 [36](./36_CONSENSUS.md)。

### Rationalization
v7 自反思中的问题。详见 [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md)。

### Reflection
v7 元认知反思。详见 [71](./71_SELF_REFLECTION.md)。

### Request
v7 原语之一。用户/系统请求。

### RPN
Risk Priority Number。FMEA 评分。详见 [110](./110_FAILURE_MODES.md)。

---

## S

### Sandbox Adapter
v7 Adapter 之一。执行环境抽象。

### Skill
v7 习得的能力。详见 [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md)。

### SLA
Service Level Agreement。

### SPAN
OpenTelemetry span。v7 自动 emit。

### State Chart
v7 任务生命周期建模。详见 [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)。

### Structured Errors
v7 不变量 I-7。错误是 class。

### Supervisor
v7 监督者(哲学 11)。详见 [39_SUPERVISION.md](./39_SUPERVISION.md)。

### Supervisor Check
v7 Supervisor 的检查项。

---

## T

### T-1 ~ T-7
v7 7 个形式化定理。详见 [02_THEORY.md](./02_THEORY.md)。

### Task
v7 业务层任务。详见 [14_TASK_MODELING.md](./14_TASK_MODELING.md)。

### TaskML
v7 任务建模语言。

### Thread
v7 Operation 内的 LLM 一轮。详见 [22](./22_RUNTIME_HIERARCHY.md)。

### Trace
OpenTelemetry trace。

---

## U

### ULID
Universally Unique Lexicographically Sortable Identifier。v7 默认 ID。

### User Channel
v7 用户交互通道。

---

## V

### V6MP / V7MP
v6/v7 Message Protocol。

### Value
v7 原语之一。效用评估。

### Vector Store
v7 向量存储。详见 [43_VECTOR_STORE.md](./43_VECTOR_STORE.md)。

### Verification
v7 5 级校验。详见 [16_TASK_VALIDATION.md](./16_TASK_VALIDATION.md)。

### Vickrey Auction
v7 第二价格拍卖。详见 [35_AUCTION.md](./35_AUCTION.md)。

### V7Error
v7 结构化错误基类。

---

## W

### Wait-For Graph (WFG)
v7 死锁检测图。详见 [37_DEADLOCK.md](./37_DEADLOCK.md)。

### WBS
Work Breakdown Structure。v7 任务分解。详见 [101_WBS.md](./101_WBS.md)。

### Workflow
v7 范式之一。代码主导的任务。

### Wound-Wait
v7 死锁预防协议。详见 [37](./37_DEADLOCK.md)。

---

## X / Y / Z

(暂无)

---

## 缩略语

| 缩略语 | 全称 |
|--------|------|
| **A2A** | Agent2Agent Protocol |
| **ABC** | Activity-Based Costing |
| **ACK** | Acknowledgement |
| **ACP** | Agent Communication Protocol |
| **ACT-R** | Adaptive Character of Thought-Rational |
| **AGI** | Artificial General Intelligence |
| **ANP** | Agent Network Protocol |
| **API** | Application Programming Interface |
| **AST** | Abstract Syntax Tree |
| **BPMN** | Business Process Model and Notation |
| **CAP** | Consistency Availability Partition |
| **CCB** | Change Control Board |
| **CD** | Continuous Deployment |
| **CI** | Continuous Integration |
| **CLI** | Command Line Interface |
| **CMDB** | Configuration Management Database |
| **CNP** | Contract Net Protocol |
| **CPM** | Critical Path Method |
| **CPU** | Central Processing Unit |
| **CSAT** | Customer Satisfaction |
| **DACI** | Driver Approver Contributor Informed |
| **DB** | Database |
| **DLS** | Dwork Lynch Stockmeyer |
| **DSL** | Domain Specific Language |
| **DTO** | Data Transfer Object |
| **EB** | ExaByte |
| **EVM** | Earned Value Management |
| **FMEA** | Failure Modes and Effects Analysis |
| **FTS** | Full Text Search |
| **GB** | GigaByte |
| **GUI** | Graphical User Interface |
| **HCI** | Human-Computer Interaction |
| **HTTP** | HyperText Transfer Protocol |
| **IAM** | Identity and Access Management |
| **IDE** | Integrated Development Environment |
| **IETF** | Internet Engineering Task Force |
| **JSON** | JavaScript Object Notation |
| **JSON-RPC** | JSON Remote Procedure Call |
| **KB** | KiloByte |
| **LGTM** | Looks Good To Me |
| **LLM** | Large Language Model |
| **LTL** | Linear Temporal Logic |
| **MB** | MegaByte |
| **MCP** | Model Context Protocol |
| **MFA** | Multi-Factor Authentication |
| **ML** | Machine Learning |
| **MVP** | Minimum Viable Product |
| **NFR** | Non-Functional Requirement |
| **NPS** | Net Promoter Score |
| **OAS** | OpenAPI Specification |
| **OCC** | Optimistic Concurrency Control |
| **ORM** | Object-Relational Mapping |
| **OS** | Operating System |
| **OTel** | OpenTelemetry |
| **PBFT** | Practical Byzantine Fault Tolerance |
| **PDDL** | Planning Domain Definition Language |
| **PERT** | Program Evaluation Review Technique |
| **PII** | Personally Identifiable Information |
| **PMP** | Project Management Professional |
| **PMBOK** | Project Management Body of Knowledge |
| **PRD** | Product Requirements Document |
| **QA** | Quality Assurance |
| **RACI** | Responsible Accountable Consulted Informed |
| **REST** | Representational State Transfer |
| **RL** | Reinforcement Learning |
| **RM** | Reward Model |
| **RPN** | Risk Priority Number |
| **RPO** | Recovery Point Objective |
| **RTO** | Recovery Time Objective |
| **SLA** | Service Level Agreement |
| **SLO** | Service Level Objective |
| **SME** | Subject Matter Expert |
| **SOAR** | Security Orchestration Automation Response |
| **SOP** | Standard Operating Procedure |
| **SSE** | Server-Sent Events |
| **TLA+** | Temporal Logic of Actions Plus |
| **TLS** | Transport Layer Security |
| **UCB** | Upper Confidence Bound |
| **UI** | User Interface |
| **ULID** | Universally Unique Lexicographically Sortable Identifier |
| **URL** | Uniform Resource Locator |
| **UUID** | Universally Unique Identifier |
| **VM** | Virtual Machine |
| **VoI** | Value of Information |
| **WFG** | Wait-For Graph |
| **WBS** | Work Breakdown Structure |
| **W3C** | World Wide Web Consortium |
| **XML** | eXtensible Markup Language |
| **XSS** | Cross-Site Scripting |
| **YAML** | YAML Ain't Markup Language |

---

## 命名约定

| 类型 | 命名 | 示例 |
|------|------|------|
| 类 | PascalCase | `KernelState` |
| 函数 | snake_case | `update_belief` |
| 变量 | snake_case | `cost_budget_usd` |
| 常量 | UPPER_SNAKE | `MAX_ITERATION_BUDGET` |
| 文件 | snake_case | `kernel_loop.py` |
| 包 | lowercase | `v7/cognition/` |
| 私有 | _leading_underscore | `_internal_state` |
| ID 后缀 | `_id` | `goal_id` |
| 时间字段 | `_at` 后缀 | `created_at` |

---

> 文档结束。如需补充术语,请在 v7 issue tracker 提 PR。
> 返回 [README/00_FOUNDATION_MANIFEST.md](./00_FOUNDATION_MANIFEST.md)