# 08 · 信息检索（Information Retrieval）

> 核心能力之四：从各种来源获取任务所需的信息。

---

## 一、能力定位

### 1.1 在二维矩阵中的位置

```
任务生命周期能力 → 信息检索 → V2_08 信息检索
```

**核心问题**：系统如何从各种来源（外部世界、记忆、知识库、用户）高效获取所需信息？

### 1.2 能力边界

**包含**：
- 外部检索（搜索引擎、API、数据库）
- 内部检索（记忆、知识库、向量库）
- 知识图谱检索
- 多源融合检索
- 检索增强生成（RAG）
- 检索质量评估

**不包括**：
- 输入理解（V2_05）
- 思考推理（V2_06）
- 模型本身的训练知识（V2_15）
- 工具调用（V2_09的一部分，V2_14工具生态）

### 1.3 子能力清单

```
V2_08 信息检索
├─ 外部检索
│  ├─ 搜索引擎检索
│  ├─ API调用
│  ├─ 数据库查询
│  └─ 网页抓取
├─ 内部检索
│  ├─ 记忆检索
│  ├─ 知识库检索
│  ├─ 向量检索
│  └─ 知识图谱检索
├─ 混合检索
│  ├─ 关键词+向量
│  ├─ 多模态检索
│  └─ 跨源融合
├─ RAG（检索增强生成）
└─ 检索质量评估
```

---

## 二、检索架构

### 2.1 检索总流程

```
查询请求
   │
   ▼
┌─────────────────┐
│ 1. 查询理解      │  意图、扩展、改写
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 检索策略选择  │  选哪些源、用什么方法
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 多源并行检索  │  外部、内部、知识图谱
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 结果融合      │  去重、重排、综合
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 质量评估      │  相关性、新鲜度、可信度
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 反馈学习      │  基于效果优化
└────────┬────────┘
         ▼
检索结果
```

### 2.2 检索策略选择

```typescript
interface RetrievalStrategySelection {
  // 查询类型
  queryType: 'factual' | 'analytical' | 'exploratory' | 'real-time';
  
  // 信息新鲜度需求
  freshness: 'recent' | 'historical' | 'any';
  
  // 信息来源需求
  sourcePreference: 'authoritative' | 'diverse' | 'internal' | 'external';
  
  // 选择的策略
  strategy: {
    sources: Source[];
    methods: RetrievalMethod[];
    weights: Record<Source, number>;
  };
  
  // 选择理由
  rationale: string;
}
```

---

## 三、外部检索

### 3.1 搜索引擎检索

```typescript
interface WebSearchRetrieval {
  // 查询构建
  query: {
    text: string;
    expanded: string;          // 查询扩展
    rewritten: string;          // 查询重写
    filters: SearchFilter[];
  };
  
  // 搜索引擎选择
  engines: ('google' | 'bing' | 'duckduckgo' | 'brave')[];
  
  // 结果处理
  results: {
    raw: SearchResult[];
    processed: ProcessedResult[];
    ranked: RankedResult[];
  };
  
  // 质量优化
  optimization: {
    recencyBoost: boolean;
    authorityBoost: boolean;
    diversityInjection: boolean;
  };
}
```

### 3.2 API调用

```typescript
interface APIRetrieval {
  // API注册
  apis: APIRegistry;
  
  // 调用
  call: {
    endpoint: string;
    method: 'GET' | 'POST' | ...;
    params: any;
    headers: any;
  };
  
  // 结果处理
  result: {
    data: any;
    schema: Schema;
    validated: boolean;
  };
  
  // 错误处理
  errorHandling: {
    retry: RetryPolicy;
    fallback: FallbackAPI;
    degradation: DegradationStrategy;
  };
}
```

### 3.3 数据库查询

```typescript
interface DatabaseRetrieval {
  // 数据库类型
  type: 'sql' | 'nosql' | 'graph' | 'vector' | 'timeseries';
  
  // 查询
  query: Query;
  
  // 结果
  result: Result;
  
  // 优化
  optimization: {
    indexing: boolean;
    caching: boolean;
    batching: boolean;
  };
}
```

### 3.4 网页抓取

```typescript
interface WebScraping {
  // 目标
  target: {
    url: string;
    type: 'static' | 'dynamic' | 'spa';
  };
  
  // 抓取策略
  strategy: {
    method: 'http' | 'browser' | 'api';
    rendering: 'static' | 'rendered';
  };
  
  // 内容提取
  extraction: {
    structure: DocumentStructure;
    mainContent: string;
    metadata: Metadata;
  };
  
  // 合规
  compliance: {
    robots: RobotsTxt;
    rateLimit: RateLimit;
    userAgent: string;
  };
}
```

