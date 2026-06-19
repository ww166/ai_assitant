# 27 · 运维工程（Ops Engineering）

> 系统元能力5：A/B测试、灰度发布、混沌工程、回滚。

---

## 一、定位

V2_27源自V1_31_ops_engineering，归类为系统元能力。

---

## 二、A/B测试框架

### 2.1 实验设计

```typescript
interface ABTestFramework {
  experiment: Experiment;
  
  // 变体
  variants: Variant[];
  
  // 流量分配
  allocation: TrafficAllocation;
  
  // 目标指标
  metrics: MetricConfig[];
  
  // 停止条件
  stopConditions: StopCondition[];
}
```

### 2.2 AI特定A/B测试

- 模型版本对比
- 提示词对比
- 工作流对比
- 路由策略对比

### 2.3 统计显著性

- 样本量计算
- P值
- 置信区间
- 显著性判断

---

## 三、灰度发布（Canary）

### 3.1 阶段定义

```typescript
interface CanaryStage {
  trafficPercent: number;
  segmentation: SegmentationRule[];
  duration: number;
  thresholds: Threshold[];
}
```

### 3.2 流量分配

- 随机分配
- 用户分群
- 地理分群
- 一致性保证

### 3.3 Feature Flags

```typescript
interface FeatureFlag {
  enabled: boolean;
  rules: FlagRule[];
  rollout: {
    percentage: number;
    schedule: RolloutSchedule;
  };
}
```

---

## 四、回滚机制

### 4.1 回滚策略

```typescript
interface RollbackMechanism {
  triggers: RollbackTrigger[];
  granularity: {
    model: ModelRollback;
    config: ConfigRollback;
    code: CodeRollback;
    feature: FeatureRollback;
  };
  
  execution: {
    strategy: 'immediate' | 'gradual' | 'conditional';
    timeout: number;
  };
}
```

### 4.2 自动回滚

- 监控指标
- 异常检测
- 自动决策
- 通知

---

## 五、混沌工程

### 5.1 实验设计

```typescript
interface ChaosEngineering {
  steadyState: SteadyStateHypothesis;
  faultInjection: FaultInjection[];
  blastRadius: {
    scope: 'single-instance' | 'service' | 'region' | 'global';
    percentage: number;
  };
}
```

### 5.2 AI特定的故障注入

```typescript
interface AIChaosEngineering {
  llmFaults: {
    providerFailover: boolean;
    modelDegradation: boolean;
    rateLimit: boolean;
    timeoutSimulation: boolean;
    hallucinationSpike: boolean;
  };
  
  toolFaults: {
    toolUnavailable: boolean;
    slowTool: boolean;
    partialFailure: boolean;
  };
  
  agentFaults: {
    agentCrash: boolean;
    stuckAgent: boolean;
    infiniteLoop: boolean;
  };
}
```

---

## 六、监控告警

```typescript
interface MonitoringMetrics {
  infrastructure: {cpu: number; memory: number;};
  application: {qps: number; latency: number; errorRate: number;};
  aiSpecific: {llmCallRate: number; avgTokens: number; cacheHitRate: number;};
  business: {taskCompletionRate: number; userSatisfaction: number;};
}
```

---

## 七、SLO/SLA

```typescript
interface SLO {
  availability: number;       // 0.999
  latencyTarget: number;      // p99 < X
  errorBudget: number;
}
```

---

## 八、事件响应

```typescript
interface IncidentManagement {
  detection: AutomaticDetection;
  severity: 'sev1' | 'sev2' | 'sev3' | 'sev4';
  response: IncidentResponse;
  postmortem: Postmortem;
}
```

---

## 九、CI/CD for AI

- AI特定检查
- 模型行为验证
- Prompt验证
- 工具验证
- 智能体验证

---

## 十、与V1的关系

V2_27源自V1_31_ops_engineering。

---

## 十一、与其他能力的关系

V2_27与V2_26（自我监督）协同：
- V2_26监督系统运行时
- V2_27管理系统发布和演进

V2_27与V2_32（兜底降级）紧密协同：
- 混沌工程验证V2_32的兜底降级机制
- 回滚机制是V2_32的终极兜底
- 灰度发布是V2_32降级的渐进实施

