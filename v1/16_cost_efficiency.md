# 16 · 成本与效率（Cost & Efficiency）

> 智能的成本管理：模型路由、缓存、预算控制、性能优化。

---

## 一、设计动机

### 1.1 为什么成本管理至关重要

**根本观察**：
- LLM调用成本是真实成本
- 大规模使用成本可能爆炸
- 用户对成本敏感
- 资源是有限的

### 1.2 AI系统特有的成本挑战

**挑战1：调用成本**
- LLM API按token计费
- 复杂任务大量调用
- 长上下文成本高

**挑战2：模型成本差异**
- 不同模型成本差异大
- 不是所有任务都需要最强模型
- 但需要平衡质量

**挑战3：隐藏成本**
- 重试成本
- 失败成本
- 调试成本

**挑战4：机会成本**
- 资源用于A就不能用于B
- 时间成本
- 用户等待成本

### 1.3 设计目标

- **智能路由**：根据任务选择模型
- **有效缓存**：最大化缓存利用
- **预算控制**：防止成本爆炸
- **性能优化**：提升单位成本产出
- **透明计费**：成本对用户透明

---

## 二、成本模型

### 2.1 成本来源

**A. LLM调用成本**
- 输入token成本
- 输出token成本
- 缓存token成本（如果有）

**B. 工具调用成本**
- API调用费用
- 计算资源费用
- 第三方服务费用

**C. 基础设施成本**
- 计算资源（CPU/GPU）
- 存储
- 网络
- 数据库

**D. 人力成本**
- 运营
- 维护
- 监控

### 2.2 成本结构

```typescript
interface CostModel {
  // 固定成本
  fixed: {
    infrastructure: number;
    maintenance: number;
  };
  
  // 变动成本
  variable: {
    llmCalls: number;
    toolCalls: number;
    storage: number;
    network: number;
  };
  
  // 单位成本
  unitCosts: {
    perLlmCall: number;
    perToken: number;
    perToolCall: number;
    perTask: number;
  };
}
```

### 2.3 成本核算

```typescript
interface CostRecord {
  id: string;
  timestamp: Date;
  
  // 关联
  taskId?: string;
  agentId?: string;
  userId?: string;
  
  // 类型
  type: 'llm' | 'tool' | 'storage' | 'compute' | 'network';
  
  // 数量
  quantity: number;
  unit: string;
  
  // 成本
  unitCost: number;
  totalCost: number;
  
  // 元数据
  modelId?: string;
  toolId?: string;
  duration?: number;
}
```

---

## 三、模型路由（Model Routing）

### 3.1 为什么需要模型路由

**根本原因**：
- 不同模型能力差异大
- 不同模型成本差异大
- 不是所有任务都需要最强模型
- 智能路由可大幅降低成本

### 3.2 模型能力矩阵

```typescript
interface ModelCapability {
  modelId: string;
  
  // 能力维度
  capabilities: {
    reasoning: number;         // 推理能力 0-10
    coding: number;            // 代码能力 0-10
    creativity: number;        // 创造性 0-10
    knowledge: number;         // 知识深度 0-10
    instructionFollowing: number;  // 指令遵循 0-10
    multilingual: number;      // 多语言 0-10
  };
  
  // 性能
  maxContext: number;
  avgLatency: number;
  
  // 成本
  costPerInputToken: number;
  costPerOutputToken: number;
}
```

### 3.3 路由策略

**A. 任务复杂度路由**
- 简单任务 → 小模型
- 中等任务 → 中模型
- 复杂任务 → 大模型

**B. 关键性路由**
- 低风险 → 小模型
- 中风险 → 中模型
- 高风险 → 大模型

**C. 预算路由**
- 预算充足 → 高质量模型
- 预算紧张 → 经济模型

**D. 性能路由**
- 需要快速响应 → 快速模型
- 需要深度推理 → 推理模型

**E. 混合路由**
- 综合考虑多个因素

### 3.4 路由决策流程

```
任务请求
   │
   ▼
┌─────────────────┐
│ 1. 任务分析      │  类型、复杂度、关键性
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 能力需求      │  所需能力
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 约束识别      │  时间、成本、质量约束
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 候选筛选      │  满足最低要求的模型
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 多准则评估    │  综合评分
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 选择最优      │  性价比最优
└────────┬────────┘
         ▼
模型选择
```

### 3.5 自适应路由

- 监控模型表现
- 动态调整阈值
- A/B测试不同路由
- 基于反馈优化

---

## 四、缓存策略（Caching）

### 4.1 缓存的必要性

**根本原因**：
- LLM调用昂贵
- 重复请求常见
- 缓存可大幅降低成本

### 4.2 缓存层次

**A. 提示词缓存（Prompt Cache）**
- 缓存系统提示词
- 缓存长上下文前缀
- 多数LLM支持

**B. 响应缓存（Response Cache）**
- 缓存完整响应
- 适合重复请求
- 注意时效性

