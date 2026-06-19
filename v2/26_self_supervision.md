# 26 · 自我监督（Self-Supervision）

> 系统元能力4：系统对自身的监督——并行/互斥/同步/控制/异常/重复/死锁等全场景。

---

## 一、定位

V2_26源自V1_26_execution_supervision，整合到V2的系统元能力层。

**V2明确区分**：
- V2_10过程管控：在任务执行层面管控任务过程
- V2_26自我监督：在系统层面对系统自身的监督

两者层次不同：
- V2_10管"任务"
- V2_26管"系统"

---

## 二、监督的层次

```
L5 战略监督（系统层面）
L4 目标监督
L3 流程监督
L2 资源监督
L1 操作监督
```

---

## 三、并行执行监督

### 3.1 并行的复杂性

- 数据竞争
- 资源竞争
- 顺序假设错误
- 死锁

### 3.2 并行监督机制

```typescript
interface ParallelSupervision {
  // 并行组识别
  identifyParallelGroups(plan: Plan): ParallelGroup[];
  
  // 资源隔离
  isolateResources(group: ParallelGroup): Isolation;
  
  // 结果聚合
  aggregateResults(results: Result[]): AggregatedResult;
  
  // 冲突检测
  detectConflicts(results: Result[]): Conflict[];
}
```

### 3.3 并行模式

- 数据并行
- 任务并行
- 流水线并行

---

## 四、互斥执行监督

### 4.1 锁机制

```typescript
interface MutualExclusion {
  locks: {
    mutex: Mutex;
    rwlock: ReadWriteLock;
    semaphore: Semaphore;
  };
  
  acquire(resource: string, type: LockType): Promise<Lock>;
  release(lock: Lock): void;
}
```

### 4.2 死锁检测

```typescript
interface DeadlockDetection {
  resourceAllocationGraph: ResourceAllocationGraph;
  cycleDetection: boolean;
  
  // 检测算法
  algorithm: 'DFS' | 'BFS' | 'Tarjan';
}
```

---

## 五、有序执行监督

### 5.1 顺序保证

```typescript
interface OrderingGuarantee {
  orderingTypes: 'causal' | 'total' | 'sequential' | 'fifo';
  constraints: OrderConstraint[];
  
  // 拓扑排序
  topologicalSort(): Order[];
}
```

### 5.2 关键路径

```typescript
interface CriticalPath {
  tasks: string[];
  totalDuration: number;
  criticalTasks: string[];
}
```

---

## 六、同步控制

### 6.1 同步原语

- 信号量
- 屏障
- 条件变量
- Future/Promise
- 倒计时门闩

### 6.2 同步监督

```typescript
interface SynchronizationSupervision {
  deadlockDetection: DeadlockDetector;
  livelockDetection: LivelockDetector;
  starvationDetection: StarvationDetector;
  timeoutHandling: TimeoutHandler;
}
```

---

## 七、执行控制

### 7.1 控制操作

```typescript
interface ExecutionControl {
  start(execution: Execution): void;
  pause(execution: Execution): void;
  resume(execution: Execution): void;
  terminate(execution: Execution, reason: string): void;
  cancel(execution: Execution, reason: string): void;
  restart(execution: Execution, fromCheckpoint: boolean): void;
  throttle(execution: Execution, rate: number): void;
}
```

### 7.2 检查点

```typescript
interface Checkpoint {
  state: StateSnapshot;
  resumePoint: string;
  context: ExecutionContext;
  
  create(execution: Execution): Checkpoint;
  restore(checkpoint: Checkpoint): Execution;
}
```

---

## 八、动态更新

```typescript
interface DynamicUpdate {
  hotReload: {
    codeUpdate: boolean;
    configUpdate: boolean;
    promptUpdate: boolean;
  };
  
  stateMigration: MigrationPlan;
  versionSwitching: 'blue-green' | 'canary' | 'feature-flag';
}
```

---

## 九、异常终止

### 9.1 优雅终止

```typescript
interface GracefulTermination {
  // 阶段
  phases: {
    stopAccepting: () => Promise<void>;
    drainCurrent: () => Promise<void>;
    saveState: () => Promise<void>;
    releaseResources: () => Promise<void>;
    notify: () => Promise<void>;
  };
  
  // 超时强制终止
  forceTermination: {
    timeout: number;
    cleanup: CleanupAction[];
  };
}
```

### 9.2 部分终止

- 取消子任务
- 取消分支
- 保留关键
- 回滚进度

---

## 十、重复执行监督

### 10.1 幂等性

```typescript
interface IdempotencyGuarantee {
  // 幂等性键
  idempotencyKey: {
    generate(): string;
    check(key: string): boolean;
    expire(key: string, ttl: number): void;
  };
  
  // 副作用处理
  sideEffectHandling: {
    detect: boolean;
    compensate: boolean;
    rollback: boolean;
  };
}
```

### 10.2 重试机制

