# 28 · 可观测性（Observability）

> 系统元能力6：系统的透明可观测——日志、指标、追踪。

---

## 一、定位

V2_28源自V1分散在多个文档的可观测性内容，整合为独立的元能力。

---

## 二、三大支柱

### 2.1 日志（Logs）

```typescript
interface Logging {
  structured: boolean;
  centralized: boolean;
  searchable: boolean;
  retention: number;
  
  types: {
    application: ApplicationLog;
    system: SystemLog;
    security: SecurityLog;
    audit: AuditLog;
    business: BusinessLog;
  };
}
```

### 2.2 指标（Metrics）

```typescript
interface Metrics {
  types: ('counter' | 'gauge' | 'histogram' | 'summary')[];
  
  aggregation: {
    percentiles: number[];
    timeWindows: number[];
  };
  
  // AI特定
  aiSpecific: {
    llmCalls: number;
    tokensUsed: number;
    costIncurred: number;
  };
}
```

### 2.3 追踪（Traces）

```typescript
interface Tracing {
  distributed: boolean;
  samplingRate: number;
  
  // AI特定追踪
  aiSpecific: {
    reasoningTrace: boolean;
    toolCallTrace: boolean;
    decisionTrace: boolean;
  };
}
```

---

## 三、AI特定可观测性

### 3.1 LLM调用追踪

- 完整提示词
- 完整响应
- Token使用
- 成本
- 延迟

### 3.2 推理追踪

- 推理步骤
- 思考过程
- 决策点
- 置信度

### 3.3 工具调用追踪

- 参数
- 结果
- 错误
- 重试

### 3.4 决策追踪

- 选项
- 选择
- 理由
- 置信度

---

## 四、追踪关联

```typescript
interface TraceCorrelation {
  traceId: string;
  
  correlation: {
    userId: string;
    sessionId: string;
    taskId: string;
    agentId: string;
  };
  
  contextPropagation: 'http' | 'message-queue' | 'grpc';
}
```

---

## 五、监控仪表板

### 5.1 关键仪表板

- 系统总览
- AI特定仪表板
- 业务仪表板
- 异常仪表板

### 5.2 智能告警

- 告警规则
- 告警聚合
- 告警降噪
- 告警分级
- 升级策略

---

## 六、异常检测

```typescript
interface AnomalyDetection {
  statistical: {zScore: boolean; iqr: boolean;};
  mlBased: {isolationForest: boolean; autoencoder: boolean;};
  seasonality: boolean;
  drift: {dataDrift: boolean; conceptDrift: boolean;};
}
```

---

## 七、成本可观测性

```typescript
interface CostObservability {
  realtimeCost: number;
  attribution: Record<string, number>;
  forecasting: CostForecast;
  anomalies: CostAnomaly[];
}
```

---

## 八、与其他能力的关系

V2_28是V2_26自我监督、V2_27运维工程的基础。

---

## 九、与V1的关系

V2_28是V2新增的独立文档，源自V1分散的可观测性内容。

---

## 十、总结

V2_28可观测性是系统的**透明性保障**，确保系统的运行状态可观测、可分析、可改进。

## 十一、兜底降级集成 ⭐ V2_32

V2_28与V2_32在可观测性层面的集成：

```typescript
interface ObservabilityResilience {
  // 兜底降级事件可观测
  fallbackEventsObservability: {
    fallbackTriggered: 'V2_28.EventLog';
    degradationActivated: 'V2_28.StateChange';
    recoveryCompleted: 'V2_28.EventLog';
  };
  
  // 失败模式可观测
  failurePatternObservability: {
    patternDetected: 'V2_28.AnomalyDetection';
    alertGenerated: 'V2_28.Alert';
  };
  
  // 恢复过程可观测
  recoveryObservability: {
    recoveryTime: 'V2_28.Metrics';
    recoverySuccessRate: 'V2_28.Metrics';
  };
  
  // 与V2_32的集成
  integration: {
    metrics: 'V2_32.ResilienceMetrics';
    traces: 'V2_32.FallbackTrace';
    logs: 'V2_32.DegradationLog';
  };
}
```

**关键引用**：V2_32 第十四章"监控告警" + 第十五章"降级仪表板"

## 十二、异常信息可观测 ⭐ V2.1新增

V2_28扩展为**异常信息完全可观测**：

### 12.1 异常信息模型

