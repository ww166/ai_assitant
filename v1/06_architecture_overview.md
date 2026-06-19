# 06 · 整体架构

> AI原生助手系统的整体架构设计：分层模型、核心抽象、数据流、控制流。

---

## 一、设计原则回顾

在进入具体架构前，重申我们的核心设计原则：

1. **AI Native**：AI是系统的原生基底
2. **First Principles**：基于根本事实推导
3. **Industrial Grade**：工业级可靠性
4. **Layered Cognition**：认知分层
5. **Multi-Agent Symbiosis**：多智能体共生
6. **Closed-Loop Evolution**：闭环进化
7. **Observable by Default**：默认可观测
8. **Secure by Design**：架构级安全
9. **Human-in-the-Loop**：人在回路
10. **Cost-Aware**：成本感知

---

## 二、分层架构

### 2.1 七层架构模型

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 7 · 用户交互层（User Interface Layer）                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  CLI / Web UI / API / Streaming / Voice / Vision   │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 6 · 应用服务层（Application Service Layer）          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Task Service │ Project Service │ Knowledge Service│   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 5 · 编排调度层（Orchestration Layer）                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Scheduler │ Resource Manager │ Workflow Engine    │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 4 · 智能体协作层（Agent Collaboration Layer）        │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Meta Agent │ Team Agents │ Specialist Agents       │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 3 · 认知推理层（Cognition Layer）                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Understanding │ Planning │ Reasoning │ Reflection  │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 2 · 记忆上下文层（Memory & Context Layer）           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Working│Episodic│Semantic│Procedural│External Memory│   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  Layer 1 · 基础能力层（Foundation Layer）                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  LLM Gateway │ Tool Runtime │ Skill Runtime         │   │
│  │  Prompt Library │ Sandbox │ Observability          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 各层职责

#### Layer 1 · 基础能力层

**职责**：提供所有上层依赖的基础能力

**核心组件**：
- **LLM Gateway**：统一的LLM调用入口，多模型路由
- **Tool Runtime**：工具的执行环境
- **Skill Runtime**：技能的执行环境
- **Prompt Library**：提示词模式库
- **Sandbox**：代码执行的沙箱
- **Observability**：可观测性基础设施

**接口**：低阶API，供上层调用

#### Layer 2 · 记忆上下文层

**职责**：管理所有记忆与上下文

**核心组件**：
- **Working Memory**：当前任务的工作记忆
- **Episodic Memory**：情景记忆（执行经历）
- **Semantic Memory**：语义记忆（抽象知识）
- **Procedural Memory**：程序性记忆（流程技能）
- **External Memory**：外部记忆（持久知识库）

**接口**：记忆读写API、上下文工程API

#### Layer 3 · 认知推理层

**职责**：实现高级认知功能

**核心组件**：
- **Understanding**：意图理解
- **Planning**：任务规划
- **Reasoning**：推理引擎
- **Reflection**：反思引擎

**接口**：认知任务API

#### Layer 4 · 智能体协作层

**职责**：多智能体的组织与协作

**核心组件**：
- **Meta Agent**：元智能体，统揽全局
- **Team Agents**：团队智能体
- **Specialist Agents**：专家智能体

**接口**：智能体注册、调用、协作API

#### Layer 5 · 编排调度层

**职责**：任务的编排、调度、资源管理

**核心组件**：
- **Scheduler**：调度器
- **Resource Manager**：资源管理器
- **Workflow Engine**：工作流引擎
- **Conflict Resolver**：冲突解决器

**接口**：调度API、资源申请API

#### Layer 6 · 应用服务层

**职责**：面向用户场景的应用服务

**核心组件**：
- **Task Service**：任务服务
- **Project Service**：项目服务
- **Knowledge Service**：知识服务
- **Collaboration Service**：协作服务

**接口**：业务API

#### Layer 7 · 用户交互层

**职责**：与用户的接口

