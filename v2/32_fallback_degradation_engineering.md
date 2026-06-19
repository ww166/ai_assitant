# 32 · 兜底与降级工程化（Fallback & Degradation Engineering）

> 系统元能力7：工业级弹性工程——让系统在各种失败下都能优雅运行。

---

## 一、根本动机

### 1.1 为什么必须系统化设计兜底与降级

**根本观察**：
- AI系统依赖大量外部组件（LLM、工具、API、网络、存储）
- 任何组件都可能失败（失败是常态，不是例外）
- 用户期望"始终可用"，但现实是"部分不可用"
- 没有兜底降级的AI系统是脆弱的

**反面案例**：
- LLM Provider宕机 → 整个系统瘫痪
- 单个工具失败 → 任务卡死
- 网络抖动 → 用户等待超时
- 资源耗尽 → 系统崩溃

### 1.2 设计目标

- **优雅降级**：失败时仍能提供部分服务
- **快速恢复**：从失败状态快速回到正常
- **用户透明**：用户知道发生了什么
- **自动决策**：无需人工干预的降级决策
- **可观测**：失败和降级过程透明

---

## 二、失败模式分析（FMEA）

### 2.1 失败点全景

```
┌─────────────────────────────────────────────────────────────┐
│                   系统失败点全景图                            │
│                                                              │
│  Layer 1: LLM层                                               │
│    ├─ LLM Provider宕机（OpenAI/Anthropic/Google）            │
│    ├─ LLM调用超时                                            │
│    ├─ LLM限流（Rate Limit）                                  │
│    ├─ LLM返回错误                                            │
│    └─ LLM返回低质量（幻觉、不完整）                          │
│                                                              │
│  Layer 2: 工具层                                              │
│    ├─ 工具不可用（API错误）                                  │
│    ├─ 工具超时                                               │
│    ├─ 工具返回错误结果                                       │
│    └─ 工具返回不一致结果                                     │
│                                                              │
│  Layer 3: 数据层                                              │
│    ├─ 向量数据库不可用                                       │
│    ├─ 关系数据库连接失败                                     │
│    ├─ 知识图谱查询失败                                       │
│    └─ 缓存失效/命中率低                                      │
│                                                              │
│  Layer 4: 网络层                                              │
│    ├─ 网络断连                                               │
│    ├─ DNS解析失败                                            │
│    ├─ TLS握手失败                                            │
│    └─ 高延迟                                                  │
│                                                              │
│  Layer 5: 资源层                                              │
│    ├─ CPU/内存耗尽                                           │
│    ├─ 磁盘空间不足                                           │
│    ├─ GPU不可用                                               │
│    └─ Token配额耗尽                                          │
│                                                              │
│  Layer 6: 推理层                                              │
│    ├─ 推理超时                                               │
│    ├─ 推理陷入死循环                                          │
│    ├─ 推理结果矛盾                                           │
│    └─ 推理置信度过低                                          │
│                                                              │
│  Layer 7: 智能体层                                            │
│    ├─ 智能体卡死                                              │
│    ├─ 智能体崩溃                                              │
│    ├─ 智能体资源耗尽                                          │
│    └─ 智能体冲突                                              │
│                                                              │
│  Layer 8: 用户交互层                                          │
│    ├─ 连接中断                                                │
│    ├─ 用户误操作                                              │
│    └─ 用户需求超出能力范围                                    │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 失败影响评估

```typescript
interface FailureImpactAssessment {
  // 失败点
  failurePoint: FailurePoint;
  
  // 影响范围
  impact: {
    users: number;             // 影响用户数
    tasks: number;             // 影响任务数
    duration: number;          // 持续时间
    severity: 'critical' | 'high' | 'medium' | 'low';
  };
  
  // 发生概率
  probability: 'high' | 'medium' | 'low' | 'rare';
  
  // 检测难度
  detectability: 'easy' | 'medium' | 'hard';
  
