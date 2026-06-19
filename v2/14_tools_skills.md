# 14 · 工具与技能（Tools & Skills）

> 支撑层4：完整的工具生态和技能体系——发现-评估-使用-学习闭环。

---

## 一、定位

V2_14整合了V1的：
- V1_10_tool_ecosystem（工具生态）
- V1_11_skill_system（技能体系）

两者紧密相关，合并为一个支撑层文档。

---

## 二、工具生态

### 2.1 工具分类

```
工具（Tool）
├─ 信息获取类（搜索、API、数据库）
├─ 内容生成类（文本、图像、音频、视频）
├─ 数据处理类（转换、清洗、分析）
├─ 代码执行类（运行、Shell、编译器）
├─ 系统操作类（文件、网络、进程）
├─ 协作通信类（邮件、消息、日历）
└─ 外部服务类（SaaS、第三方）
```

### 2.2 工具模型

```typescript
interface Tool {
  id: string;
  name: string;
  description: string;
  capabilities: ToolCapability[];
  inputSchema: JSONSchema;
  outputSchema: JSONSchema;
  cost: CostModel;
  securityLevel: SecurityLevel;
  source: 'built-in' | 'mcp' | 'marketplace' | 'user';
  
  // V2新增：评估与经验
  evaluations: ToolEvaluation[];
  usageHistory: UsageRecord[];
}
```

### 2.3 工具的"发现-评估-使用-学习"闭环

```
发现 → 评估 → 使用 → 学习
 ↑                       │
 └───────────────────────┘
       持续循环
```

#### 发现（Discovery）

- **静态注册**：启动时注册已知工具
- **动态发现**：从工具市场、MCP发现
- **智能推荐**：基于任务推荐

#### 评估（Evaluation）

```typescript
interface ToolEvaluation {
  functionality: number;
  performance: number;
  reliability: number;
  security: number;
  costEfficiency: number;
  compatibility: number;
  overallScore: number;
}
```

#### 使用（Usage）

```typescript
interface ToolUsage {
  parameters: any;
  execution: Execution;
  result: Result;
  errorHandling: ErrorStrategy;
}
```

#### 学习（Learning）

- 使用统计
- 场景经验
- 组合经验
- 错误模式

### 2.4 MCP协议支持

完全兼容Model Context Protocol（MCP）：
- MCP服务器
- MCP客户端
- 工具生态

---

## 三、技能体系

### 3.1 技能 vs 工具

| 维度 | 工具 | 技能 |
|------|------|------|
| 粒度 | 原子能力 | 复合能力 |
| 抽象层级 | 低 | 高 |
| 触发方式 | 显式调用 | 模式匹配 |
| 典型例子 | 搜索、读文件 | "做竞品分析" |

### 3.2 技能模型

```typescript
interface Skill {
  id: string;
  name: string;
  triggerPatterns: TriggerPattern[];
  steps: SkillStep[];
  requiredTools: string[];
  preconditions: Condition[];
  postconditions: Condition[];
  evaluations: SkillEvaluation[];
}
```

### 3.3 技能的层次

- **L1 元技能**：跨域通用（问题分析、生成方案）
- **L2 域技能**：特定领域（写代码、做研究）
- **L3 任务技能**：具体任务（写Python函数）
- **L4 微技能**：具体步骤（格式化输出）

### 3.4 技能生命周期

```
创建 → 验证 → 发布 → 使用 → 更新 → 废弃
```

### 3.5 技能发现

- 关键词搜索
- 语义搜索
- 场景匹配
- 协同推荐

---

## 四、工具与技能的关系

```
技能 = 多个工具的组合 + 编排逻辑
工具 = 单一原子能力
```

技能使用工具，工具不依赖于技能。

---

## 五、工具市场与技能市场

```typescript
interface ToolMarketplace {
  tools: Tool[];
  categories: Category[];
  search: SearchAPI;
  ratings: Rating[];
}

interface SkillMarketplace {
  skills: Skill[];
  categories: Category[];
  ratings: Rating[];
}
```

---

## 六、安全治理

```typescript
interface ToolSecurity {
  permissions: {
    readOnly: boolean;
    localWrite: boolean;
    network: boolean;
    destructive: boolean;
  };
  
  sandbox: SandboxConfig;
  audit: AuditLog;
  approval: ApprovalFlow;
}
```

---

## 七、组合编排

### 7.1 组合模式