**核心组件**：
- **CLI**：命令行
- **Web UI**：Web界面
- **API**：编程接口
- **Streaming**：流式接口
- **Voice**：语音接口
- **Vision**：视觉接口

**接口**：用户交互协议

### 2.3 跨层关注点（Cross-Cutting Concerns）

以下关注点贯穿所有层：

1. **可观测性**：所有层的所有操作都有日志、指标、追踪
2. **安全**：所有层的危险操作都有权限检查
3. **成本**：所有LLM调用都有成本计算
4. **质量**：所有输出都有质量评估
5. **错误处理**：所有层都有统一的错误处理

---

## 三、核心抽象

### 3.1 任务（Task）

**定义**：用户或系统需要完成的工作单元。

**结构**：
```typescript
interface Task {
  id: string;                    // 任务唯一标识
  parentId?: string;             // 父任务ID
  type: TaskType;                // 任务类型
  title: string;                 // 任务标题
  description: string;           // 任务详细描述
  requirements: Requirement[];   // 需求列表
  constraints: Constraint[];     // 约束条件
  inputs: Input[];               // 输入
  outputs: OutputSpec;           // 输出规格
  successCriteria: Criteria[];   // 成功标准
  priority: Priority;            // 优先级
  status: TaskStatus;            // 状态
  dependencies: string[];        // 依赖任务
  subtasks: string[];            // 子任务
  assignedAgent?: string;        // 分配的智能体
  estimatedCost?: CostEstimate;  // 估算成本
  actualCost?: ActualCost;       // 实际成本
  deadline?: Date;               // 截止时间
  createdAt: Date;
  updatedAt: Date;
  metadata: Record<string, any>;
}
```

### 3.2 智能体（Agent）

**定义**：具有自主决策能力的执行单元。

**结构**：
```typescript
interface Agent {
  id: string;
  type: AgentType;               // 智能体类型
  role: string;                  // 角色
  capabilities: Capability[];    // 能力清单
  tools: string[];               // 可用工具
  skills: string[];              // 可用技能
  memory: MemoryScope;           // 记忆范围
  context: ContextConfig;        // 上下文配置
  autonomyLevel: AutonomyLevel;  // 自主性等级
  costBudget: CostBudget;        // 成本预算
  status: AgentStatus;
  metrics: AgentMetrics;         // 性能指标
}
```

### 3.3 工具（Tool）

**定义**：可调用的外部能力单元。

**结构**：
```typescript
interface Tool {
  id: string;
  name: string;
  description: string;
  version: string;
  capabilities: ToolCapability[];
  inputSchema: JSONSchema;
  outputSchema: JSONSchema;
  cost: CostModel;
  securityLevel: SecurityLevel;
  source: ToolSource;            // 来源（本地/MCP/第三方）
  evaluations: ToolEvaluation[]; // 评估记录
  usageHistory: UsageRecord[];   // 使用历史
  dependencies: string[];        // 依赖
  status: ToolStatus;
}
```

### 3.4 技能（Skill）

**定义**：可复用的复合能力（多个工具的组合）。

**结构**：
```typescript
interface Skill {
  id: string;
  name: string;
  description: string;
  version: string;
  triggerPatterns: Pattern[];    // 触发模式
  steps: SkillStep[];            // 步骤
  tools: string[];               // 使用的工具
  inputs: SkillInput[];
  outputs: SkillOutput[];
  preconditions: Condition[];    // 前置条件
  postconditions: Condition[];   // 后置条件
  evaluations: SkillEvaluation[];
  usageHistory: UsageRecord[];
  composability: ComposabilityRules;  // 可组合规则
}
```

### 3.5 提示词（Prompt）

**定义**：结构化的输入模板。

**结构**：
```typescript
interface Prompt {
  id: string;
  name: string;
  pattern: PromptPattern;        // 模式
  template: string;              // 模板
  variables: PromptVariable[];
  examples: Example[];           // 示例
  evaluationCriteria: Criteria[];
  performance: PromptPerformance;  // 性能数据
  applicableScenarios: Scenario[];
  tags: string[];
}
```