  // 综合风险等级（RPN = 严重性 × 概率 × 检测难度）
  rpn: number;
}
```

---

## 三、兜底与降级的设计原则

### 3.1 核心原则

**原则1：失败安全（Fail-Safe）**
> 默认状态下，系统应处于安全状态。

**原则2：优雅降级（Graceful Degradation）**
> 部分失败时仍能提供降级服务，而非完全不可用。

**原则3：快速失败（Fail-Fast）**
> 检测到无法恢复的失败时，快速失败而非继续无效尝试。

**原则4：用户透明（Transparency）**
> 用户清楚知道系统的当前状态和限制。

**原则5：自动恢复（Auto-Recovery）**
> 失败条件消失后自动恢复正常服务。

**原则6：可观测（Observability）**
> 所有失败和降级过程可观测、可分析。

### 3.2 弹性设计模式

借鉴分布式系统成熟的弹性模式：

```
┌──────────────────────────────────────────────────────┐
│  弹性模式                                             │
│                                                       │
│  1. 重试（Retry）                                      │
│     - 指数退避（Exponential Backoff）                  │
│     - 抖动（Jitter）                                   │
│     - 重试上限                                          │
│                                                       │
│  2. 熔断器（Circuit Breaker）                           │
│     - Closed → Open → Half-Open                      │
│     - 防止雪崩                                          │
│                                                       │
│  3. 舱壁（Bulkhead）                                   │
│     - 资源隔离                                          │
│     - 防止级联失败                                      │
│                                                       │
│  4. 超时（Timeout）                                    │
│     - 连接超时                                          │
│     - 读取超时                                          │
│     - 总超时                                            │
│                                                       │
│  5. 限流（Rate Limit）                                 │
│     - 令牌桶                                            │
│     - 漏桶                                              │
│     - 滑动窗口                                          │
│                                                       │
│  6. 背压（Backpressure）                               │
│     - 异步处理                                          │
│     - 队列                                              │
│     - 降级服务                                          │
│                                                       │
│  7. 降级（Degradation）                                │
│     - 功能降级                                          │
│     - 性能降级                                          │
│     - 质量降级                                          │
│                                                       │
│  8. 兜底（Fallback）                                   │
│     - 默认值                                            │
│     - 缓存结果                                          │
│     - 备选方案                                          │
│     - 人工兜底                                          │
└──────────────────────────────────────────────────────┘
```

---

## 四、降级策略矩阵

### 4.1 按失败类型分类

| 失败类型 | 降级策略 | 兜底方案 | 优先级 |
|---------|---------|---------|--------|
| **LLM Provider宕机** | 切换备选Provider | 使用本地小模型 | P0 |
| **LLM超时** | 重试+缩短超时 | 返回"暂时无法处理" | P1 |
| **LLM限流** | 排队等待 | 切换Provider | P0 |
| **LLM低质量** | 重试+优化prompt | 标注不确定性 | P1 |
| **工具不可用** | 跳过该工具 | 手工替代 | P1 |
| **工具超时** | 重试+简化调用 | 使用缓存结果 | P1 |
| **工具错误结果** | 重试+参数调整 | 跳过该步骤 | P2 |
| **数据库不可用** | 使用本地缓存 | 返回错误提示 | P0 |
| **知识图谱查询失败** | 使用简化查询 | 返回空结果 | P2 |
| **网络断连** | 重试+离线模式 | 暂停任务 | P0 |
| **CPU/内存耗尽** | 拒绝新任务 | 排队等待 | P0 |
| **Token配额耗尽** | 切换小模型 | 暂停非关键功能 | P0 |
| **推理超时** | 重试+简化任务 | 返回部分结果 | P1 |
| **推理死循环** | 强制终止 | 重置状态 | P0 |
| **智能体卡死** | 重启智能体 | 切换智能体 | P0 |
| **连接中断** | 重连 | 等待用户重连 | P1 |
| **用户需求超出能力** | 部分满足 | 诚实告知 | P2 |

### 4.2 降级决策树

```
检测到失败
   │
   ▼
失败可恢复？
   ├─ 是 → 重试
   │    ├─ 成功 → 恢复正常
   │    └─ 失败（达到重试上限） → 进入降级流程
   └─ 否 → 直接进入降级流程
              │
              ▼
         评估失败严重性
              │
              ├─ 关键路径 → 立即降级
              ├─ 非关键路径 → 标记警告，继续
              └─ 边缘情况 → 记录日志
                  │
                  ▼
         选择降级策略
              │
              ├─ 模型降级（大→小）
              ├─ 功能降级（高级→基础）
              ├─ 性能降级（响应慢但可用）
              └─ 质量降级（结果粗糙但能用）
                  │
                  ▼
         选择兜底方案
              │
              ├─ 默认值
              ├─ 缓存结果
              ├─ 备选Provider/工具
              └─ 人工介入
                  │
                  ▼
         通知用户
              │
              ▼
         持续监控
              │
              ▼
         条件改善 → 自动恢复
```

---

## 五、熔断器（Circuit Breaker）

### 5.1 熔断器状态机

```
        ┌─────────────────┐
        │     CLOSED      │  正常状态
        │   正常处理请求   │
        └────────┬────────┘
                 │ 失败率超过阈值
                 ▼
        ┌─────────────────┐
        │      OPEN       │  熔断状态
        │   快速失败      │
        └────────┬────────┘
                 │ 超时时间到
                 ▼
        ┌─────────────────┐
        │   HALF_OPEN     │  半开状态
        │   试探性请求    │
        └────────┬────────┘
                 │
        ┌────────┴────────┐
        │                 │
   试探成功         试探失败
        │                 │
        ▼                 ▼
    CLOSED            OPEN
```

### 5.2 熔断器实现

```typescript
interface CircuitBreaker {
  // 状态
  state: 'CLOSED' | 'OPEN' | 'HALF_OPEN';
  
  // 配置
  config: {
    failureThreshold: number;      // 触发熔断的失败次数
    successThreshold: number;      // 关闭熔断的成功次数
    timeout: number;               // OPEN状态持续时间
    monitoringWindow: number;      // 统计窗口
    halfOpenMaxRequests: number;  // HALF_OPEN允许的试探请求数
  };
  
  // 统计
  stats: {
    totalRequests: number;
    failedRequests: number;
    successfulRequests: number;
    consecutiveFailures: number;
    lastFailureTime?: Date;
  };
  
  // 操作
  execute<T>(operation: () => Promise<T>): Promise<T>;
  
  // 事件
  onStateChange: (from: State, to: State) => void;
}
```

### 5.3 熔断器应用

```typescript
// LLM调用熔断器
const llmCircuitBreaker = new CircuitBreaker({
  failureThreshold: 5,           // 5次失败
  successThreshold: 3,           // 3次成功
  timeout: 60000,                // 60秒后试探
  monitoringWindow: 60000,       // 1分钟窗口
  halfOpenMaxRequests: 1,
});

// 工具调用熔断器
const toolCircuitBreaker = new CircuitBreaker({
  failureThreshold: 10,
  successThreshold: 5,
  timeout: 30000,
});

