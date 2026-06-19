# 20 · 质量保障（Quality Assurance）

> 质量/安全/效率层1：多层级、全过程的质量保障体系。

---

## 一、定位

V2_20保留V1_14的内容，作为质量保障的核心文档。

---

## 二、三级质量验证

### 2.1 L1 · 语法验证（Syntactic）

```typescript
interface SyntacticValidation {
  schema?: JSONSchema;
  rules: ValidationRule[];
  validate(output: any): ValidationResult;
}
```

### 2.2 L2 · 语义验证（Semantic）

```typescript
interface SemanticValidation {
  factCheck: FactChecker;
  logicCheck: LogicChecker;
  consistencyCheck: ConsistencyChecker;
  evaluate(output: any, context: Context): SemanticResult;
}
```

### 2.3 L3 · 语用验证（Pragmatic）

```typescript
interface PragmaticValidation {
  goalAlignment: GoalAligner;
  userFeedback: FeedbackCollector;
  usageEffect: UsageAnalyzer;
  evaluate(output: any, task: Task): PragmaticResult;
}
```

---

## 三、全过程质量保障

```
事前质量 → 事中质量 → 事后质量 → 持续改进
```

---

## 四、多维度评估

```typescript
interface QualityDimensions {
  correctness: number;        // 正确性
  completeness: number;       // 完整性
  accuracy: number;           // 准确性
  consistency: number;        // 一致性
  timeliness: number;         // 及时性
  usability: number;          // 可用性
  robustness: number;         // 健壮性
  safety: number;             // 安全性
  compliance: number;         // 合规性
  aesthetics?: number;        // 美学性
}
```

---

## 五、测试体系

- 单元测试
- 集成测试
- 端到端测试
- 性能测试
- 安全测试
- 回归测试

---

## 六、评估方法

- 自动评估（规则、统计、模型、LLM-as-Judge）
- 人工评估（专家、用户、众包）
- 混合评估

---

## 七、与V1的关系

V2_20保留V1_14的核心内容。

---

## 八、工程化质量能力 ⭐ V2.1新增

V2_20扩展为完整的工程化质量体系，包含三大工程化能力：

### 8.1 可测性（Testability）

```typescript
interface TestabilityCapabilities {
  // 单元测试
  unitTesting: {
    dependencyInjection: boolean;    // 依赖注入支持
    interfaceMocking: boolean;       // 接口Mock
    isolationTesting: boolean;        // 隔离测试
    coverageTarget: number;           // 覆盖率目标（>80%）
  };
  
  // 集成测试
  integrationTesting: {
    contractTesting: boolean;         // 契约测试
    componentInteraction: boolean;    // 组件交互测试
    mockServices: boolean;            // Mock服务
  };
  
  // 端到端测试
  e2eTesting: {
    scenarioReplay: boolean;           // 场景回放
    userJourneyTest: boolean;         // 用户旅程测试
    regressionSuite: boolean;         // 回归套件
  };
  
  // 性能测试
  performanceTesting: {
    loadTest: boolean;                // 负载测试
    stressTest: boolean;              // 压力测试
    benchmark: boolean;               // 基准测试
  };
  
  // 混沌测试
  chaosTesting: {
    faultInjection: boolean;          // 故障注入
    failureSimulation: boolean;        // 失败模拟
  };
}
```

### 8.2 可调试性（Debuggability）

```typescript
interface DebuggabilityCapabilities {
  // 调试模式
  debugMode: {
    enabled: boolean;
    verboseLogging: boolean;          // 详细日志
    inspectionPoints: string[];      // 检查点
  };
  
  // 断点机制
  breakpoints: {
    conditionalBreakpoint: boolean;   // 条件断点
    stepExecution: boolean;          // 单步执行
    stateInspection: boolean;         // 状态检查
  };
  
  // 执行追踪
  executionTrace: {
    fullTrace: boolean;               // 完整追踪
    callStackCapture: boolean;        // 调用栈捕获
    variableInspection: boolean;       // 变量检查
  };
  
  // 状态回放
  stateReplay: {
    replayCapability: boolean;        // 回放能力
    snapshotRestore: boolean;         // 快照恢复
    deltaReplay: boolean;             // 增量回放
  };
}
```

### 8.3 可复现性（Reproducibility）