### 3.6 记忆（Memory）

**定义**：系统存储和检索的信息。

**结构**：
```typescript
interface Memory {
  id: string;
  type: MemoryType;              // 类型
  scope: MemoryScope;            // 范围
  content: any;                  // 内容
  embedding?: number[];          // 向量表示
  metadata: MemoryMetadata;      // 元数据
  ttl?: number;                  // 生存时间
  importance: number;            // 重要性
  createdAt: Date;
  lastAccessedAt: Date;
  accessCount: number;
}
```

### 3.7 决策（Decision）

**定义**：系统在关键节点做出的选择。

**结构**：
```typescript
interface Decision {
  id: string;
  taskId: string;
  agentId: string;
  decisionPoint: string;
  context: any;                  // 决策上下文
  options: DecisionOption[];     // 选项
  chosenOption: string;          // 选择的选项
  reasoning: string;             // 推理过程
  confidence: number;            // 置信度
  outcome?: any;                 // 决策结果
  reflection?: string;           // 反思
  timestamp: Date;
}
```

---

## 四、数据流

### 4.1 任务执行主数据流

```
用户输入
  │
  ▼
[用户交互层] 输入解析、协议适配
  │
  ▼
[应用服务层] 创建任务、初始化上下文
  │
  ▼
[编排调度层] 资源分配、调度决策
  │
  ▼
[智能体协作层] 智能体协作、任务分发
  │
  ▼
[认知推理层] 任务理解、规划、推理
  │
  ├──→ [记忆上下文层] 读写记忆、管理上下文
  │
  ├──→ [基础能力层] 调用工具、技能、LLM
  │
  │         │
  │         ▼
  │     [LLM Gateway] → 外部LLM
  │     [Tool Runtime] → 外部工具
  │     [Skill Runtime] → 技能执行
  │
  ▼
[结果验证] 多层级验证
  │
  ├──→ 通过 ──→ [继续执行] 或 [完成]
  │
  └──→ 失败 ──→ [异常处理] / [重试] / [降级]
```

### 4.2 学习反馈数据流

```
任务执行
  │
  ▼
[经验采集] 记录执行经验
  │
  ▼
[决策日志] 记录决策过程
  │
  ▼
[结果追踪] 记录最终结果
  │
  ▼
[反思引擎] 决策反思
  │
  ▼
[知识更新] 更新知识库、决策树
  │
  ▼
[下次执行] 应用经验教训
```

### 4.3 控制流

**自顶向下**：
```
用户目标
  ↓
高层规划（Meta Agent）
  ↓
任务分解
  ↓
任务分配（按角色）
  ↓
智能体执行
  ↓
工具调用
  ↓
LLM推理
  ↓
结果验证
  ↓
向上汇报
```

**自底向上**：
```
工具执行结果
  ↑
智能体执行结果
  ↑
子任务结果
  ↑
任务结果
  ↑
项目结果
  ↑
用户交付
```

**横向流动**：
```
智能体A ←→ 智能体B ←→ 智能体C
   ↑          ↑          ↑
   └──────────┴──────────┘
        共享记忆/上下文
```

---

## 五、控制架构

### 5.1 元智能体（Meta Agent）

**定位**：系统的"大脑"，统揽全局。

**职责**：
- 接收高层目标
- 拆解为可管理的任务
- 组建团队
- 分配任务
- 监督执行
- 整合结果
- 应对异常

**关键能力**：
- 战略思考
- 团队组建
- 任务规划
- 冲突解决
- 风险管理

### 5.2 控制循环