// 数据库调用熔断器
const dbCircuitBreaker = new CircuitBreaker({
  failureThreshold: 20,
  successThreshold: 10,
  timeout: 10000,
});
```

---

## 六、超时管理

### 6.1 超时的层次

```typescript
interface TimeoutHierarchy {
  // 全局超时
  global: {
    totalTaskTimeout: number;     // 整个任务超时
    maxDuration: number;          // 最长执行时间
  };
  
  // 阶段超时
  stage: {
    inputUnderstanding: number;   // 输入理解超时
    thinking: number;             // 思考超时
    execution: number;            // 执行超时
    delivery: number;             // 交付超时
  };
  
  // 操作超时
  operation: {
    llmCall: number;              // LLM调用超时
    toolCall: number;             // 工具调用超时
    dbQuery: number;              // 数据库查询超时
    networkRequest: number;       // 网络请求超时
  };
  
  // 连接超时
  connection: {
    connect: number;              // 连接超时
    read: number;                 // 读取超时
    write: number;                // 写入超时
    idle: number;                 // 空闲超时
  };
}
```

### 6.2 自适应超时

```typescript
interface AdaptiveTimeout {
  // 基于历史调整
  historyBased: {
    p99Duration: number;
    p95Duration: number;
    baseline: number;
  };
  
  // 基于负载调整
  loadBased: {
    currentLoad: number;
    adjustFactor: number;
  };
  
  // 基于重要性调整
  importanceBased: {
    critical: number;
    normal: number;
    background: number;
  };
  
  // 动态计算
  calculate(context: TimeoutContext): number;
}
```

### 6.3 超时处理

```typescript
interface TimeoutHandling {
  // 检测
  detectTimeout(operation: Operation): boolean;
  
  // 取消操作
  cancel(operation: Operation): void;
  
  // 清理资源
  cleanup(operation: Operation): void;
  
  // 兜底
  fallback(operation: Operation): FallbackResult;
  
  // 记录
  log(operation: Operation, timeout: TimeoutInfo): void;
  
  // 通知
  notify(operation: Operation, timeout: TimeoutInfo): void;
}
```

---

## 七、重试策略

### 7.1 重试的层次

```typescript
interface RetryHierarchy {
  // 即时重试（同步）
  immediate: {
    enabled: boolean;
    maxAttempts: number;          // 默认1-3次
    delay: number;                // 通常0
  };
  
  // 延迟重试（异步）
  delayed: {
    enabled: boolean;
    maxAttempts: number;          // 默认3-5次
    initialDelay: number;         // 初始延迟
    backoffStrategy: 'fixed' | 'linear' | 'exponential';
    maxDelay: number;
  };
  
  // 后台重试
  background: {
    enabled: boolean;
    queueDepth: number;
    workerCount: number;
  };
}
```

### 7.2 指数退避+抖动

```typescript
interface ExponentialBackoff {
  // 公式
  // delay = min(cap, base * 2^attempt) + random(0, jitter)
  
  config: {
    baseDelay: number;            // 基础延迟，如100ms
    maxDelay: number;             // 最大延迟，如30s
    maxAttempts: number;          // 最大尝试次数
    jitter: number;               // 抖动范围，如100ms
  };
  
  // 示例
  // attempt 0: 100ms + jitter
  // attempt 1: 200ms + jitter
  // attempt 2: 400ms + jitter
  // attempt 3: 800ms + jitter
  // attempt 4: 1600ms + jitter
  // capped at 30s
  
  calculate(attempt: number): number;
}
```

### 7.3 重试条件判断

```typescript
interface RetryPolicy {
  // 可重试的错误
  retryableErrors: {
    networkError: boolean;        // 网络错误
    timeoutError: boolean;        // 超时
    rateLimitError: boolean;      // 限流（但要等）
    serviceUnavailable: boolean;  // 服务不可用
    transientError: boolean;      // 瞬时错误
  };
  
  // 不可重试的错误
  nonRetryableErrors: {
    authenticationError: boolean; // 认证错误
    invalidInput: boolean;        // 输入无效
    permissionDenied: boolean;     // 权限拒绝
    notFound: boolean;            // 资源不存在
    clientError: boolean;         // 客户端错误（4xx）
  };
  
  // 上下文感知
  contextAware: {
    criticalOperations: RetryPolicy;     // 关键操作：积极重试
    normalOperations: RetryPolicy;       // 普通操作：标准重试
    backgroundOperations: RetryPolicy;   // 后台操作：保守重试
  };
}
```

---

## 八、舱壁模式（Bulkhead）

### 8.1 资源隔离

```typescript
interface BulkheadIsolation {
  // 按租户隔离
  tenantIsolation: {
    enabled: boolean;
    resourcePool: ResourcePool;
    isolation: 'process' | 'thread' | 'semaphore';
  };
  
  // 按任务类型隔离
  taskTypeIsolation: {
    criticalTasks: ResourcePool;
    normalTasks: ResourcePool;
    backgroundTasks: ResourcePool;
  };
  
  // 按服务隔离
  serviceIsolation: {
    llmPool: ResourcePool;
    toolPool: ResourcePool;
    dbPool: ResourcePool;
  };
  
  // 隔离的资源池
  resourcePools: ResourcePool[];
}
```

### 8.2 资源池

```typescript
interface ResourcePool {
  // 容量
  capacity: {
    maxConcurrent: number;
    maxQueueSize: number;
  };
  