**C. 部分缓存（Partial Cache）**
- 缓存中间结果
- 适合可分解任务
- 缓存键设计

**D. 嵌入缓存（Embedding Cache）**
- 缓存向量
- 适合检索
- 高频复用

### 4.3 缓存策略

**A. 完全匹配**
- 精确匹配输入
- 高确定性
- 低命中率

**B. 语义匹配**
- 语义相似匹配
- 中等确定性
- 中等命中率

**C. 部分匹配**
- 部分输入匹配
- 低确定性
- 高命中率

### 4.4 缓存键设计

```typescript
interface CacheKey {
  // 提示词相关
  systemPromptHash: string;
  userPromptHash: string;
  
  // 模型相关
  modelId: string;
  parametersHash: string;
  
  // 上下文相关
  contextHash?: string;
  
  // 用户相关
  userId?: string;
}
```

### 4.5 缓存失效

**A. TTL失效**
- 过期自动失效
- 简单但可能不一致

**B. 主动失效**
- 数据更新时失效
- 更准确但复杂

**C. 写穿（Write-Through）**
- 写入时同时更新缓存
- 数据一致

**D. 写回（Write-Back）**
- 延迟写入缓存
- 高性能

### 4.6 缓存度量

- 命中率
- 命中性能提升
- 缓存成本
- 缓存ROI

---

## 五、预算控制（Budget Control）

### 5.1 预算层次

```
全局预算
  ↓
用户预算
  ↓
会话预算
  ↓
任务预算
  ↓
子任务预算
```

### 5.2 预算模型

```typescript
interface Budget {
  id: string;
  level: 'global' | 'user' | 'session' | 'task' | 'subtask';
  owner: string;
  
  // 限额
  total: number;
  used: number;
  remaining: number;
  
  // 时间
  period: 'hour' | 'day' | 'week' | 'month' | 'custom';
  startTime: Date;
  endTime?: Date;
  
  // 策略
  onExceeded: 'stop' | 'downgrade' | 'notify' | 'ask_user';
  
  // 阈值
  warningThreshold: number;     // 警告阈值（如80%）
}
```

### 5.3 预算控制策略

**A. 硬停止**
- 超预算立即停止
- 严格但可能不友好

**B. 软降级**
- 超预算降级到低配模型
- 用户体验好

**C. 警告+继续**
- 超预算警告但继续
- 用户知情同意

**D. 请求许可**
- 超预算请求用户许可
- 用户控制

### 5.4 预算预警

- **预警阈值**：80%、95%、100%
- **多渠道通知**：UI、邮件、消息
- **智能建议**：如何降低消耗

### 5.5 预算报告

- 实时使用情况
- 趋势分析
- 异常告警
- 优化建议

---

## 六、性能优化（Performance Optimization）

### 6.1 性能维度

**A. 延迟（Latency）**
- 响应时间
- 端到端时间
- 首token时间

**B. 吞吐（Throughput）**
- 单位时间处理任务数
- 并发能力

**C. 资源利用（Utilization）**
- CPU利用率
- 内存使用
- 网络带宽

### 6.2 延迟优化

**A. 流式响应（Streaming）**
- 边生成边返回
- 减少感知延迟
- 提升用户体验

**B. 并行执行**
- 独立任务并行
- 多模型并行
- 多工具并行

**C. 预加载**
- 预加载常用数据
- 预加载常用模型
- 预热缓存

**D. 智能预测**
- 预测用户下一步
- 提前准备
- 主动服务

### 6.3 吞吐优化

**A. 批处理**
- 合并多个请求
- 减少调用次数
- 注意延迟

**B. 池化**
- 智能体池
- 连接池
- 资源池

**C. 异步化**
- 异步I/O
- 异步任务
- 事件驱动

**D. 横向扩展**
- 多实例
- 负载均衡
- 自动伸缩

### 6.4 资源优化

**A. 内存优化**
- 减少上下文冗余
- 智能压缩
- 及时释放

**B. 计算优化**
- 模型量化
- 推理加速
- 缓存复用

**C. 网络优化**
- 连接复用
- 数据压缩
- CDN加速

---

## 七、Token优化

### 7.1 Token消耗分析

**A. 提示词Token**
- 系统提示
- 用户输入
- 上下文

**B. 响应Token**
- 模型输出
- 思考过程（CoT）

**C. 工具Token**
- 工具调用描述
- 工具调用结果

### 7.2 Token优化策略

**A. 提示词优化**
- 精简系统提示
- 精简用户输入
- 精简上下文

**B. 上下文优化**
- 智能压缩
- 相关性筛选
- 摘要代替原文

**C. 输出优化**
- 控制最大长度
- 引导简洁输出
- 避免冗余生成

**D. 模型选择**
- 简单任务用小模型
- 减少不必要的复杂模型使用

### 7.3 Token度量

```typescript
interface TokenUsage {
  // 输入
  inputTokens: number;
  inputCost: number;
  
  // 输出
  outputTokens: number;
  outputCost: number;
  
  // 缓存
  cachedTokens: number;
  cacheSavings: number;
  
  // 总计
  totalTokens: number;
  totalCost: number;
}
```