```
┌─────────────────────────────────────────┐
│         Observe（观察）                  │
│  - 当前状态                              │
│  - 环境变化                              │
│  - 用户反馈                              │
└──────────────┬──────────────────────────┘
               ▼
┌─────────────────────────────────────────┐
│         Think（思考）                    │
│  - 目标vs现状                            │
│  - 路径选择                              │
│  - 风险评估                              │
└──────────────┬──────────────────────────┘
               ▼
┌─────────────────────────────────────────┐
│         Decide（决策）                   │
│  - 决策点识别                            │
│  - 选项生成                              │
│  - 多准则评估                            │
│  - 决策选择                              │
└──────────────┬──────────────────────────┘
               ▼
┌─────────────────────────────────────────┐
│         Act（行动）                      │
│  - 任务执行                              │
│  - 资源调度                              │
│  - 进度推进                              │
└──────────────┬──────────────────────────┘
               ▼
┌─────────────────────────────────────────┐
│         Verify（验证）                   │
│  - 结果验证                              │
│  - 质量评估                              │
│  - 经验积累                              │
└──────────────┬──────────────────────────┘
               ▼
        ┌──────────────┐
        │  继续循环？   │
        └──────┬───────┘
               ▼
           任务完成
```

### 5.3 监督机制

**多层监督**：
1. **元智能体监督**：全局视角
2. **团队智能体监督**：局部视角
3. **专家智能体自监督**：细节视角
4. **质量智能体监督**：质量视角

**监督方式**：
- 实时状态监控
- 进度报告
- 异常检测
- 质量门控
- 决策审计

---

## 六、模块化与可扩展性

### 6.1 模块边界

**核心模块**（不可替换）：
- LLM Gateway
- 调度器
- 安全引擎
- 观测引擎

**可扩展模块**：
- 智能体
- 工具
- 技能
- 提示词
- 记忆后端
- 评估器

### 6.2 插件机制

**插件接口**：
```typescript
interface Plugin {
  id: string;
  name: string;
  version: string;
  type: PluginType;
  capabilities: Capability[];
  initialize(context: PluginContext): Promise<void>;
  shutdown(): Promise<void>;
}
```

**插件类型**：
- 工具插件
- 技能插件
- 智能体插件
- 评估插件
- 存储插件
- 通知插件

### 6.3 协议化

**对外协议**：
- **MCP协议**：工具集成（Model Context Protocol）
- **A2A协议**：智能体间通信（Agent-to-Agent）
- **UIP协议**：用户交互协议（User Interaction Protocol）
- **API协议**：REST/GraphQL API

**对内协议**：
- **内存协议**：进程内通信
- **消息队列**：异步通信
- **事件总线**：事件分发

---

## 七、部署架构

### 7.1 单机部署

```
┌────────────────────────────┐
│       单机进程              │
│  ┌──────────────────────┐  │
│  │  Meta Agent          │  │
│  │  ├─ Planner          │  │
│  │  ├─ Executor         │  │
│  │  └─ Verifier         │  │
│  ├──────────────────────┤  │
│  │  Tool Runtime        │  │
│  │  Skill Runtime       │  │
│  ├──────────────────────┤  │
│  │  Memory Store        │  │
│  │  (Local + Vector)    │  │
│  ├──────────────────────┤  │
│  │  LLM Gateway         │  │
│  └──────────────────────┘  │
│                            │
│  External: LLM APIs        │
└────────────────────────────┘
```

适用：个人用户、小团队、低并发场景。

### 7.2 分布式部署

```
                    ┌──────────────┐
                    │  API Gateway │
                    └──────┬───────┘
                           │
            ┌──────────────┼──────────────┐
            ▼              ▼              ▼
     ┌──────────┐   ┌──────────┐   ┌──────────┐
     │Service-1 │   │Service-2 │   │Service-N │
     │ (Tasks)  │   │(Projects)│   │(Knowledg)│
     └────┬─────┘   └────┬─────┘   └────┬─────┘
          │              │              │
          └──────────────┼──────────────┘
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │Agent     │   │Agent     │   │Agent     │
   │Cluster   │   │Cluster   │   │Cluster   │
   └──────────┘   └──────────┘   └──────────┘

   ┌──────────────────────────────────┐
   │  Shared Infrastructure           │
   │  - Message Queue (Kafka/RabbitMQ)│
   │  - Distributed Storage           │
   │  - Vector Database               │
   │  - Observability Stack           │
   └──────────────────────────────────┘
```