  // 当前状态
  state: {
    activeCount: number;
    queueLength: number;
    utilization: number;
  };
  
  // 信号量
  semaphore: Semaphore;
  
  // 队列
  queue: Queue<Request>;
  
  // 操作
  acquire(): Promise<Resource>;
  release(resource: Resource): void;
}
```

---

## 九、限流（Rate Limiting）

### 9.1 限流策略

```typescript
interface RateLimiter {
  // 令牌桶
  tokenBucket: {
    capacity: number;
    refillRate: number;           // 每秒补充的令牌数
  };
  
  // 滑动窗口
  slidingWindow: {
    windowSize: number;           // 窗口大小（毫秒）
    maxRequests: number;          // 窗口内最大请求数
  };
  
  // 用户级
  perUser: {
    enabled: boolean;
    quota: number;
  };
  
  // 全局
  global: {
    enabled: boolean;
    quota: number;
  };
}
```

### 9.2 多层限流

```typescript
interface MultiLevelRateLimit {
  // 用户层
  userLevel: {
    perMinute: number;
    perHour: number;
    perDay: number;
  };
  
  // 智能体层
  agentLevel: {
    concurrentTasks: number;
    perMinute: number;
  };
  
  // 服务层
  serviceLevel: {
    llmCallsPerMinute: number;
    toolCallsPerMinute: number;
  };
  
  // 全局层
  globalLevel: {
    totalRPS: number;
    totalRPH: number;
  };
}
```

### 9.3 限流响应

```typescript
interface RateLimitResponse {
  // 允许通过
  allow: boolean;
  
  // 拒绝
  reject: {
    reason: string;
    retryAfter: number;          // 多久后可重试
    queuePosition?: number;      // 队列位置（如果是排队）
  };
  
  // 限流头
  headers: {
    'X-RateLimit-Limit': number;
    'X-RateLimit-Remaining': number;
    'X-RateLimit-Reset': number;
    'Retry-After': number;
  };
}
```

---

## 十、降级（Degradation）

### 10.1 降级的类型

```typescript
interface DegradationStrategy {
  // 模型降级
  modelDegradation: {
    primary: ModelProfile;
    secondary: ModelProfile;     // 备选模型
    tertiary: ModelProfile;       // 兜底模型
    degradeThreshold: number;     // 触发降级的阈值
  };
  
  // 功能降级
  featureDegradation: {
    advancedFeatures: AdvancedFeature[];
    basicFeatures: BasicFeature[];
    degradedFeatures: Feature[];   // 可降级的功能
  };
  
  // 性能降级
  performanceDegradation: {
    normalLatency: number;
    degradedLatency: number;
    backgroundLatency: number;
  };
  
  // 质量降级
  qualityDegradation: {
    fullQuality: ServiceLevel;
    goodQuality: ServiceLevel;
    basicQuality: ServiceLevel;
    minimalQuality: ServiceLevel;
  };
}
```

### 10.2 降级决策

```typescript
interface DegradationDecision {
  // 当前状态评估
  assess: {
    resourceHealth: HealthStatus;
    serviceHealth: ServiceStatus[];
    costStatus: CostStatus;
    loadStatus: LoadStatus;
  };
  
  // 决策因素
  factors: {
    severity: SeverityLevel;
    duration: number;
    affectedUsers: number;
    costImpact: number;
  };
  
  // 决策结果
  decision: {
    action: 'no-degradation' | 'partial-degradation' | 'full-degradation' | 'shutdown';
    reason: string;
    timestamp: Date;
    expectedRecovery?: Date;
  };
}
```

### 10.3 分级降级

```typescript
type DegradationLevel = 
  | 'L0_NORMAL'              // 正常
  | 'L1_LIGHT'               // 轻度降级
  | 'L2_MODERATE'            // 中度降级
  | 'L3_SEVERE'              // 重度降级
  | 'L4_EMERGENCY';          // 紧急模式

interface StagedDegradation {
  // 各级降级策略
  levels: {
    L1_LIGHT: {
      actions: ('disable_non_essential_features' | 'reduce_quality')[];
    };
    L2_MODERATE: {
      actions: ('use_smaller_model' | 'reduce_functionality')[];
    };
    L3_SEVERE: {
      actions: ('use_basic_model' | 'disable_advanced_features')[];
    };
    L4_EMERGENCY: {
      actions: ('critical_only' | 'manual_only')[];
    };
  };
  
  // 触发条件
  triggers: {
    L1: 'cost > 80%' | 'latency > 1.5x';
    L2: 'cost > 90%' | 'service unavailable';
    L3: 'multiple services down';
    L4: 'critical service down';
  };
}
```

---

## 十一、兜底（Fallback）

### 11.1 兜底的层次

```typescript
interface FallbackHierarchy {
  // 第一兜底：重试
  primary: 'retry';
  
  // 第二兜底：备选
  secondary: 'alternative';
  
  // 第三兜底：降级
  tertiary: 'degradation';
  
  // 第四兜底：缓存
  quaternary: 'cached';
  
  // 第五兜底：默认值
  quinary: 'default';
  
  // 第六兜底：人工
  final: 'human';
}
```

### 11.2 各能力的兜底

#### 输入理解的兜底

```typescript
interface InputUnderstandingFallback {
  // 输入验证失败
  validationFailure: {
    // 兜底：使用宽松解析
    fallback: 'lenient_parse';
    // 再兜底：要求用户澄清
    secondFallback: 'ask_clarification';
  };
  