```typescript
interface RetryMechanism {
  strategy: {
    maxAttempts: number;
    backoff: 'exponential' | 'linear' | 'fixed';
  };
  
  retryCondition: {
    retryableErrors: string[];
    nonRetryableErrors: string[];
  };
}
```

### 10.3 防重复

- 单例锁
- 去重
- 状态保护

---

## 十一、死锁监督

### 11.1 死锁类型

- 资源死锁
- 通信死锁
- 状态死锁
- 逻辑死锁

### 11.2 死锁预防

```typescript
interface DeadlockPrevention {
  lockOrdering: boolean;
  oneTimeLock: boolean;
  noHoldAndWait: boolean;
  preemption: boolean;
  cycleDetection: boolean;
}
```

### 11.3 死锁恢复

- 回滚
- 终止
- 抢占

---

## 十二、监控与告警

```typescript
interface SelfSupervisionMonitoring {
  performance: {
    throughput: number;
    latency: number;
  };
  errors: {
    errorRate: number;
    recoveryRate: number;
  };
  concurrency: {
    activeTasks: number;
    deadlockCount: number;
  };
  health: HealthStatus;
}
```

---

## 十三、智能异常检测

```typescript
interface IntelligentAnomalyDetection {
  methods: {
    ruleBased: RuleEngine;
    statistical: StatisticalDetector;
    mlBased: MLDetector;
    ensemble: EnsembleDetector;
  };
  
  // 预测性监督
  predictive: {
    failurePrediction: boolean;
    bottleneckPrediction: boolean;
    timeoutPrediction: boolean;
  };
}
```

---

## 十四、与V1的关系

V2_26源自V1_26_execution_supervision，但归类为**系统元能力**而非任务能力。

**重新定位的理由**：
- 监督的对象是系统自身的运行状态
- 而非任务执行的过程（V2_10）
- 这是一个更高层次的元能力

---

## 十五、与其他能力的关系

### 15.1 与V2_10的区别

| 维度 | V2_10 过程管控 | V2_26 自我监督 |
|------|--------------|--------------|
| 对象 | 任务执行过程 | 系统自身运行 |
| 层次 | 任务层 | 系统层 |
| 时机 | 任务执行中 | 系统运行始终 |
| 焦点 | 任务质量 | 系统健康 |

### 15.2 协同

- V2_10产生过程数据 → V2_26分析系统状态
- V2_26检测系统异常 → 反馈给V2_10调整任务
- V2_26发现死锁等 → 触发V2_10的恢复策略

---

## 十六、兜底降级协作 ⭐ V2_32

V2_26自我监督与V2_32兜底降级紧密协作：

```typescript
interface SelfSupervisionResilience {
  // 异常检测 → V2_32异常处理
  anomalyDetection: {
    detected: Anomaly[];
    handler: 'V2_32.handleException';
  };
  
  // 死锁检测 → V2_32死锁恢复
  deadlockHandling: {
    detection: 'V2_26.DeadlockDetection';
    prevention: 'V2_32.DeadlockPrevention';
    recovery: 'V2_32.DeadlockRecovery';
  };
  
  // 异常终止 → V2_32优雅终止
  gracefulTermination: {
    trigger: 'V2_26.AbnormalState';
    execution: 'V2_32.GracefulTermination';
    force: 'V2_32.ForceTermination';
  };
  
  // 重复执行 → V2_32幂等性
  idempotencyControl: {
    check: 'V2_26.DuplicateCheck';
    guarantee: 'V2_32.IdempotencyGuarantee';
  };
  
  // 动态更新 → V2_32降级
  dynamicUpdate: {
    detection: 'V2_26.ChangeDetection';
    execution: 'V2_32.DynamicUpdate';
  };
}
```

**V2_26与V2_32的关系**：
- V2_26负责"发现异常"
- V2_32负责"处理异常"
- 两者形成"检测-响应"闭环

---

## 十七、总结

V2_26自我监督是系统对自身的**元层级监督能力**，确保系统在复杂环境下的稳定运行。

**关键特征**：
1. **全场景覆盖**：并行/互斥/有序/同步/控制/动态/终止/重复/死锁
2. **多层监督**：战略/目标/流程/资源/操作
3. **实时响应**：即时发现即时处理
4. **智能检测**：基于多方法的异常检测
5. **优雅降级**：失败不扩散（V2_32兜底降级支撑）
6. **异常处理**：与V2_32形成检测-响应闭环

**核心价值**：
- 工业级可靠性
- 系统稳定运行
- 自我保护能力
- 可预测行为

> 下一篇：[27_ops_engineering.md](./27_ops_engineering.md) - 运维工程
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十八、异常信息捕获与上报 ⭐ V2.1新增

V2_26扩展为**完整的异常信息捕获与上报机制**：

### 18.1 异常检测与捕获