---

## 八、智能调度优化

### 8.1 调度优化目标

- 最小化总成本
- 满足时间约束
- 保证质量底线
- 平衡负载

### 8.2 多目标优化

```typescript
interface OptimizationObjectives {
  // 最小化
  cost: 'minimize';
  latency: 'minimize';
  
  // 满足约束
  quality: number;             // 不低于
  deadline: Date;               // 不晚于
  
  // 加权
  weights: {
    cost: number;
    latency: number;
    quality: number;
  };
}
```

### 8.3 调度优化算法

- **贪心算法**：每步最优
- **动态规划**：全局最优
- **遗传算法**：复杂场景
- **强化学习**：学习最优策略

---

## 九、成本的可观测性

### 9.1 关键指标

```typescript
interface CostMetrics {
  // 总成本
  totalCost: number;
  
  // 分类成本
  llmCost: number;
  toolCost: number;
  infrastructureCost: number;
  
  // 单位成本
  costPerTask: number;
  costPerToken: number;
  costPerUser: number;
  
  // 预算使用
  budgetUsed: number;
  budgetRemaining: number;
  utilizationRate: number;
  
  // 效率
  cacheHitRate: number;
  modelRoutingEfficiency: number;
  tokenEfficiency: number;
  
  // 趋势
  costTrend: TimeSeries;
  
  // 异常
  costAnomalies: Anomaly[];
}
```

### 9.2 成本仪表板

- 实时成本
- 预算使用
- 效率指标
- 趋势分析
- 异常告警

### 9.3 成本归因

**归因维度**：
- 用户
- 任务类型
- 智能体
- 模型
- 工具
- 时间

**归因分析**：
- 谁消耗最多
- 哪些任务昂贵
- 哪些模型昂贵
- 何时成本高峰

---

## 十、成本优化策略

### 10.1 系统层面

**A. 智能路由**
- 任务-模型匹配
- 减少不必要的强力模型

**B. 缓存利用**
- 提高缓存命中率
- 减少重复计算

**C. 批处理**
- 合并请求
- 减少API调用

**D. 资源回收**
- 释放闲置资源
- 共享资源

### 10.2 应用层面

**A. 提示词优化**
- 精简提示词
- 减少冗余

**B. 上下文优化**
- 智能压缩
- 选择性注入

**C. 流程优化**
- 简化流程
- 减少步骤

**D. 用户引导**
- 教育用户
- 鼓励简洁输入

### 10.3 用户层面

**A. 自助优化**
- 用户可设置预算
- 用户可选择模型
- 用户可控制消耗

**B. 透明计费**
- 实时显示消耗
- 预估算成本
- 事后明细

---

## 十一、成本与质量的平衡

### 11.1 平衡原则

- 质量是底线
- 在保证质量下优化成本
- 不为了省成本牺牲质量

### 11.2 质量保护

- 设置质量底线
- 质量不达标时升级模型
- 用户可指定质量要求

### 11.3 成本敏感用户

- 不同用户不同预算
- 用户选择优先级
- 提供多种选择

---

## 十二、成本优化案例

### 12.1 案例1：智能客服

**优化前**：
- 所有查询用GPT-4
- 平均每查询 $0.10

**优化后**：
- 简单查询用小模型
- 复杂查询升级到大模型
- 缓存常见问题
- 平均每查询 $0.02
- **节省80%**

### 12.2 案例2：文档处理

**优化前**：
- 处理100页文档
- 多次调用大模型
- 成本 $5

**优化后**：
- 分块处理
- 智能合并
- 缓存嵌入
- 成本 $1
- **节省80%**

### 12.3 案例3：代码生成

**优化前**：
- 每次生成都调用最强模型
- 平均每次 $0.20

**优化后**：
- 简单代码用小模型
- 复杂代码用大模型
- 模板化生成
- 平均每次 $0.05
- **节省75%**

---

## 十三、未来优化方向

### 13.1 AI辅助优化

- 用AI优化AI的成本
- 自动识别优化机会
- 持续优化策略

### 13.2 自适应系统

- 根据负载自动调整
- 自动伸缩
- 自动降级

### 13.3 新模型利用

- 利用新模型优势
- 多模型协同
- 模型蒸馏

---

## 十四、总结

成本与效率管理是AI助手系统的"经济大脑"，通过智能路由、有效缓存、严格预算、性能优化，确保系统在经济可持续的前提下提供高质量服务。

**关键特征**：
1. **智能路由**：任务-模型最优匹配
2. **多层缓存**：最大化缓存利用
3. **严格预算**：防止成本爆炸
4. **性能优化**：提升单位成本产出
5. **透明计费**：成本对用户透明

**核心价值**：
- 降低运营成本
- 提升性价比
- 可持续运营
- 用户可负担
- 经济可行

---

> 下一篇：[17_learning_system.md](./17_learning_system.md) · 学习系统详细设计