  // 多模态融合失败
  multimodalFailure: {
    // 兜底：使用文本模态
    fallback: 'text_only';
    // 再兜底：询问用户
    secondFallback: 'ask_user';
  };
  
  // 意图识别失败
  intentFailure: {
    // 兜底：默认处理
    fallback: 'default_intent';
    // 再兜底：枚举可能意图让用户选择
    secondFallback: 'list_intents';
  };
}
```

#### 多维思考的兜底

```typescript
interface ThinkingFallback {
  // 推理失败
  reasoningFailure: {
    // 兜底：简化推理
    fallback: 'simple_reasoning';
    // 再兜底：使用启发式
    secondFallback: 'heuristic';
    // 最终兜底：返回"不知道"
    finalFallback: 'acknowledge_uncertainty';
  };
  
  // 推理超时
  reasoningTimeout: {
    // 兜底：返回当前最佳结果
    fallback: 'partial_result';
    // 再兜底：明确告知不完整
    secondFallback: 'notify_incomplete';
  };
  
  // 多技术融合失败
  multiTechniqueFailure: {
    // 兜底：使用单一技术
    fallback: 'single_technique';
    // 再兜底：基础CoT
    secondFallback: 'basic_cot';
  };
}
```

#### 任务执行的兜底

```typescript
interface TaskExecutionFallback {
  // 任务失败
  taskFailure: {
    // 兜底：使用备选工具
    fallback: 'alternative_tool';
    // 再兜底：使用缓存结果
    secondFallback: 'cached_result';
    // 最终兜底：人工介入
    finalFallback: 'human_intervention';
  };
  
  // Computer Use失败
  computerUseFailure: {
    // 兜底：使用API（如果有）
    fallback: 'api_if_available';
    // 再兜底：人工操作
    secondFallback: 'human_operations';
  };
  
  // 工具不可用
  toolUnavailable: {
    // 兜底：使用备选工具
    fallback: 'alternative_tool';
    // 再兜底：跳过该步骤
    secondFallback: 'skip_step';
    // 最终兜底：标记任务不完整
    finalFallback: 'partial_completion';
  };
}
```

#### 信息检索的兜底

```typescript
interface RetrievalFallback {
  // 检索失败
  retrievalFailure: {
    // 兜底：使用缓存结果
    fallback: 'cached_results';
    // 再兜底：使用备选索引
    secondFallback: 'alternative_index';
    // 最终兜底：返回空+提示
    finalFallback: 'empty_with_suggestion';
  };
  
  // 数据库不可用
  databaseFailure: {
    // 兜底：使用本地缓存
    fallback: 'local_cache';
    // 再兜底：使用备份
    secondFallback: 'backup_storage';
  };
  
  // 网络不可用
  networkFailure: {
    // 兜底：使用离线模式
    fallback: 'offline_mode';
    // 再兜底：使用本地知识
    secondFallback: 'local_knowledge';
  };
}
```

#### 模型调用的兜底

```typescript
interface ModelFallback {
  // 主Provider失败
  primaryProviderFailure: {
    // 兜底：备选Provider
    fallback: 'secondary_provider';
    // 再兜底：本地小模型
    secondFallback: 'local_small_model';
    // 最终兜底：返回错误
    finalFallback: 'error_response';
  };
  
  // 模型超时
  modelTimeout: {
    // 兜底：更小模型
    fallback: 'smaller_model';
    // 再兜底：缓存结果
    secondFallback: 'cached_response';
  };
  
  // 模型限流
  modelRateLimit: {
    // 兜底：排队等待
    fallback: 'queue_wait';
    // 再兜底：切换Provider
    secondFallback: 'switch_provider';
  };
  
  // 模型质量问题
  modelQualityIssue: {
    // 兜底：重试+不同参数
    fallback: 'retry_with_params';
    // 再兜底：切换模型
    secondFallback: 'switch_model';
  };
}
```

### 11.3 通用兜底模式

```typescript
interface FallbackPattern<T> {
  // 主操作
  primary: () => Promise<T>;
  
  // 兜底链
  fallbacks: Array<{
    name: string;
    condition: (error: Error) => boolean;
    handler: () => Promise<T>;
  }>;
  
  // 执行
  async execute(): Promise<T> {
    try {
      return await this.primary();
    } catch (error) {
      for (const fallback of this.fallbacks) {
        if (fallback.condition(error)) {
          try {
            return await fallback.handler();
          } catch (fallbackError) {
            // 继续下一个兜底
            continue;
          }
        }
      }
      // 所有兜底失败
      throw new AllFallbacksFailedError(error);
    }
  }
}
```

---

## 十二、默认兜底值

### 12.1 安全默认值

```typescript
interface SafeDefaults {
  // 模型默认
  models: {
    primary: 'claude-sonnet-4-6';   // 主模型
    fallback: 'claude-haiku-4-5';   // 备选
    local: 'llama-3';                // 本地
  };
  
  // 响应默认
  responses: {
    timeout: '我处理这个任务需要更长时间，请稍后再试。';
    error: '抱歉，处理过程中出现问题。';
    partial: '部分完成的结果...';
    unavailable: '此功能暂时不可用。';
  };
  