---

## 四、内部检索

### 4.1 记忆检索

```typescript
interface MemoryRetrieval {
  // 检索范围
  scope: {
    shortTerm: boolean;
    mediumTerm: boolean;
    longTerm: boolean;
  };
  
  // 检索方式
  methods: {
    semantic: boolean;          // 语义检索
    keyword: boolean;           // 关键词
    temporal: boolean;          // 时间
    importance: boolean;        // 重要性
  };
  
  // 结果
  results: {
    memories: Memory[];
    relevance: number[];
  };
}
```

### 4.2 知识库检索

```typescript
interface KnowledgeBaseRetrieval {
  // 知识库类型
  type: 'document' | 'faq' | 'manual' | 'wiki';
  
  // 检索
  search: {
    fullText: boolean;
    semantic: boolean;
    metadata: boolean;
  };
  
  // 结果
  results: KnowledgeChunk[];
}
```

### 4.3 向量检索

```typescript
interface VectorRetrieval {
  // 向量化
  embedding: {
    model: string;
    dimension: number;
  };
  
  // 索引
  index: {
    type: 'HNSW' | 'IVF' | 'Flat';
    parameters: IndexParameters;
  };
  
  // 检索
  search: {
    query: number[];
    topK: number;
    threshold: number;
    filters: MetadataFilter[];
  };
  
  // 后处理
  postProcessing: {
    reranking: RerankingMethod;
    deduplication: boolean;
    diversity: MMRConfig;
  };
}
```

### 4.4 知识图谱检索

```typescript
interface KnowledgeGraphRetrieval {
  // 图查询
  query: {
    type: 'pattern' | 'path' | 'subgraph' | 'semantic';
    pattern: QueryPattern;
  };
  
  // 检索
  search: {
    traversal: TraversalStrategy;
    depth: number;
    pruning: PruningStrategy;
  };
  
  // 结果
  results: {
    entities: Entity[];
    relations: Relation[];
    paths: Path[];
    subgraphs: Subgraph[];
  };
}
```

---

## 五、混合检索

### 5.1 混合检索策略

```typescript
interface HybridRetrieval {
  // 检索方法组合
  methods: ('keyword' | 'vector' | 'graph' | 'semantic')[];
  
  // 融合策略
  fusion: {
    strategy: 'reciprocal-rank' | 'weighted' | 'cascading' | 'learning-to-rank';
    weights: Record<Method, number>;
  };
  
  // 重排序
  reranking: {
    model: 'cross-encoder' | 'colbert' | 'llm';
    topK: number;
  };
}
```

### 5.2 Late Chunking & Contextual Retrieval

```typescript
interface LateChunking {
  // 嵌入后再分块
  embedFirst: boolean;
  
  // 上下文保留
  contextPreservation: {
    documentContext: boolean;
    chunkContext: boolean;
  };
  
  // 检索增强
  enhancement: {
    contextualRag: boolean;     // Anthropic 2024技术
    cohereRerank: boolean;
  };
}
```

### 5.3 Self-RAG & Agentic RAG

```typescript
interface AgenticRAG {
  // 自反思检索
  selfRag: {
    retrieveDecision: ReflectionToken;  // [Retrieve] [IsRel] [IsSup]
    reflection: string;
  };
  
  // 智能体决策
  agentic: {
    when: 'always' | 'conditional' | 'adaptive';
    decisionMaker: 'llm' | 'model' | 'rule';
  };
  
  // 多次检索
  iterative: {
    enabled: boolean;
    maxIterations: number;
    stopCondition: StopCondition;
  };
}
```

---

## 六、RAG（检索增强生成）

### 6.1 RAG架构

```typescript
interface RAGArchitecture {
  // 索引阶段
  indexing: {
    documents: Document[];
    chunking: ChunkingStrategy;
    embedding: EmbeddingModel;
    storage: VectorStore;
  };
  
  // 检索阶段
  retrieval: {
    query: Query;
    retrieval: HybridRetrieval;
    reranking: Reranker;
  };
  
  // 生成阶段
  generation: {
    context: AugmentedContext;
    prompt: PromptTemplate;
    llm: GenerationModel;
  };
  
  // 后处理
  postProcessing: {
    grounding: boolean;          // 基于事实
    citation: boolean;           // 引用来源
    verification: boolean;       // 验证
  };
}
```

### 6.2 高级RAG