```typescript
interface OpsEngineeringResilience {
  // 混沌工程验证兜底
  chaosVerifyingFallback: {
    faultInjection: 'V2_27.FaultInjection';
    verifyFallback: 'V2_32.FallbackEffectiveness';
  };
  
  // 回滚作为终极兜底
  rollbackAsFinalFallback: {
    trigger: 'V2_32.AllFallbacksFailed';
    action: 'V2_27.RollbackToLastGoodState';
  };
  
  // 灰度发布验证降级
  canaryValidatingDegradation: {
    testInCanary: 'V2_27.CanaryRelease';
    validateDegradation: 'V2_32.DegradationAcceptable';
  };
}
```

---

## 十二、SRE工程化能力 ⭐ V2.42新增

借鉴业界真实可验证的SRE实践：

### 12.1 事故响应（PagerDuty, incident.io, Opsgenie）

```typescript
interface IncidentResponse {
  onCall: {
    schedule: 'follow-the-sun' | 'business-hours' | 'custom';
    rotation: boolean;
    escalation: EscalationPolicy;
  };
  
  roles: {
    incidentCommander: string;
    communicationLead: string;
    operationsLead: string;
    scribe: string;
  };
  
  severity: ('sev1' | 'sev2' | 'sev3' | 'sev4')[];
  
  lifecycle: ('triggered' | 'acknowledged' | 'investigating' | 'identified' | 'mitigated' | 'resolved' | 'postMortem')[];
  
  communication: {
    statusPage: boolean;
    internalUpdates: boolean;
    externalUpdates: boolean;
  };
}
```

### 12.2 事后总结（Google SRE, Etsy, Atlassian）

借鉴Google SRE的blameless文化：

```typescript
interface Postmortem {
  culture: 'blameless';             // 不追责
  
  structure: {
    summary: string;
    timeline: Timeline;
    rootCause: string;
    whatWentWell: string[];
    whatDidntGoWell: string[];
    actionItems: ActionItem[];
    lessonsLearned: string[];
  };
  
  rootCauseAnalysis: {
    method: '5-whys' | 'fishbone' | 'fault-tree';
  };
  
  knowledgeSharing: {
    blameless: boolean;
    openToAll: boolean;
    archive: boolean;
  };
}
```

### 12.3 SLO/SLI/Error Budget（Google SRE Book）

借鉴Google SRE Book/Workbook：

```typescript
interface SLOEngineering {
  sli: {
    availability: { target: number };
    latency: { p99Target: number };
    throughput: { target: number };
    correctness: { target: number };
  };
  
  errorBudget: {
    burnRateAlerts: {
      fastBurn: { window1h: { threshold: number } };
      mediumBurn: { window6h: { threshold: number } };
      slowBurn: { window24h: { threshold: number } };
    };
    
    exhaustionResponse: {
      freezeReleases: boolean;
      requireCTOApproval: boolean;
      rollback: boolean;
    };
  };
}
```

### 12.4 特性开关（LaunchDarkly, Unleash, Flagsmith, GrowthBook）

借鉴业界真实开源方案：

| 方案 | 来源 | 特点 |
|------|------|------|
| **Unleash** | github.com/Unleash/unleash | 开源 |
| **Flagsmith** | github.com/Flagsmith/flagsmith | 开源+SaaS |
| **GrowthBook** | github.com/growthbook/growthbook | 开源+A/B |
| **LaunchDarkly** | launchdarkly.com | 商业标准 |

```typescript
interface FeatureFlagManagement {
  flagTypes: ('boolean' | 'multivariate' | 'gradualRollout' | 'experiment' | 'killSwitch')[];
  
  targeting: {
    userSegments: string[];
    progressiveRollout: {
      percentage: number;
      cohortExpansion: boolean;
    };
  };
  
  experimentation: {
    abTesting: boolean;
    multiVariant: boolean;
    statisticalSignificance: boolean;
  };
}
```

### 12.5 渐进式交付（Argo Rollouts, Flagger, Spinnaker）

借鉴业界真实方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Argo Rollouts** | github.com/argoproj/argo-rollouts | K8s渐进式交付 |
| **Flagger** | github.com/fluxcd/flagger | GitOps渐进式 |
| **Spinnaker** | github.com/spinnaker/spinnaker | Netflix多云CD |