  // 行为默认
  behavior: {
    confirmation: true;             // 默认要求确认
    safety: 'strict';                // 默认严格安全
    privacy: 'high';                 // 默认高隐私
  };
}
```

### 12.2 缓存作为兜底

```typescript
interface CacheAsFallback {
  // 缓存策略
  strategies: {
    // 响应缓存
    responseCache: {
      enabled: boolean;
      ttl: number;
      hitAsFallback: boolean;
    };
    
    // 结果缓存
    resultCache: {
      enabled: boolean;
      scope: 'task' | 'session' | 'user';
      hitAsFallback: boolean;
    };
    
    // 部分缓存
    partialCache: {
      enabled: boolean;
      usePartial: boolean;
    };
  };
}
```

---

## 十三、人工兜底

### 13.1 升级机制

```typescript
interface HumanEscalation {
  // 升级触发
  triggers: {
    // 失败次数过多
    maxFailures: number;
    
    // 时间过长
    maxDuration: number;
    
    // 风险过高
    highRisk: boolean;
    
    // 用户明确要求
    userRequested: boolean;
    
    // 系统判断
    systemJudgment: 'uncertain' | 'high_stakes';
  };
  
  // 升级方式
  escalation: {
    // 暂停等待
    pauseAndWait: {
      timeout: number;
      userNotification: boolean;
    };
    
    // 通知用户
    notify: {
      message: string;
      options: string[];
      requireResponse: boolean;
    };
    
    // 转移给人工
    transfer: {
      humanAgent: string;
      context: Context;
      priority: Priority;
    };
  };
}
```

### 13.2 渐进式人工介入

```typescript
interface ProgressiveHumanIntervention {
  levels: {
    // Level 1：自动通知
    L1_AUTO_NOTIFY: {
      action: 'log_and_continue';
      notifyUser: boolean;
    };
    
    // Level 2：询问用户
    L2_ASK_USER: {
      action: 'pause_and_ask';
      question: string;
      options: string[];
    };
    
    // Level 3：用户接管
    L3_USER_TAKEOVER: {
      action: 'pause_and_transfer';
      stateSaved: boolean;
    };
    
    // Level 4：人工专家
    L4_EXPERT_HUMAN: {
      action: 'escalate_to_human';
      expertType: string;
    };
  };
  
  // 升级条件
  escalationLogic: (situation: Situation) => InterventionLevel;
}
```

---

## 十四、监控告警

### 14.1 失败监控

```typescript
interface FailureMonitoring {
  // 监控指标
  metrics: {
    failureRate: number;            // 失败率
    degradationEvents: number;      // 降级事件数
    fallbackUsage: number;          // 兜底使用次数
    recoveryTime: number;            // 恢复时间
    cascadingFailures: number;      // 级联失败
  };
  
  // 实时告警
  alerts: {
    highFailureRate: AlertConfig;
    degradationActive: AlertConfig;
    longRecoveryTime: AlertConfig;
    patternDetected: AlertConfig;
  };
}
```

### 14.2 降级仪表板

```typescript
interface DegradationDashboard {
  // 当前状态
  currentStatus: {
    level: DegradationLevel;
    activeDegradations: ActiveDegradation[];
    affectedUsers: number;
    uptime: number;
  };
  
  // 历史
  history: {
    degradationEvents: DegradationEvent[];
    recoveryEvents: RecoveryEvent[];
    fallbackUsage: FallbackUsageStats[];
  };
  
  // 趋势
  trends: {
    failureRateTrend: TimeSeries;
    degradationFrequency: TimeSeries;
    recoveryTimeTrend: TimeSeries;
  };
}
```

---

## 十五、与V2其他文档的协作

### 15.1 与V2_09任务执行的协作

```typescript
interface TaskExecutionResilience {
  // V2_32提供兜底降级机制
  fallbackDegradation: V2_32.FallbackDegradationEngine;
  
  // V2_09任务执行使用这些机制
  usage: {
    // LLM调用失败时
    llmFailure: 'V2_32.ModelFallback';
    
    // 工具失败时
    toolFailure: 'V2_32.ToolFallback';
    
    // 超时时
    timeout: 'V2_32.TimeoutHandling';
  };
}
```

### 15.2 与V2_15模型管理的协作

```typescript
interface ModelManagementResilience {
  // V2_32提供模型路由的降级
  modelDegradation: V2_32.ModelDegradation;
  
  // V2_15模型管理使用
  usage: {
    // 模型选择时考虑降级
    modelSelection: 'V2_15.selectWithDegradation';
    
    // 路由失败时
    routingFailure: 'V2_32.RoutingFallback';
  };
}
```

### 15.3 与V2_26自我监督的协作

```typescript
interface SelfSupervisionResilience {
  // V2_32提供异常处理
  exceptionHandling: V2_32.ExceptionHandling;
  
  // V2_26自我监督使用
  usage: {
    // 系统异常检测
    anomalyDetection: 'V2_26.AnomalyDetection';
    
    // 异常处理
    handling: 'V2_32.handleException';
    
    // 自我恢复
    selfRecovery: 'V2_32.SelfRecovery';
  };
}
```

### 15.4 与V2_27运维工程的协作

```typescript
interface OpsEngineeringResilience {
  // V2_32提供生产环境兜底
  productionResilience: V2_32.ProductionResilience;
  
  // V2_27运维工程使用
  usage: {
    // 故障注入测试
    chaosTesting: 'V2_27.ChaosEngineering';
    
    // 回滚策略
    rollback: 'V2_27.Rollback';
    
    // A/B测试中的降级评估
    degradationEvaluation: 'V2_32.DegradationEvaluation';
  };
}
```

### 15.5 与V2_28可观测性的协作

```typescript
interface ObservabilityResilience {
  // V2_32的可观测性补充
  resilienceObservability: V2_32.ResilienceMetrics;
  