```typescript
interface ReproducibilityCapabilities {
  // 输入记录
  inputRecording: {
    fullInputCapture: boolean;        // 完整输入捕获
    inputVersioning: boolean;         // 输入版本化
    inputReplay: boolean;             // 输入回放
  };
  
  // 环境快照
  environmentSnapshot: {
    dependencyVersions: boolean;      // 依赖版本
    configSnapshot: boolean;          // 配置快照
    dataStateSnapshot: boolean;       // 数据状态快照
  };
  
  // 随机种子管理
  randomSeedManagement: {
    seedCapture: boolean;             // 种子捕获
    seedReplay: boolean;              // 种子回放
    seedVersioning: boolean;          // 种子版本化
  };
  
  // 确定性执行
  deterministicExecution: {
    temperatureControl: boolean;      // 温度控制
    promptVersioning: boolean;        // 提示词版本化
    modelVersionLocking: boolean;     // 模型版本锁定
  };
}
```

### 8.4 工程化质量能力矩阵

| 能力 | 关键工具 | 责任文档 |
|------|---------|---------|
| 可测性 | 单元/集成/E2E/性能测试 | V2_20, V2_27 |
| 可调试性 | 调试模式、断点、追踪 | V2_20, V2_28 |
| 可复现性 | 输入记录、环境快照、种子管理 | V2_20, V2_13 |

### 8.5 测试金字塔

```
        ╱╲
       ╱  ╲
      ╱ E2E╲         端到端测试（V2_20 + V2_27混沌工程）
     ╱──────╲
    ╱  集成  ╲       集成测试 + 契约测试
   ╱──────────╲
  ╱   单元     ╲    单元测试（V2_20 + 依赖注入）
 ╱──────────────╲
```

---

## 九、与其他能力的关系

```
V2_20 工程化质量 依赖：
├─ V2_28 可观测性（提供日志、追踪支持调试）
├─ V2_32 兜底降级（提供故障注入、容错测试环境）
├─ V2_27 运维工程（提供混沌工程、生产环境验证）
└─ V2_13 记忆知识（提供测试数据、环境快照）
```

> 下一篇：[21_safety_engineering.md](./21_safety_engineering.md) - 安全工程
> 关联：[28_observability.md](./28_observability.md)（可调试基础）、[27_ops_engineering.md](./27_ops_engineering.md)（混沌工程）

---

## 十、错误追踪与性能分析 ⭐ V2.43新增

V2_20增加**错误追踪**和**APM**能力：

### 借鉴业界成熟方案

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Sentry** | sentry.io | 错误追踪行业标准 |
| **Bugsnag** | bugsnag.com | 错误监控 |
| **Datadog APM** | datadoghq.com | SaaS APM |
| **New Relic** | newrelic.com | APM |
| **Dynatrace** | dynatrace.com | AI驱动APM |

```typescript
interface ErrorTracking {
  capture: {
    exceptions: boolean;
    messages: boolean;
    breadcrumbs: boolean;         // 事件链
  };
  
  context: {
    user: '用户上下文';
    tags: '自定义标签';
    extra: '额外数据';
    request: '请求信息';
  };
  
  grouping: {
    fingerprinting: '基于栈';
    customRules: '自定义规则';
  };
  
  alerting: {
    newIssue: '新问题';
    regression: '回归';
    thresholdBreach: '阈值突破';
  };
  
  integrations: {
    slack: boolean;
    pagerduty: boolean;
    github: boolean;
    jira: boolean;
  };
}

interface PerformanceAnalysis {
  apm: {
    distributedTracing: boolean;   // 分布式追踪
    serviceMap: 'auto-generated';  // 服务拓扑自动生成
    flameGraph: 'continuous-profiler';
  };
  
  profiling: {
    cpu: 'CPU剖析';
    memory: '内存剖析';
    continuous: '持续剖析';
  };
  
  bottleneckDetection: {
    method: 'flame-graph' | 'critical-path' | 'anomaly-detection';
    automatic: boolean;
  };
}
```

### API版本管理（借鉴Stripe API Design）

```typescript
interface APIVersioning {
  strategy: 'url-path' | 'header' | 'query-param';
  backwardCompat: {
    addFields: boolean;            // 添加字段（安全）
    removeFields: boolean;         // 禁止
    versionBump: 'major';
  };
  
  documentation: {
    openApi: 'openapi-3.0';
    examples: '多语言示例';
    sdks: 'auto-generated';
  };
  
  contractTesting: {
    provider: 'Pact';
    consumer: 'Pact';
    broker: 'PactFlow';
  };
}
```

详细设计见V2_43补充工程化。

> 下一篇：[21_safety_engineering.md](./21_safety_engineering.md) - 安全工程
> 关联：[28_observability.md](./28_observability.md)（可调试基础）、[27_ops_engineering.md](./27_ops_engineering.md)（混沌工程）
> 补充工程化：[43_supplementary_engineering.md](./43_supplementary_engineering.md)