```typescript
interface ExceptionCapture {
  // 检测点
  detectionPoints: {
    operationBoundary: boolean;       // 操作边界检测
    resourceThreshold: boolean;        // 资源阈值检测
    behaviorAnomaly: boolean;          // 行为异常检测
    stateInconsistency: boolean;       // 状态不一致检测
  };
  
  // 捕获策略
  captureStrategy: {
    immediate: boolean;                // 立即捕获
    batched: boolean;                  // 批量捕获
    sampled: boolean;                  // 采样捕获
  };
  
  // 上下文捕获
  contextCapture: {
    callStack: boolean;                // 调用栈
    variables: boolean;                // 变量
    stateSnapshot: boolean;            // 状态快照
    resourceUsage: boolean;            // 资源使用
    recentHistory: boolean;            // 最近历史
  };
}
```

### 18.2 异常分类

```typescript
interface ExceptionClassification {
  // 类别
  category: 
    | 'timeout'              // 超时
    | 'resource'             // 资源
    | 'dependency'           // 依赖
    | 'logic'                // 逻辑
    | 'state'                // 状态
    | 'concurrency'          // 并发
    | 'external';            // 外部
  
  // 严重性
  severity: 'critical' | 'high' | 'medium' | 'low';
  
  // 可恢复性
  recoverability: 'auto' | 'manual' | 'terminal';
  
  // 影响范围
  impact: {
    scope: 'single' | 'partial' | 'system';
    duration: 'transient' | 'persistent';
  };
}
```

### 18.3 异常上报

```typescript
interface ExceptionReporting {
  // 上报通道
  channels: {
    immediate: V2_28.AlertChannel;     // 即时通道（critical）
    normal: V2_28.LogChannel;          // 普通通道（high/medium）
    archival: V2_28.StorageChannel;    // 归档通道（low/info）
  };
  
  // 上报内容
  content: {
    summary: string;                    // 摘要
    detail: ExceptionInformation;       // 详细信息
    context: ExceptionContext;          // 上下文
    impact: ExceptionImpact;            // 影响
    suggestedAction?: string;           // 建议动作
  };
  
  // 接收方
  receivers: {
    oncallTeam: boolean;                // 值班团队
    supervisorAgent: boolean;            // 监督智能体
    safetyGuard: boolean;                // 安全卫士
    costManager: boolean;                // 成本管理
    user: boolean;                       // 用户（关键异常）
  };
}
```

### 18.4 异常处理的决策树

```
异常捕获
   │
   ▼
┌─────────────────┐
│ 严重性评估      │  critical / high / medium / low
└────────┬────────┘
         ▼
┌─────────────────┐
│ 可恢复性评估    │  auto / manual / terminal
└────────┬────────┘
         ▼
┌─────────────────┐
│ 决策：处理路径   │
└────────┬────────┘
         │
    ┌────┴────┬────────┬────────┐
    │         │        │        │
 自动恢复  升级智能体  升级用户  记录
    │         │        │        │
 重试/降级  V2_12  V2_18  V2_28
    │         │        │        │
 V2_32    上报      通知     存储
```

### 18.5 异常响应时间

```typescript
interface ExceptionResponseTime {
  critical: {
    detection: '<1s';
    response: '<5s';
    mitigation: '<1min';
  };
  
  high: {
    detection: '<5s';
    response: '<1min';
    mitigation: '<15min';
  };
  
  medium: {
    detection: '<1min';
    response: '<15min';
    mitigation: '<1hour';
  };
  
  low: {
    detection: '<15min';
    response: '<1hour';
    mitigation: '<24hour';
  };
}
```

### 18.6 与V2_32的异常处理协同

```typescript
interface V26V32ExceptionCoordination {
  // V2_26检测 → V2_32处理
  detectionToHandling: {
    detection: 'V2_26.AnomalyDetection';
    classification: 'V2_26.ExceptionClassification';
    handoff: 'V2_32.ExceptionHandling';
  };
  
  // V2_32处理 → V2_26监督
  handlingToSupervision: {
    execution: 'V2_32.FallbackStrategy';
    monitoring: 'V2_26.HandlingMonitoring';
    verification: 'V2_26.ResultVerification';
  };
}
```

---

## 十九、总结（更新）

V2_26自我监督是系统对自身的**元层级监督能力**，包括：

1. 监督能力（并行/互斥/有序/同步/控制/动态/终止/重复/死锁）
2. 异常检测能力（多种检测方法）
3. 异常捕获能力（上下文丰富）
4. 异常分类能力（多维度分类）
5. 异常上报能力（多通道）
6. 异常响应能力（分级响应）
7. 与V2_32的异常处理协同

**核心价值**：
- 工业级可靠性
- 系统稳定运行
- 自我保护能力
- 可预测行为
- 异常信息完整可观测

> 下一篇：[27_ops_engineering.md](./27_ops_engineering.md) - 运维工程
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 可观测：[28_observability.md](./28_observability.md)（异常信息记录）