适用：企业、高并发、大规模场景。

### 7.3 云原生部署

- **容器化**：所有服务Docker化
- **编排**：Kubernetes
- **服务网格**：Istio
- **可观测性**：Prometheus + Grafana + Jaeger
- **日志**：ELK / Loki
- **CI/CD**：GitOps

---

## 八、安全架构

### 8.1 安全层次

```
        ┌─────────────┐
        │  应用层安全  │  业务逻辑安全
        ├─────────────┤
        │  服务层安全  │  API安全、认证授权
        ├─────────────┤
        │  数据层安全  │  加密、脱敏
        ├─────────────┤
        │  网络层安全  │  TLS、防火墙
        ├─────────────┤
        │  基础设施    │  OS安全、K8s安全
        └─────────────┘
```

### 8.2 AI特有的安全

- **输入过滤**：检测有害输入
- **输出过滤**：检测有害输出
- **工具权限**：工具调用权限控制
- **数据隔离**：用户数据隔离
- **审计日志**：全操作审计

---

## 九、可观测性架构

### 9.1 三大支柱

**日志（Logs）**：
- 结构化日志
- 集中存储
- 可检索
- 可关联

**指标（Metrics）**：
- 系统指标（CPU、内存、网络）
- 应用指标（QPS、延迟、错误率）
- 业务指标（任务成功率、成本、用户满意度）
- AI特定指标（LLM调用次数、token消耗、决策置信度）

**追踪（Traces）**：
- 请求链路追踪
- 任务执行追踪
- 智能体协作追踪
- 决策路径追踪

### 9.2 AI特有的可观测性

- **提示词追踪**：完整记录每次LLM调用的提示词
- **响应追踪**：完整记录每次响应
- **决策追踪**：完整记录决策过程
- **成本追踪**：完整记录成本消耗
- **质量追踪**：完整记录质量评估

---

## 十、容错与韧性

### 10.1 失败类型

- **LLM调用失败**：网络、超时、限流
- **工具调用失败**：参数错误、执行错误、超时
- **智能体失败**：逻辑错误、卡死
- **资源耗尽**：内存、磁盘、网络
- **数据丢失**：存储故障

### 10.2 应对策略

**预防**：
- 重试机制（指数退避）
- 熔断器
- 限流
- 超时控制

**检测**：
- 健康检查
- 异常检测
- 心跳检测

**恢复**：
- 状态保存
- 断点续传
- 优雅降级
- 灾难恢复

### 10.3 优雅降级

当系统资源不足或部分组件失败时，按以下优先级降级：
1. 优先保证核心功能
2. 降级非关键功能
3. 提供最基础服务
4. 透明告知降级状态

---

## 十一、性能与扩展

### 11.1 性能目标

- **响应延迟**：<2秒（简单任务）
- **吞吐**：根据部署规模
- **并发**：根据部署规模

### 11.2 性能优化

**LLM调用优化**：
- 智能路由（小任务用小模型）
- 批处理
- 流式响应
- 缓存

**工具调用优化**：
- 并行执行独立工具
- 异步调用
- 预加载

**记忆优化**：
- 高效索引
- 分层存储
- 智能压缩

### 11.3 扩展策略

- **水平扩展**：增加智能体实例
- **垂直扩展**：增加单机资源
- **功能扩展**：增加新能力
- **场景扩展**：适配新场景

---

## 十二、总结

本架构的核心特征：

1. **分层清晰**：7层架构，职责明确
2. **AI原生**：以LLM为核心
3. **多智能体**：分层多智能体+团队
4. **闭环进化**：发现-评估-使用-学习
5. **可观测**：完整可观测性
6. **安全**：架构级安全
7. **可扩展**：模块化、插件化、协议化
8. **可演进**：渐进式升级

---

> 下一篇：[07_cognition_layer.md](./07_cognition_layer.md) · 认知层详细设计