```typescript
interface ExceptionInformation {
  // 异常分类
  category: {
    type: 'system' | 'business' | 'integration' | 'user' | 'data';
    severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
    isRecoverable: boolean;
    isExpected: boolean;              // 是否预期内
  };
  
  // 异常上下文
  context: {
    traceId: string;                   // 追踪ID
    spanId: string;                    // Span ID
    taskId: string;                    // 任务ID
    agentId: string;                   // 智能体ID
    userId: string;                    // 用户ID
    sessionId: string;                 // 会话ID
    timestamp: Date;
    environment: string;               // 环境标识
  };
  
  // 异常详情
  details: {
    message: string;                    // 异常消息
    type: string;                       // 异常类型
    stack?: string;                     // 调用栈
    code?: string;                      // 错误码
    
    // 输入数据
    input?: any;
    
    // 状态快照
    stateSnapshot?: any;
    
    // 环境
    environmentInfo?: Record<string, any>;
  };
  
  // 上下文链路
  contextChain: {
    parentException?: ExceptionInformation;
    rootCause?: ExceptionInformation;
    relatedExceptions: ExceptionInformation[];
  };
  
  // 影响分析
  impact: {
    affectedUsers: number;
    affectedTasks: number;
    businessImpact: 'low' | 'medium' | 'high' | 'critical';
    estimatedLoss?: number;
  };
  
  // 处理状态
  handling: {
    detected: boolean;
    detectedBy: string;               // 检测者
    detectedAt: Date;
    
    handled: boolean;
    handledBy?: string;
    handledAt?: Date;
    handlingStrategy?: string;
    
    resolved: boolean;
    resolvedAt?: Date;
    resolution?: string;
  };
}
```

### 12.2 异常的日志记录

```typescript
interface ExceptionLogging {
  // 结构化日志
  structured: {
    format: 'json' | 'logfmt';
    schema: ExceptionLogSchema;
  };
  
  // 上下文丰富
  contextualLogging: {
    autoEnrich: boolean;              // 自动丰富上下文
    contextFields: string[];          // 上下文字段
    correlationId: string;            // 关联ID
  };
  
  // 采样策略
  sampling: {
    criticalErrors: 'always';          // 关键错误全记录
    normalErrors: 'all';
    debugMode: 'verbose';
  };
  
  // 隐私保护
  privacy: {
    piiMasking: boolean;
    sensitiveFieldRedaction: boolean;
  };
}
```

### 12.3 异常的指标

```typescript
interface ExceptionMetrics {
  // 频率指标
  frequency: {
    exceptionRate: number;             // 异常率
    exceptionCount: number;            // 异常总数
    exceptionsByType: Record<string, number>;  // 按类型
    exceptionsBySeverity: Record<string, number>;  // 按严重性
  };
  
  // 时间指标
  timing: {
    timeToDetect: number;              // 检测时间
    timeToAcknowledge: number;         // 确认时间
    timeToResolve: number;             // 解决时间
    mttr: number;                       // 平均修复时间
  };
  
  // 影响指标
  impact: {
    userImpactedCount: number;
    taskImpactedCount: number;
    revenueLoss: number;
    slaViolation: number;
  };
}
```

### 12.4 异常的追踪

```typescript
interface ExceptionTracing {
  // 异常传播追踪
  propagation: {
    traceId: string;
    servicePath: string[];
    spanTree: SpanNode[];
    timeLine: ExceptionTimeline[];
  };
  
  // 异常聚合
  aggregation: {
    byTrace: Map<string, ExceptionInformation[]>;
    byUser: Map<string, ExceptionInformation[]>;
    byTask: Map<string, ExceptionInformation[]>;
  };
  
  // 异常关联
  correlation: {
    correlatedExceptions: ExceptionInformation[];
    patternDetection: ExceptionPattern[];
    rootCauseAnalysis: RootCause;
  };
}
```

### 12.5 异常可视化与告警

```typescript
interface ExceptionVisualization {
  // 仪表板
  dashboard: {
    exceptionOverview: DashboardPanel;
    topErrors: DashboardPanel;
    errorTrends: DashboardPanel;
    errorDistribution: DashboardPanel;
    impactAnalysis: DashboardPanel;
  };
  
  // 告警规则
  alerts: {
    newErrorType: AlertConfig;          // 新错误类型
    errorSpike: AlertConfig;             // 错误激增
    slaImpact: AlertConfig;              // SLA影响
    patternDetected: AlertConfig;        // 模式检测
  };
  
  // 通知
  notification: {
    channels: NotificationChannel[];
    escalationPolicy: EscalationPolicy;
    onCallRotation: OnCallConfig;
  };
}
```