- **串行组合**：A→B→C
- **并行组合**：A∥B∥C
- **条件组合**：条件→A/B
- **迭代组合**：循环
- **嵌套组合**：包含

### 7.2 组合引擎

- 工作流引擎（V2_09的一部分）
- 任务编排（V2_09）

---

## 八、与V1的关系

- V1_10_tool_ecosystem → V2_14（核心）
- V1_11_skill_system → V2_14（核心）

**整合成果**：2个V1文档整合为1个支撑层文档。

---

## 九、MCP深度集成与多协议适配 ⭐ V2.4新增

借鉴MCP（Anthropic）、OpenAI Function Calling、Anthropic Tool Use的深度设计：

### 9.1 MCP深度集成

```typescript
interface MCPDeepIntegration {
  // MCP原语支持
  primitives: {
    tools: '工具';
    resources: '资源（数据访问）';
    prompts: '提示词模板';
    sampling: 'LLM调用';
    roots: '文件系统根';
    notifications: '通知';
  };
  
  // MCP传输层
  transports: {
    stdio: '标准IO（本地）';
    sse: 'Server-Sent Events';
    websocket: 'WebSocket';
    streamableHTTP: 'HTTP流';
  };
  
  // MCP能力协商
  capabilityNegotiation: {
    initialize: '协议版本和能力';
    ping: '健康检查';
    logging: '日志级别';
  };
  
  // MCP服务器发现
  serverDiscovery: {
    static: '配置文件';
    dynamic: '运行时发现';
    registry: '注册中心';
  };
}
```

### 9.2 多协议适配层

```typescript
interface ProtocolAdapter {
  // OpenAI Function Calling
  openAI: {
    toolsFormat: 'function_calling';
    conversion: (mcpTool: MCPTool) => OpenAITool;
    parallelCalls: boolean;
    structuredOutputs: boolean;
  };
  
  // Anthropic Tool Use
  anthropic: {
    toolsFormat: 'tool_use';
    conversion: (mcpTool: MCPTool) => AnthropicTool;
    multimodal: boolean;
    thinkingIntegration: boolean;
  };
  
  // 内部统一表示
  canonical: {
    toolDefinition: ToolDefinition;
    inputSchema: JSONSchema;
    outputSchema: JSONSchema;
  };
  
  // 适配器路由
  adapterSelection: {
    basedOn: 'model | user | context';
    fallback: 'canonical';
  };
}
```

### 9.3 工具发现机制

借鉴Netflix Eureka + MCP Registry：

```typescript
interface ToolDiscoveryMechanism {
  // 静态发现
  static: {
    configFile: 'tools.yaml';
    loaded: Tool[];
  };
  
  // 动态发现
  dynamic: {
    registry: ToolRegistry;
    discoveryProtocol: DiscoveryProtocol;
    healthCheck: HealthCheck;
    autoRefresh: boolean;
  };
  
  // 智能发现
  intelligent: {
    taskBased: '基于任务推荐工具';
    semanticSearch: '语义搜索工具能力';
    capabilityMatching: '能力匹配';
    learningBased: '基于使用历史';
  };
  
  // 智能体视角
  agentPerspective: {
    taskToCapability: '任务→所需能力';
    capabilityToTool: '能力→工具';
    toolRanking: '工具排序';
  };
}
```

### 9.4 工具调用的智能化

```typescript
interface IntelligentToolInvocation {
  // 调用决策
  invocationDecision: {
    shouldInvoke: boolean;
    invokeNow: boolean;          // vs. 延迟
    invokeParallel: boolean;     // vs. 串行
  };
  
  // 参数优化
  parameterOptimization: {
    schemaValidation: boolean;
    valueInference: boolean;      // 推断缺失参数
    defaults: boolean;
  };
  
  // 结果处理
  resultHandling: {
    schemaValidation: boolean;
    truncation: boolean;
    transformation: boolean;
    chaining: boolean;           // 链式调用
  };
  
  // 错误恢复
  errorRecovery: {
    retry: boolean;
    alternativeTool: boolean;
    skipStep: boolean;
    askHuman: boolean;
  };
}
```

**关键引用**：V2_34 深度分析 - 工具调用与MCP生态

> 下一篇：[15_model_management.md](./15_model_management.md) - 支撑层5：模型管理
> 深度分析：[34_deep_design_analysis.md](./34_deep_design_analysis.md)