  // V2_28整合
  integration: {
    // 失败和降级事件的可观测
    eventObservability: 'V2_28.EventObservability';
    
    // 恢复过程的可观测
    recoveryObservability: 'V2_28.RecoveryObservability';
  };
}
```

---

## 十六、与其他文档的具体交叉引用

### 16.1 V2_05 输入理解 ↔ V2_32

V2_05 输入理解使用：
- 输入验证失败 → V2_32 输入兜底
- 多模态融合失败 → V2_32 多模态兜底

### 16.2 V2_06 多维思考 ↔ V2_32

V2_06 多维思考使用：
- 推理失败 → V2_32 推理兜底
- 推理超时 → V2_32 超时兜底

### 16.3 V2_08 信息检索 ↔ V2_32

V2_08 信息检索使用：
- 检索失败 → V2_32 检索兜底
- 网络失败 → V2_32 网络兜底

### 16.4 V2_09 任务执行 ↔ V2_32

V2_09 任务执行使用：
- 任务失败 → V2_32 任务兜底
- Computer Use失败 → V2_32 Computer Use兜底

### 16.5 V2_15 模型管理 ↔ V2_32

V2_15 模型管理使用：
- 模型路由失败 → V2_32 模型兜底
- 限流 → V2_32 限流处理

### 16.6 V2_17 交互范式 ↔ V2_32

V2_17 交互范式使用：
- 连接中断 → V2_32 重连兜底
- 流中断 → V2_32 流兜底

### 16.7 V2_21 安全工程 ↔ V2_32

V2_21 安全工程使用：
- 危险操作失败 → V2_32 安全兜底
- 检测失败 → V2_32 安全默认

### 16.8 V2_22 成本效率 ↔ V2_32

V2_22 成本效率使用：
- 预算耗尽 → V2_32 成本兜底
- 路由失败 → V2_32 成本兜底

### 16.9 V2_26 自我监督 ↔ V2_32

V2_26 自我监督使用：
- 异常 → V2_32 异常处理
- 死锁 → V2_32 死锁恢复

---

## 十七、关键工程化指标

```typescript
interface ResilienceMetrics {
  // 可用性
  availability: {
    uptime: number;                // 运行时间百分比
    mtbf: number;                  // 平均故障间隔时间
    mttr: number;                  // 平均恢复时间
  };
  
  // 降级
  degradation: {
    degradationFrequency: number;  // 降级频率
    avgDegradationDuration: number;
    userImpactDuringDegradation: number;
  };
  
  // 兜底
  fallback: {
    fallbackUsageRate: number;    // 兜底使用率
    fallbackSuccessRate: number;  // 兜底成功率
  };
  
  // 用户影响
  userImpact: {
    affectedRequests: number;
    successfulDespiteFailures: number;  // 失败中成功的请求
    userSatisfactionDuringIssues: number;
  };
}
```

---

## 十八、与其他V2元能力的关系

V2_32是V2的**第七个系统元能力**，与V2_23-V2_28并列：

```
V2_23 元认知     - 知道自己
V2_24 学习系统   - 学习
V2_25 能力习得   - 成长
V2_26 自我监督   - 监督自己
V2_27 运维工程   - 运营自己
V2_28 可观测性   - 透明
V2_32 兜底降级   - 弹性  ⭐ 新增
```

V2_32提供**弹性能力**，让系统在面对各种失败时仍能工作。

---

## 十九、总结

V2_32兜底与降级工程化是系统**工业级弹性的核心保障**。

**关键特征**：
1. **失败模式系统分析**：FMEA
2. **多层弹性设计**：重试/熔断/舱壁/超时/限流/背压
3. **降级策略矩阵**：分级降级
4. **兜底链**：多级兜底
5. **人工兜底**：最终保障
6. **可观测**：完整监控

**核心价值**：
- 工业级可靠性
- 用户体验保障
- 系统韧性
- 故障可控
- 优雅失败

> 这完成了V2的**所有核心能力覆盖**，包括兜底降级这一关键的工程化能力。

---

## 二十、异常信息的丰富与可观测 ⭐ V2.1新增

V2_32扩展为**异常信息完全可观测**，与V2_28深度集成：

### 20.1 异常上下文采集

```typescript
interface ExceptionContextCapture {
  // 自动上下文
  autoContext: {
    requestId: string;                // 请求ID
    traceId: string;                  // 追踪ID
    userId: string;                   // 用户
    taskId: string;                   // 任务
    agentId: string;                  // 智能体
    sessionId: string;                // 会话
    timestamp: Date;
  };
  
  // 状态快照
  stateSnapshot: {
    taskState: TaskState;             // 任务状态
    agentState: AgentState;           // 智能体状态
    contextState: ContextState;        // 上下文状态
    memoryState: MemoryState;         // 记忆状态
  };
  
  // 输入数据
  inputData: {
    userInput: any;
    intermediateResults: any[];
    parameters: Record<string, any>;
  };
  
  // 环境信息
  environment: {
    modelUsed: string;                // 使用的模型
    toolsUsed: string[];              // 使用的工具
    resourcesUsed: ResourceUsage;     // 资源使用
    duration: number;                 // 已运行时长
  };
  
  // 异常本身
  exception: {
    type: string;                     // 异常类型
    message: string;                  // 异常消息
    stack?: string;                   // 堆栈
    code?: string;                    // 错误码
    inner?: Exception;                // 内部异常
  };
}
```

### 20.2 兜底决策的异常信息

```typescript
interface FallbackDecisionExceptionInfo {
  // 决策记录
  decision: {
    chosenStrategy: FallbackStrategy;
    decisionReason: string;
    alternatives: FallbackStrategy[];
    skippedReason?: string;
  };
  