### 12.6 异常处理集成

```typescript
interface ExceptionHandlingIntegration {
  // 与V2_32兜底降级集成
  fallback: {
    trigger: 'V2_28.ExceptionDetected';
    execution: 'V2_32.FallbackStrategy';
  };
  
  // 与V2_26自我监督集成
  supervision: {
    detection: 'V2_28.ExceptionDetection';
    action: 'V2_26.SupervisionAction';
  };
  
  // 与V2_27运维集成
  ops: {
    alerting: 'V2_28.ExceptionAlert';
    response: 'V2_27.IncidentResponse';
  };
  
  // 与V2_20质量保障集成
  quality: {
    detection: 'V2_28.ExceptionDetected';
    tracking: 'V2_20.QualityTracking';
  };
}
```

### 12.7 异常信息可观测的核心原则

| 原则 | 说明 |
|------|------|
| **完整性** | 异常包含所有必要的上下文 |
| **可追溯** | 每个异常都有唯一ID和追踪链 |
| **可分析** | 异常可以聚合、关联、模式识别 |
| **可行动** | 异常触发明确的响应动作 |
| **可学习** | 异常成为知识，供未来预防 |

---

## 十三、与其他能力的关系

```
V2_28 可观测性 + 异常信息可观测：
├─ V2_32 兜底降级（提供处理策略）
├─ V2_26 自我监督（提供检测机制）
├─ V2_27 运维工程（提供事件响应）
└─ V2_20 质量保障（提供质量跟踪）
```

> 下一篇：[29_human_inspired.md](./29_human_inspired.md) - 人类能力借鉴
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十四、漂移检测 ⭐ V2.42新增

V2_28增加对**数据漂移、模型漂移、性能漂移**的检测能力，借鉴业界真实方案：

### 14.1 数据漂移检测

借鉴业界成熟方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Evidently AI** | github.com/evidentlyai/evidently | 数据+模型漂移 |
| **whylogs** | github.com/whylabs/whylogs | 数据profile |
| **Alibi Detect** | github.com/SeldonIO/alibi-detect | 异常+漂移 |
| **WhyLabs** | whylabs.ai | SaaS监控 |
| **Arize AI** | github.com/Arize-ai | ML可观测性 |

```typescript
interface DataDriftDetection {
  driftTypes: {
    distribution: {
      method: 'KS' | 'PSI' | 'KL' | 'chi-squared' | 'Wasserstein';
      threshold: number;
    };
    quality: {
      nullRate: number;
      duplicateRate: number;
      schemaViolation: boolean;
    };
    concept: {
      labelShift: boolean;
      predictionShift: boolean;
    };
    featureLevel: 'per-feature statistical test';
  };
  
  monitoring: {
    frequency: 'realtime | hourly | daily';
    baselineWindow: string;
    comparisonWindow: string;
  };
  
  alerting: {
    thresholds: ThresholdConfig[];
    escalation: EscalationPolicy;
  };
}
```

### 14.2 模型漂移检测

借鉴业界成熟方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **River** | riverml.xyz | 在线ML+概念漂移 |
| **scikit-multiflow** | scikit-multiflow | 多标签流+概念漂移 |
| **Evidently AI** | github.com/evidentlyai/evidently | 模型漂移检测 |

```typescript
interface ModelDriftDetection {
  onlineLearning: {
    detectors: ('ADWIN' | 'PageHinkley' | 'DDM' | 'EDDM')[];
  };
  
  modelPerformance: {
    metrics: ('accuracy' | 'precision' | 'recall' | 'f1' | 'auc')[];
    baseline: PerformanceBaseline;
    degradationThreshold: number;
  };
  
  embeddingDrift: {
    distanceMetric: 'cosine' | 'euclidean' | 'manhattan';
    driftMethod: 'PSI' | 'classifier-based';
  };
  
  response: {
    detection: 'real-time';
    alerting: 'drift alerts';
    mitigation: 'auto-retrain';
    rollback: 'previous-version';
  };
}
```

### 14.3 LLM可观测性

借鉴业界成熟方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Langfuse** | github.com/langfuse/langfuse | 开源LLM工程平台 |
| **Helicone** | github.com/Helicone/helicone | LLM可观测性代理 |
| **OpenLLMetry** | github.com/traceloop/openllmetry | OpenTelemetry LLM扩展 |