```typescript
interface AdvancedRAG {
  // CRAG（纠错型RAG）
  crag: {
    relevanceEvaluator: Evaluator;
    webFallback: boolean;
    refinementStrategy: 'strict' | 'moderate' | 'loose';
  };
  
  // GraphRAG
  graphRag: {
    localSearch: boolean;        // 实体锚定
    globalSearch: boolean;        // 社区摘要
    driftSearch: boolean;         // 迭代
    basicSearch: boolean;         // 基础
  };
  
  // 多模态RAG
  multimodalRag: {
    text: boolean;
    image: boolean;
    audio: boolean;
    video: boolean;
  };
}
```

---

## 七、检索质量评估

### 7.1 评估维度

```typescript
interface RetrievalQuality {
  // 相关性
  relevance: {
    precision: number;
    recall: number;
    f1Score: number;
  };
  
  // 排名质量
  ranking: {
    ndcg: number;
    map: number;
    mrr: number;
  };
  
  // 时效性
  freshness: {
    ageInDays: number;
    isUpToDate: boolean;
  };
  
  // 可信度
  credibility: {
    sourceAuthority: number;
    crossSourceConfirmation: number;
  };
  
  // 多样性
  diversity: {
    sourceDiversity: number;
    contentDiversity: number;
  };
}
```

### 7.2 评估方法

- 标准检索基准（TREC、BEIR）
- 在线A/B测试
- 用户反馈
- 任务完成度评估

---

## 八、检索与其他能力的协作

### 8.1 与思考的协作

```
V2_08 信息检索 与 V2_06 多维思考：
- 思考指导检索策略
- 检索结果反馈给思考
```

### 8.2 与执行的协作

```
V2_08 信息检索 与 V2_09 任务执行：
- 执行为检索提供上下文
- 检索为执行提供信息
```

### 8.3 与记忆的协作

```
V2_08 信息检索 与 V2_13 记忆知识：
- 检索记忆中的相关信息
- 检索结果存入记忆
```

---

## 九、检索的智能体

```typescript
interface RetrievalAgent {
  // 查询理解
  understandQuery(query: Query): EnhancedQuery;
  
  // 策略选择
  selectStrategy(query: EnhancedQuery): RetrievalStrategy;
  
  // 多源检索
  retrieve(strategy: RetrievalStrategy): RetrievalResult[];
  
  // 结果融合
  fuseResults(results: RetrievalResult[]): FusedResult;
  
  // 质量评估
  evaluateQuality(result: FusedResult): QualityAssessment;
  
  // 学习
  learn(feedback: RetrievalFeedback): void;
}
```

---

## 十、特殊检索模式

### 10.1 跨会话检索

```typescript
interface CrossSessionRetrieval {
  // 跨会话记忆
  crossSessionMemory: boolean;
  
  // 用户偏好
  userPreferenceAware: boolean;
  
  // 历史检索
  historyAware: boolean;
}
```

### 10.2 多模态检索

```typescript
interface MultimodalRetrieval {
  // 输入模态
  inputModalities: ('text' | 'image' | 'audio' | 'video')[];
  
  // 统一表示
  unifiedRepresentation: boolean;
  
  // 跨模态检索
  crossModal: boolean;
}
```

---

## 十一、总结

V2_08信息检索是系统"获取知识"的核心能力，让系统能突破LLM的知识截止限制。

**关键特征**：
1. **多源**：外部、内部、知识图谱
2. **多方法**：关键词、向量、图谱、混合
3. **RAG**：检索增强生成
4. **质量评估**：持续优化
5. **智能体化**：自适应检索策略

## 十、兜底降级引用 ⭐ V2_32

V2_08信息检索的弹性能力依赖V2_32：

```typescript
interface RetrievalResilience {
  // 检索失败兜底
  retrievalFailureFallback: {
    cachedResults: 'V2_32.CachedResults';
    alternativeIndex: 'V2_32.AlternativeIndex';
    emptyWithSuggestion: 'V2_32.EmptyWithSuggestion';
  };
  
  // 数据库不可用兜底
  databaseFailureFallback: {
    localCache: 'V2_32.LocalCache';
    backupStorage: 'V2_32.BackupStorage';
  };
  
  // 网络不可用兜底
  networkFailureFallback: {
    offlineMode: 'V2_32.OfflineMode';
    localKnowledge: 'V2_32.LocalKnowledge';
  };
  
  // 引用V2_32
  references: {
    circuitBreaker: 'V2_32.CircuitBreaker';
    adaptiveTimeout: 'V2_32.AdaptiveTimeout';
    rateLimit: 'V2_32.RateLimit';
  };
}
```

