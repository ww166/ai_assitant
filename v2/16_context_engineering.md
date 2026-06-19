# 16 · 上下文工程（Context Engineering）

> 支撑层6：上下文的智能组装、压缩、检索与窗口管理。

---

## 一、定位

V2_16是支撑层的最后一项。专注于**如何最优地构建LLM输入**的工程实践。

V2区分了：
- **记忆与知识**（V2_13）：存储和检索信息
- **上下文工程**（V2_16）：如何将检索的信息组装成LLM输入

---

## 二、为什么上下文工程至关重要

**根本观察**：LLM的输出质量与输入的上下文质量直接相关。

- 上下文太短：信息不足
- 上下文太长：信息淹没（Lost in the Middle）
- 上下文结构差：关键信息被忽视
- 上下文冗余：浪费窗口

---

## 三、上下文组装

### 3.1 组装流程

```
上下文请求
   │
   ▼
┌─────────────────┐
│ 1. 必需内容      │  系统提示、当前任务
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 工作记忆      │  当前状态、变量
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 相关检索      │  检索相关情景/语义/程序
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 优先级排序    │  按重要性排序
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 智能压缩      │  减少冗余、保留关键
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 格式化        │  结构化、清晰
└────────┬────────┘
         ▼
┌─────────────────┐
│ 7. 注入LLM       │  注入到模型
└─────────────────┘
```

### 3.2 上下文组装器

```typescript
interface ContextAssembler {
  // 组装上下文
  assemble(request: ContextRequest): AssembledContext;
  
  // 必需内容
  essential: {
    systemPrompt: string;
    userMessage: string;
    taskDescription: string;
  };
  
  // 可选内容
  optional: {
    workingMemory: WorkingMemory;
    episodicMemories: EpisodicMemory[];
    semanticKnowledge: SemanticKnowledge;
    proceduralKnowledge: ProceduralKnowledge;
    retrievedDocuments: RetrievedDocument[];
  };
  
  // 组装策略
  strategy: {
    ordering: 'recency-first' | 'importance-first' | 'relevance-first' | 'critical-edges';
    budget: TokenBudget;
    format: 'markdown' | 'structured' | 'plain';
  };
}
```

---

## 四、上下文压缩

### 4.1 压缩技术

```typescript
interface ContextCompression {
  // 摘要压缩
  summarization: {
    method: 'extractive' | 'abstractive' | 'hybrid';
    targetRatio: number;          // 压缩比
    preserveKey: boolean;
  };
  
  // 抽取压缩
  extraction: {
    extractFacts: boolean;
    extractDecisions: boolean;
    extractActions: boolean;
  };
  
  // 引用压缩
  reference: {
    replaceFullText: boolean;
    lazyExpand: boolean;
  };
  
  // 滑动窗口
  slidingWindow: {
    windowSize: number;
    keepRecent: boolean;
    keepImportant: boolean;
  };
  
  // 分层压缩
  hierarchical: {
    levels: number;
    topLevelSummary: boolean;
  };
}
```

### 4.2 Lost in the Middle处理

```typescript
interface LostInMiddleHandling {
  // 关键信息放两端
  criticalAtEdges: boolean;
  
  // 中部放较不重要内容
  middleForLessImportant: boolean;
  
  // 结构化突出
  structuredEmphasis: {
    headers: boolean;
    bullets: boolean;
    emphasis: boolean;
  };
}
```

---

## 五、上下文检索增强

### 5.1 RAG集成

```typescript
interface RAGContextIntegration {
  // 检索后注入
  retrieve: {
    query: Query;
    topK: number;
    threshold: number;
  };
  
  // 注入策略
  injection: {
    position: 'before-task' | 'after-system' | 'inline';
    format: Format;
    citations: boolean;
  };
  
  // 质量过滤
  qualityFilter: {
    minRelevance: number;
    minCredibility: number;
  };
}
```

### 5.2 Late Chunking & Contextual Retrieval

```typescript
interface LateChunking {
  // 嵌入后再分块
  embedThenChunk: boolean;
  
  // 上下文保留
  contextPreserved: boolean;
  
  // Anthropic 2024 Contextual Retrieval
  contextualRetrieval: {
    enabled: boolean;
    contextPrompt: string;
  };
}
```

---

## 六、上下文窗口管理

### 6.1 窗口管理

```typescript
interface ContextWindowManagement {
  // 当前窗口
  current: {
    used: number;
    total: number;
    remaining: number;
  };
  
  // 窗口策略
  strategy: {
    overflowHandling: 'truncate' | 'compress' | 'split' | 'reject';
    truncationStrategy: 'head' | 'tail' | 'middle' | 'smart';
  };
  
  // 分块处理
  chunking: {
    enabled: boolean;
    chunkSize: number;
    overlap: number;
    processingStrategy: 'sequential' | 'parallel' | 'map-reduce';
  };
}
```

### 6.2 智能分配

```typescript
interface TokenBudgetAllocation {
  // 预算分配
  allocation: {
    systemPrompt: number;
    userMessage: number;
    retrievedContext: number;
    workingMemory: number;
    conversationHistory: number;
    reserveForResponse: number;
  };
  
  // 动态调整
  dynamicAdjustment: {
    enabled: boolean;
    basedOnTaskComplexity: boolean;
  };
}
```

---

## 七、上下文隔离

```typescript
interface ContextIsolation {
  // 智能体间隔离
  agentIsolation: {
    enabled: boolean;
    sharedContext: SharedContext;
  };
  
  // 用户间隔离
  userIsolation: boolean;
  
  // 任务间隔离
  taskIsolation: boolean;
  
  // 显式共享
  explicitSharing: {
    enabled: boolean;
    approvalRequired: boolean;
  };
}
```

---

## 八、上下文工程的效果评估

```typescript
interface ContextEngineeringEvaluation {
  // 任务完成质量
  taskCompletion: {
    successRate: number;
    qualityScore: number;
  };
  
  // 上下文利用
  utilization: {
    relevanceScore: number;
    lostInMiddleRate: number;
  };
  
  // 效率
  efficiency: {
    tokenEfficiency: number;
    compressionRatio: number;
  };
}
```

---

## 九、与其他能力的关系

### 9.1 上游

```
V2_16 上下文工程 依赖：
├─ V2_13 记忆与知识（信息源）
├─ V2_15 模型管理（窗口限制）
└─ V2_06 多维思考（任务理解）
```

### 9.2 下游

```
V2_16 上下文工程 为以下能力服务：
├─ V2_06 多维思考（推理上下文）
├─ V2_07 需求识别（识别上下文）
└─ V2_09 任务执行（执行上下文）
```

---

## 十、与V1的关系

V1中：
- V1_08_memory_context 部分 → V2_16
- V1_07_cognition_layer 部分 → V2_16

V2明确将"记忆"（V2_13）与"上下文工程"（V2_16）分离：
- 记忆关注"存储什么"
- 上下文工程关注"如何组装"

---

## 十一、总结

V2_16是支撑层的最后一环，将记忆信息转化为最优的LLM输入。

**关键特征**：
1. **智能组装**：基于任务的上下文组装
2. **有效压缩**：减少冗余，保留关键
3. **窗口管理**：智能处理超长上下文
4. **Lost in Middle处理**：关键信息放两端
5. **隔离**：智能体间、用户间、任务间

**核心价值**：
- 突破LLM上下文窗口限制
- 提升LLM输出质量
- 优化token使用

---

> 下一篇：[17_interaction_paradigms.md](./17_interaction_paradigms.md) - 交互能力1：交互范式