```typescript
interface LLMSpecificObservability {
  llmTracing: {
    fullTrace: boolean;
    spanTypes: ('llm_call' | 'tool_call' | 'retrieval' | 'embedding')[];
    metadata: {
      promptTemplate: string;
      modelUsed: string;
      inputTokens: number;
      outputTokens: number;
      cost: number;
      latencyMs: number;
    };
  };
  
  otelIntegration: {
    semanticConventions: 'gen_ai.* attributes';
    exporters: ('otlp' | 'jaeger' | 'tempo')[];
  };
  
  gateway: {
    routing: 'request-routing';
    fallback: 'failover';
    caching: 'semantic-cache';
  };
}
```

---

## 十五、与其他V2文档的引用

```
V2_28 可观测性 集成：
├─ V2_42.DataDriftDetection（新增）
├─ V2_42.ModelDriftDetection（新增）
├─ V2_42.LLMSpecificObservability（新增）
├─ V2_32 兜底降级（已有）
└─ V2_27 运维工程（已有）
```

> 下一篇：[29_human_inspired.md](./29_human_inspired.md) - 人类能力借鉴
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 工程化实践：[42_engineering_practices.md](./42_engineering_practices.md)

---

## 十三、L7系统监测层 ⭐ V2.3新增

V2_28可观测性是V2_33多层经验传播体系中**L7系统监测层**的核心实现：

### 13.1 可观测性在多层体系中的角色

借鉴Google SRE的可观测性原则：

```typescript
interface ObservabilityInMLEPS {
  // L7系统监测层的核心
  L7_monitoring: {
    globalMetrics: '全局指标采集';
    patternDetection: '异常模式检测';
    trendAnalysis: '趋势分析';
    insightGeneration: '洞察生成';
  };
  
  // L7→L8的升级触发
  upwardTrigger: {
    patternAbstraction: 'L7模式 → L8原则';
    anomalyAlert: '异常告警 → L8反思';
    insightFeed: '洞察输入 → L8';
  };
  
  // L6→L7的应用
  downwardApplication: {
    monitoringSetup: '基于L6知识设置监测';
    thresholdConfig: '配置告警阈值';
    dashboardGeneration: '生成仪表板';
  };
}
```

### 13.2 多层监测架构

```typescript
interface MultiLayerMonitoring {
  // 用户级监测
  userLevel: {
    userBehavior: '用户行为模式';
    userSatisfaction: '用户满意度';
    userIssues: '用户问题';
  };
  
  // 团队级监测
  teamLevel: {
    teamProductivity: '团队生产力';
    teamCollaboration: '团队协作';
    teamKnowledge: '团队知识积累';
  };
  
  // 系统级监测
  systemLevel: {
    systemPerformance: '系统性能';
    systemReliability: '系统可靠性';
    systemEvolution: '系统演进';
  };
}
```

### 13.3 监测驱动学习

```typescript
interface MonitoringDrivenLearning {
  // 模式检测 → 学习触发
  patternToLearning: {
    detectedPattern: string;
    learningTrigger: string;
    expectedImprovement: string;
  };
  
  // 异常告警 → 反思触发
  anomalyToReflection: {
    detectedAnomaly: string;
    reflectionTrigger: string;
    improvementDirection: string;
  };
  
  // 趋势分析 → 演进规划
  trendToEvolution: {
    trendData: string;
    evolutionPlan: string;
  };
}
```

### 13.4 L7→L8的监测洞察抽象

```typescript
interface L7ToL8Abstraction {
  // 抽象过程
  abstractionProcess: {
    rawData: 'L7监测数据';
    patterns: '识别模式';
    principles: '抽象为原则';
    metaPrinciples: '元原则';
  };
  
  // 抽象规则
  abstractionRules: {
    minOccurrences: number;          // 最少出现次数
    crossContextValidity: boolean;   // 跨情境有效性
    crossTimeStability: boolean;     // 跨时间稳定性
    userImpact: number;              // 用户影响
  };
}
```

**关键引用**：V2_33多层经验传播体系的L7层核心实现

> 下一篇：[29_human_inspired.md](./29_human_inspired.md) - 人类能力借鉴
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 关联：[33_multi_layer_experience_system.md](./33_multi_layer_experience_system.md)（L7监测层的具体实现）