```typescript
interface ProgressiveDelivery {
  strategies: {
    canary: {
      steps: CanaryStep[];
      trafficSplitting: 'header' | 'weight';
      analysis: 'metrics-based' | 'manual';
      abortOnFailure: boolean;
    };
    
    blueGreen: {
      activeService: string;
      previewService: string;
      promotion: 'auto' | 'manual';
    };
  };
  
  automatedAnalysis: {
    metrics: ('latency' | 'error_rate' | 'saturation')[];
    thresholds: Record<string, number>;
    rollbackOnFailure: boolean;
  };
}
```

详细设计见V2_42工程化实践。

---

## 十三、系统全生命周期管理 ⭐ V2.1新增

V2_27扩展为完整的系统全生命周期管理能力：

### 13.1 动态升级（Dynamic Upgrade）

```typescript
interface DynamicUpgrade {
  // 热更新
  hotReload: {
    codeHotReload: boolean;           // 代码热更新
    configHotReload: boolean;          // 配置热更新
    promptHotReload: boolean;          // 提示词热更新
    modelHotReload: boolean;           // 模型热加载
    skillHotReload: boolean;           // 技能热加载
  };
  
  // 更新机制
  updateMechanism: {
    watchMode: boolean;                // 监听模式
    validateBeforeApply: boolean;      // 应用前验证
    atomicUpdate: boolean;             // 原子更新
    rollbackOnError: boolean;          // 出错回滚
  };
  
  // 版本管理
  versioning: {
    semanticVersion: boolean;          // 语义化版本
    compatibilityCheck: boolean;       // 兼容性检查
    multiVersionSupport: boolean;       // 多版本支持
  };
}
```

### 13.2 优雅升级（Graceful Upgrade）

```typescript
interface GracefulUpgrade {
  // 渐进式升级
  gradualUpgrade: {
    canaryRelease: boolean;            // 灰度发布
    blueGreen: boolean;                // 蓝绿部署
    rollingUpdate: boolean;            // 滚动更新
  };
  
  // 流量控制
  trafficControl: {
    trafficSplitting: boolean;          // 流量分割
    progressiveRampUp: boolean;        // 渐进提升
    automaticRollback: boolean;         // 自动回滚
  };
  
  // 双版本并行
  dualVersion: {
    parallelRunning: boolean;           // 并行运行
    resultComparison: boolean;          // 结果对比
    switchOver: boolean;               // 切换
  };
}
```

### 13.3 优雅关闭（Graceful Shutdown）

```typescript
interface GracefulShutdown {
  // 信号处理
  signalHandling: {
    sigtermHandler: boolean;            // SIGTERM处理
    sigintHandler: boolean;             // SIGINT处理
    sigquitHandler: boolean;            // SIGQUIT处理
  };
  
  // 关闭流程
  shutdownProcess: {
    // 阶段1：停止接收新请求
    stopAcceptingNew: boolean;           // 停止接收
    timeout: number;                      // 超时
    
    // 阶段2：等待当前任务
    drainCurrent: boolean;                // 排空当前
    timeout: number;                      // 超时
    
    // 阶段3：保存状态
    saveState: boolean;                   // 保存状态
    checkpointSave: boolean;              // 检查点保存
    
    // 阶段4：释放资源
    releaseResources: boolean;            // 释放资源
    closeConnections: boolean;            // 关闭连接
    
    // 阶段5：通知
    notifySubscribers: boolean;           // 通知订阅者
    logShutdown: boolean;                 // 记录关闭
  };
  
  // 强制终止
  forceShutdown: {
    enabled: boolean;                     // 启用
    timeout: number;                       // 总超时
    cleanup: CleanupAction[];            // 清理动作
  };
  
  // 健康检查
  healthCheck: {
    livenessProbe: boolean;               // 存活探针
    readinessProbe: boolean;              // 就绪探针
    startupProbe: boolean;                // 启动探针
  };
}
```

### 13.4 热插拔性（Hot-Swappability）