**关键引用**：V2_32 第十一章"各能力的兜底-信息检索兜底"

> 下一篇：[09_task_execution.md](./09_task_execution.md) - 核心能力5：任务执行
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十一、RAG高级架构 ⭐ V2.4新增

借鉴业界最新RAG技术（Anthropic Contextual Retrieval 2024、Self-RAG ICLR 2024、CRAG 2024、Microsoft GraphRAG、Late Chunking、Cohere Rerank）：

### 11.1 Contextual Retrieval（Anthropic 2024）

```typescript
interface ContextualRetrieval {
  // 文档预处理（关键创新）
  documentPreprocessing: {
    // 每个chunk添加LLM生成的上下文
    contextualChunking: {
      prompt: '为chunk生成上下文';
      batchProcessing: boolean;     // 批处理降本
      costEffective: boolean;        // 成本可控
    };
  };
  
  // 检索阶段
  retrieval: {
    // BM25 + 向量混合
    hybrid: {
      bm25: boolean;
      semanticEmbeddings: boolean;
      fusion: 'reciprocal-rank';
    };
    
    // Reranking（显著提升）
    reranking: {
      enabled: boolean;
      model: 'cohere-rerank-3.5' | 'bge-reranker-v2-m3' | 'jina';
      topK: number;                 // 精排后保留数量
    };
  };
  
  // 实验结果（Anthropic官方）
  // - Contextual Embeddings: -35% retrieval failures
  // - Contextual BM25: -30% retrieval failures
  // - Combined + Reranking: -49% retrieval failures
}
```

### 11.2 Self-RAG（Asai et al., ICLR 2024）

```typescript
interface SelfRAG {
  // 反思tokens
  reflectionTokens: {
    [Retrieve]: boolean;          // 是否需要检索
    [IsRel]: boolean;             // 检索结果是否相关
    [IsSup]: boolean;             // 检索结果是否支撑
    [IsUse]: number;              // 1-5 有用性
  };
  
  // 决策流
  decisionFlow: {
    needRetrieval: '[Retrieve]决策';
    evaluateResults: '[IsRel][IsSup]评估';
    useOrReject: '[IsUse]决定';
    regenerate: '如果不够好';
  };
  
  // 训练
  training: {
    reflectionCorpus: '反思语料';
    fineTuning: '可选增强';
  };
}
```

### 11.3 CRAG（纠错型RAG）

```typescript
interface CorrectiveRAG {
  // 纠错决策
  relevanceEvaluator: {
    method: 'LLM评分';
    threshold: number;
  };
  
  // 回退策略
  fallback: {
    webSearch: '回退到Web搜索';
    refineQuery: '改进查询';
  };
  
  // Refinement策略
  refinement: {
    strict: '严格相关';
    moderate: '中等相关';
    loose: '宽松相关';
  };
}
```

### 11.4 Agentic RAG

```typescript
interface AgenticRAG {
  // 决策智能体
  decisionAgent: {
    when: 'always' | 'conditional' | 'adaptive';
    reasoning: '基于推理决定';
    queryRefinement: '查询优化';
    strategySelection: '策略选择';
  };
  
  // 多源融合
  multiSource: {
    vector: '向量检索';
    bm25: '关键词检索';
    knowledgeGraph: '图检索';
    web: 'Web回退';
  };
  
  // 迭代检索
  iterative: {
    enabled: boolean;
    maxIterations: number;
    stopCondition: '信息充分';
  };
}
```

### 11.5 GraphRAG（Microsoft）

```typescript
interface GraphRAG {
  // 索引阶段
  indexing: {
    entityExtraction: 'LLM抽取实体';
    relationExtraction: 'LLM抽取关系';
    communityDetection: '社区检测';
    summaryGeneration: '社区摘要';
  };
  
  // 四种查询模式
  queryModes: {
    local: '实体锚定的局部搜索';
    global: '社区摘要的全局搜索';
    drift: '迭代式探索';
    basic: '基础向量搜索';
  };
}
```

### 11.6 Late Chunking

借鉴Anthropic Contextual Retrieval实现：

```typescript
interface LateChunking {
  // 先嵌入后分块
  embedFirst: boolean;
  
  // 保留文档级上下文
  contextPreservation: boolean;
  
  // 应用场景
  applicableTo: {
    longDocuments: boolean;
    structuredDocs: boolean;
  };
}
```

**关键引用**：V2_34 深度分析 - RAG检索架构

> 下一篇：[09_task_execution.md](./09_task_execution.md) - 核心能力5：任务执行
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 深度分析：[34_deep_design_analysis.md](./34_deep_design_analysis.md)