  // 兜底链状态
  fallbackChain: {
    attempted: FallbackAttempt[];
    succeeded?: FallbackAttempt;
    failed: FallbackAttempt[];
    totalTime: number;
  };
  
  // 降级状态
  degradation: {
    currentLevel: DegradationLevel;
    triggeredBy: string;
    estimatedDuration?: number;
    recoveryCondition?: string;
  };
  
  // 与V2_28集成
  observability: {
    logId: string;
    metricsEmitted: string[];
    tracesRecorded: string[];
  };
}
```

### 20.3 异常的兜底决策可观测

```typescript
interface FallbackExceptionObservability {
  // 兜底触发可观测
  triggerObservability: {
    failureDetected: V2_28.EventLog;
    circuitBreakerTriggered: V2_28.Metrics;
    fallbackExecuted: V2_28.Trace;
  };
  
  // 兜底执行可观测
  executionObservability: {
    strategyExecuted: V2_28.Trace;
    resultQuality: V2_28.Metrics;
    userImpact: V2_28.Metrics;
  };
  
  // 恢复可观测
  recoveryObservability: {
    conditionImproved: V2_28.EventLog;
    recoveryExecuted: V2_28.Trace;
    normalStateRestored: V2_28.EventLog;
  };
}
```

### 20.4 异常分类与编码

```typescript
interface ExceptionClassification {
  // 按层
  byLayer: {
    llm: 'LLM_TIMEOUT' | 'LLM_RATE_LIMIT' | 'LLM_ERROR';
    tool: 'TOOL_UNAVAILABLE' | 'TOOL_TIMEOUT' | 'TOOL_ERROR';
    data: 'DB_UNAVAILABLE' | 'CACHE_MISS' | 'DATA_CORRUPT';
    network: 'NETWORK_TIMEOUT' | 'DNS_ERROR' | 'TLS_ERROR';
    resource: 'CPU_EXHAUSTED' | 'MEMORY_EXHAUSTED' | 'GPU_UNAVAILABLE' | 'QUOTA_EXHAUSTED';
    reasoning: 'REASONING_TIMEOUT' | 'REASONING_LOOP' | 'REASONING_LOW_CONFIDENCE';
    agent: 'AGENT_STUCK' | 'AGENT_CRASH' | 'AGENT_CONFLICT';
    interaction: 'CONNECTION_LOST' | 'STREAM_BROKEN' | 'USER_ABANDONED';
  };
  
  // 按严重性
  bySeverity: {
    critical: 'P0';                   // 立即处理
    high: 'P1';                       // 1小时内
    medium: 'P2';                     // 4小时内
    low: 'P3';                        // 24小时内
    info: 'P4';                       // 仅记录
  };
  
  // 按可恢复性
  byRecoverability: {
    auto: '可自动恢复';                // 重试/降级/兜底
    manual: '需人工介入';              // 升级
    terminal: '不可恢复';              // 失败
  };
}
```

### 20.5 异常的关联分析

```typescript
interface ExceptionCorrelation {
  // 时间关联
  temporal: {
    burstDetection: boolean;          // 突发检测
    periodicPattern: boolean;          // 周期模式
  };
  
  // 因果关联
  causal: {
    rootCauseAnalysis: boolean;        // 根因分析
    cascadeDetection: boolean;         // 级联检测
  };
  
  // 模式关联
  pattern: {
    knownPatternMatch: boolean;        // 已知模式匹配
    anomalyPattern: boolean;           // 异常模式
  };
}
```

### 20.6 与V2_28的完整集成

V2_32的所有异常处理都通过V2_28可观测：

```typescript
interface V32V28Integration {
  // 异常触发时
  onExceptionTrigger: {
    log: 'V2_28.StructuredLog';
    metric: 'V2_28.Counter';
    trace: 'V2_28.Span';
    alert: 'V2_28.Alert';
  };
  
  // 兜底执行时
  onFallbackExecute: {
    log: 'V2_28.StructuredLog';
    metric: 'V2_28.Histogram';
    trace: 'V2_28.Span';
  };
  
  // 降级时
  onDegradation: {
    log: 'V2_28.StructuredLog';
    metric: 'V2_28.Gauge';
    alert: 'V2_28.Alert';
    dashboard: 'V2_28.Dashboard';
  };
  
  // 恢复时
  onRecovery: {
    log: 'V2_28.StructuredLog';
    metric: 'V2_28.Counter';
    dashboard: 'V2_28.Dashboard';
  };
}
```

### 20.7 异常信息可观测的核心价值

- **根因分析**：完整上下文支撑快速根因分析
- **模式识别**：异常聚合支持模式识别
- **预防预测**：历史异常支持预测
- **快速恢复**：清晰上下文支持快速恢复
- **学习进化**：异常成为学习素材

---

## 二十一、与其他系统能力的工程化协同

V2_32与所有系统元能力形成完整的工程化体系：

| 系统能力 | 协同机制 |
|---------|---------|
| V2_23 元认知 | 通过异常信息完善自知 |
| V2_24 学习系统 | 异常成为学习素材 |
| V2_25 能力习得 | 异常驱动能力进化 |
| V2_26 自我监督 | 异常触发监督响应 |
| V2_27 运维工程 | 异常触发运维响应 |
| V2_28 可观测性 | 异常完全可观测 |