```typescript
interface HotSwappability {
  // 模块热替换
  moduleHotSwap: {
    pluginArchitecture: boolean;          // 插件架构
    dynamicLoading: boolean;               // 动态加载
    isolationGuarantee: boolean;           // 隔离保障
  };
  
  // 服务热切换
  serviceHotSwap: {
    blueGreenDeploy: boolean;              // 蓝绿部署
    canaryRelease: boolean;                // 灰度发布
    circuitBreaker: boolean;                // 熔断器
  };
  
  // 配置热更新
  configHotReload: {
    watchMode: boolean;                     // 监听模式
    validateBeforeApply: boolean;           // 应用前验证
    rollbackOnError: boolean;               // 出错回滚
  };
  
  // 数据源热切换
  dataSourceHotSwap: {
    dualWrite: boolean;                     // 双写
    readWriteSplit: boolean;                // 读写分离
    trafficControl: boolean;                // 流量控制
  };
}
```

### 13.5 生命周期管理矩阵

| 阶段 | 关键能力 | 责任机制 |
|------|---------|---------|
| 启动 | 健康检查、依赖准备 | V2_27 + V2_28 |
| 运行 | 监控、告警、调优 | V2_28 + V2_32 |
| 升级 | 动态更新、灰度、回滚 | V2_27 + V2_32 |
| 关闭 | 信号处理、优雅排空 | V2_27 + V2_32 |
| 重启 | 状态恢复、快速启动 | V2_27 + V2_13 |

### 13.6 部署模式

```typescript
interface DeploymentModes {
  // 蓝绿部署
  blueGreen: {
    description: '两套完整环境，瞬时切换';
    downtime: 'zero';
    rollbackTime: 'instant';
    resourceCost: '2x';
  };
  
  // 滚动部署
  rolling: {
    description: '逐批替换实例';
    downtime: 'zero';
    rollbackTime: 'medium';
    resourceCost: '1x';
  };
  
  // 金丝雀
  canary: {
    description: '小流量验证，逐步放大';
    downtime: 'zero';
    rollbackTime: 'fast';
    resourceCost: '1.1x';
  };
  
  // A/B测试
  abTesting: {
    description: '多版本同时运行，对比效果';
    downtime: 'zero';
    rollbackTime: 'fast';
    resourceCost: '2x';
  };
}
```

---

## 十四、总结

V2_27运维工程是系统在生产环境中的**运营保障能力**，与V2_32兜底降级紧密协同，并扩展为完整的系统全生命周期管理。

**核心能力扩展**：
- 动态升级（Dynamic Upgrade）
- 优雅升级（Graceful Upgrade）
- 优雅关闭（Graceful Shutdown）
- 热插拔性（Hot-Swappability）

> 下一篇：[28_observability.md](./28_observability.md) - 可观测性
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十四、变更管理与影子模式 ⭐ V2.43新增

V2_27增加**变更管理**和**影子模式**：

### 借鉴业界成熟方案

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **ServiceNow** | servicenow.com | 企业变更管理 |
| **Jira Service Management** | atlassian.com | 变更+审批 |
| **Istio Traffic Mirroring** | istio.io | 流量镜像 |
| **AWS Shadow Testing** | aws.amazon.com | 影子测试 |

```typescript
interface ChangeManagement {
  changeTypes: {
    standard: '标准变更（预先批准）';
    normal: '正常变更（需要审批）';
    emergency: '紧急变更（快速审批）';
  };
  
  workflow: {
    request: '变更请求';
    assessment: '影响评估';
    approval: '审批';
    implementation: '实施';
    verification: '验证';
    closure: '关闭';
  };
  
  approval: {
    levels: ('technical' | 'manager' | 'cab')[];
    emergencyOverride: boolean;
  };
  
  rollback: {
    mandatory: boolean;
    tested: boolean;
    automatic: boolean;
  };
}

interface ShadowMode {
  trafficMirroring: {
    enabled: boolean;
    source: 'production';
    destination: 'shadow-system';
    sampleRate: number;
  };
  
  safetyGuarantees: {
    noResponseToUser: boolean;
    noSideEffects: boolean;
    isolated: boolean;
  };
}
```

详细设计见V2_43补充工程化。

> 下一篇：[28_observability.md](./28_observability.md) - 可观测性
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 补充工程化：[43_supplementary_engineering.md](./43_supplementary_engineering.md)
