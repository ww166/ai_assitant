# 23 · 知识习得（Knowledge Acquisition）

> 让系统"获取知识"：从经验、用户、外部世界持续习得可验证的知识。

---

## 一、根本问题

### 1.1 知识习得的根本挑战

**挑战1：知识的形式多样**
- 显性知识（可表达）
- 隐性知识（难表达）
- 程序性知识（如何做）
- 元认知知识（关于认知）

**挑战2：知识的来源多样**
- 自身经验
- 用户输入
- 外部世界
- 智能体间

**挑战3：知识的可靠性**
- 知识的真假
- 知识的时效
- 知识的适用性

**挑战4：知识的内化**
- 从信息到知识
- 从知识到能力
- 从能力到直觉

### 1.2 设计目标

- **多源获取**：从多个来源获取
- **形式统一**：不同形式统一表示
- **质量保证**：验证可靠性
- **动态更新**：知识持续更新
- **可应用**：知识能用于任务
- **可内化**：知识能转化为能力

---

## 二、知识习得的认知科学基础

### 2.1 人类知识习得机制

**阶段1：感知（Perception）**
- 接收信息
- 注意筛选

**阶段2：编码（Encoding）**
- 信息转化为表征
- 关联已有知识

**阶段3：存储（Storage）**
- 短期记忆
- 长期记忆
- 巩固过程

**阶段4：检索（Retrieval）**
- 线索触发
- 回忆与再认

**阶段5：应用（Application）**
- 迁移到新情境
- 灵活运用

**阶段6：内化（Internalization）**
- 知识自动化
- 直觉形成

### 2.2 知识习得的条件

**必要条件**：
- 主动注意
- 充分理解
- 重复巩固
- 应用练习

**促进因素**：
- 关联已有
- 多视角理解
- 实践反馈
- 元认知监控

### 2.3 对AI系统的启示

**启示1：多阶段处理**
- 不仅是"获取"
- 还要编码、存储、检索、应用

**启示2：主动注意**
- 不是被动接收所有
- 要有选择和聚焦

**启示3：关联整合**
- 新知识关联已有
- 形成网络化知识

**启示4：实践巩固**
- 知识要被使用
- 用中才能巩固

**启示5：内化转化**
- 从陈述性到程序性
- 从意识到自动化

---

## 三、知识的形式与表示

### 3.1 知识的层次

```
┌─────────────────────────────────────────────────┐
│           数据（Data）                            │
│   - 原始事实                                      │
│   - 例：今天天气30度                              │
└─────────────────────────────────────────────────┘
                       ↓ 关联、提炼
┌─────────────────────────────────────────────────┐
│           信息（Information）                     │
│   - 有意义的数据                                  │
│   - 例：今天比昨天热5度                           │
└─────────────────────────────────────────────────┘
                       ↓ 模式、抽象
┌─────────────────────────────────────────────────┐
│           知识（Knowledge）                       │
│   - 可应用的理解                                  │
│   - 例：夏天通常比春天热                          │
└─────────────────────────────────────────────────┘
                       ↓ 整合、内化
┌─────────────────────────────────────────────────┐
│           智慧（Wisdom）                          │
│   - 深刻的判断                                    │
│   - 例：气候变化是长期趋势                        │
└─────────────────────────────────────────────────┘
```

### 3.2 知识表示

**A. 陈述性知识**

```typescript
interface DeclarativeKnowledge {
  // 概念
  concepts: Concept[];
  
  // 事实
  facts: Fact[];
  
  // 关系
  relations: Relation[];
  
  // 规则
  rules: Rule[];
}

interface Concept {
  id: string;
  name: string;
  definition: string;
  attributes: Attribute[];
  examples: Example[];
  nonExamples: Example[];
  parent?: string;       // 上位概念
  children?: string[];   // 下位概念
  related?: string[];    // 相关概念
  embedding?: number[];
}

interface Fact {
  subject: string;
  predicate: string;
  object: string;
  context?: string;
  confidence: number;
  source: string;
  timestamp: Date;
  expirationDate?: Date;
}

interface Relation {
  from: string;
  type: RelationType;
  to: string;
  properties: Record<string, any>;
  confidence: number;
}

interface Rule {
  id: string;
  condition: Condition[];
  action: Action;
  confidence: number;
  exceptions: Exception[];
}
```

**B. 程序性知识**

```typescript
interface ProceduralKnowledge {
  // 技能
  skills: Skill[];
  
  // 流程
  procedures: Procedure[];
  
  // 启发式
  heuristics: Heuristic[];
  
  // 模式
  patterns: Pattern[];
}

interface Procedure {
  id: string;
  name: string;
  goal: string;
  steps: Step[];
  preconditions: Condition[];
  postconditions: Condition[];
  exceptions: ExceptionHandler[];
  effectiveness: number;
}

interface Heuristic {
  id: string;
  situation: string;
  recommendation: string;
  rationale: string;
  reliability: number;
  applicability: ApplicabilityRange;
}
```

**C. 元认知知识**

```typescript
interface MetaCognitiveKnowledge {
  // 自己的能力
  selfCapabilities: CapabilityAssessment[];
  
  // 知识的可靠性
  knowledgeReliability: Record<string, ReliabilityAssessment>;
  
  // 学习策略
  learningStrategies: Strategy[];
  
  // 任务-策略映射
  taskStrategyMap: Map<TaskType, Strategy[]>;
}
```

### 3.3 知识图谱

**结构**：
```
节点（Entity）：概念、实体、事实
边（Relation）：关系、属性、规则
属性（Property）：描述、度量
```

```typescript
interface KnowledgeGraph {
  entities: Entity[];
  relations: Relation[];
  schemas: Schema[];
  
  // 查询
  query(pattern: Pattern): Result[];
  
  // 推理
  infer(premises: Premise[], rules: Rule[]): Conclusion[];
  
  // 路径
  findPath(from: string, to: string): Path[];
  
  // 相似度
  similarity(e1: string, e2: string): number;
  
  // 嵌入
  embed(entity: string): number[];
}
```

---

## 四、知识习得的来源

### 4.1 来源类型

**A. 自身经验（Experience）**

```typescript
interface ExperienceSource {
  // 执行经验
  executionExperience: ExecutionTrace[];
  
  // 错误经验
  errorExperience: ErrorCase[];
  
  // 成功经验
  successExperience: SuccessCase[];
  
  // 反思经验
  reflectionExperience: ReflectionCase[];
  
  // 抽取知识
  extractKnowledge(): Knowledge[];
}
```

**B. 用户输入（User Input）**

```typescript
interface UserInputSource {
  // 直接告知
  explicitStatements: Statement[];
  
  // 隐含偏好
  implicitPreferences: Preference[];
  
  // 反馈
  feedback: Feedback[];
  
  // 纠正
  corrections: Correction[];
  
  // 教学
  teachings: Teaching[];
  
  // 抽取
  extractKnowledge(): Knowledge[];
}
```

**C. 外部世界（External World）**

```typescript
interface ExternalSource {
  // 文档
  documents: Document[];
  
  // 网页
  webPages: WebPage[];
  
  // 数据库
  databases: Database[];
  
  // API
  apiResponses: ApiResponse[];
  
  // 实时信息
  realtimeFeeds: Feed[];
  
  // 抓取与抽取
  ingest(): Knowledge[];
}
```

**D. 智能体间（Inter-Agent）**

```typescript
interface InterAgentSource {
  // 智能体间的知识共享
  sharedKnowledge: Knowledge[];
  
  // 专家智能体的领域知识
  expertKnowledge: Knowledge[];
  
  // 协作中的发现
  collaborativeDiscoveries: Discovery[];
  
  // 接收
  receiveKnowledge(): Knowledge[];
}
```

### 4.2 来源优先级

```typescript
enum SourcePriority {
  USER_EXPLICIT = 100,        // 用户明确告知
  USER_FEEDBACK = 90,         // 用户反馈
  VERIFIED_EXTERNAL = 80,     // 已验证的外部
  AGENT_EXPERIENCE = 70,      // 智能体经验
  RECENT_EXTERNAL = 60,       // 最近的外部
  GENERAL_EXTERNAL = 50,      // 一般外部
  INFERRED = 40,              // 推理的
  GUESSED = 30                // 猜测的
}
```

---

## 五、知识习得流程

### 5.1 总体流程

```
知识需求触发
   │
   ▼
┌─────────────────┐
│ 1. 信息采集      │  主动/被动获取
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 预处理        │  清洗、规范化
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 知识抽取      │  从信息中抽取知识
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 验证          │  验证正确性、可靠性
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 整合          │  与已有知识整合
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 存储          │  存入知识库
└────────┬────────┘
         ▼
┌─────────────────┐
│ 7. 索引          │  便于检索
└────────┬────────┘
         ▼
┌─────────────────┐
│ 8. 应用          │  在任务中应用
└────────┬────────┘
         ▼
┌─────────────────┐
│ 9. 反馈          │  应用中验证
└────────┬────────┘
         ▼
┌─────────────────┐
│ 10. 更新/遗忘    │  更新或遗忘
└─────────────────┘
```

### 5.2 主动习得

```typescript
interface ActiveLearning {
  // 识别知识缺口
  identifyGaps(): Gap[];
  
  // 主动检索
  activeSearch(gap: Gap): Information[];
  
  // 主动询问
  activeInquiry(topic: Topic): Question[];
  
  // 主动实验
  activeExperiment(hypothesis: Hypothesis): Experiment;
}
```

**主动习得的策略**：
- 识别知识缺口
- 主动检索补充
- 主动询问用户
- 主动实验验证

### 5.3 被动习得

- 执行中自动记录
- 用户输入时识别
- 工具调用时学习
- 反馈中学习

### 5.4 习得触发

```typescript
interface AcquisitionTriggers {
  // 触发条件
  triggers: Trigger[];
  
  types: {
    // 任务相关
    taskStart: boolean;
    taskFailure: boolean;
    taskSuccess: boolean;
    
    // 用户相关
    userStatement: boolean;
    userFeedback: boolean;
    userCorrection: boolean;
    
    // 系统相关
    knowledgeGap: boolean;
    lowConfidence: boolean;
    explicitRequest: boolean;
    
    // 时间相关
    periodicUpdate: boolean;
    staleKnowledge: boolean;
  };
}
```

---

## 六、知识抽取

### 6.1 抽取任务

```typescript
interface KnowledgeExtraction {
  // 概念抽取
  extractConcepts(text: string): Concept[];
  
  // 关系抽取
  extractRelations(text: string): Relation[];
  
  // 事实抽取
  extractFacts(text: string): Fact[];
  
  // 规则抽取
  extractRules(examples: Example[]): Rule[];
  
  // 程序抽取
  extractProcedures(traces: ExecutionTrace[]): Procedure[];
  
  // 启发式抽取
  extractHeuristics(experience: Experience[]): Heuristic[];
}
```

### 6.2 抽取方法

**A. 基于规则**
- 模式匹配
- 词典匹配
- 语法分析

**B. 基于模型**
- LLM抽取
- 命名实体识别（NER）
- 关系抽取模型
- 事件抽取

**C. 基于统计**
- 频繁模式挖掘
- 关联规则
- 主题模型

**D. 混合方法**
- 规则+模型
- 多模型集成

### 6.3 抽取质量

```typescript
interface ExtractionQuality {
  // 准确率：抽取正确的比例
  precision: number;
  
  // 召回率：应抽取的被抽到的比例
  recall: number;
  
  // F1
  f1Score: number;
  
  // 置信度
  confidence: number;
  
  // 改进
  improvements: string[];
}
```

---

## 七、知识验证

### 7.1 验证维度

**A. 正确性验证**
- 知识本身是否正确
- 事实核查
- 逻辑一致性

**B. 来源验证**
- 来源是否可靠
- 来源是否权威
- 来源是否可追溯

**C. 时效性验证**
- 知识是否过时
- 是否需要更新

**D. 适用性验证**
- 在当前情境是否适用
- 边界条件是什么

**E. 一致性验证**
- 与已有知识是否一致
- 冲突如何处理

### 7.2 验证方法

```typescript
interface KnowledgeVerification {
  // 自动验证
  automatic: {
    factCheck: FactChecker;
    consistencyCheck: ConsistencyChecker;
    sourceVerification: SourceVerifier;
  };
  
  // 人工验证
  human: {
    expertReview: ExpertReviewer;
    userConfirmation: UserConfirmator;
  };
  
  // 应用验证
  application: {
    empiricalTesting: EmpiricalTest;
    userFeedback: FeedbackCollector;
  };
  
  // 综合验证
  comprehensive(knowledge: Knowledge): VerificationReport;
}
```

### 7.3 验证级别

| 级别 | 验证深度 | 适用场景 |
|------|----------|----------|
| **L1 快速验证** | 基本格式、明显错误 | 大规模数据 |
| **L2 标准验证** | 事实核查、来源 | 常规知识 |
| **L3 深度验证** | 多源交叉、专家审核 | 关键知识 |
| **L4 终极验证** | 实验验证、长期观察 | 决策依据 |

---

## 八、知识整合

### 8.1 整合挑战

**挑战1：异构性**
- 不同来源不同格式
- 需要统一表示

**挑战2：冲突**
- 新旧知识冲突
- 多源知识冲突
- 需要冲突解决

**挑战3：冗余**
- 重复知识
- 需要去重

**挑战4：粒度**
- 不同抽象层级
- 需要粒度整合

### 8.2 整合流程

```typescript
interface KnowledgeIntegration {
  // 1. 标准化
  standardize(knowledge: Knowledge[]): StandardizedKnowledge[];
  
  // 2. 去重
  deduplicate(items: StandardizedKnowledge[]): DeduplicatedKnowledge[];
  
  // 3. 冲突检测
  detectConflicts(items: DeduplicatedKnowledge[]): Conflict[];
  
  // 4. 冲突解决
  resolveConflicts(conflicts: Conflict[]): ResolvedKnowledge[];
  
  // 5. 合并
  merge(items: ResolvedKnowledge[]): MergedKnowledge[];
  
  // 6. 关联
  associate(knowledge: MergedKnowledge, graph: KnowledgeGraph): AssociatedKnowledge;
  
  // 7. 验证
  validate(knowledge: AssociatedKnowledge): ValidatedKnowledge;
}
```

### 8.3 冲突解决策略

```typescript
interface ConflictResolution {
  // 优先级策略
  priority: {
    userExplicit: 100,
    verified: 80,
    recent: 60,
    consensus: 50
  };
  
  // 时间策略
  temporal: 'newest' | 'oldest' | 'longest_validity';
  
  // 来源策略
  source: 'most_reliable' | 'most_recent' | 'multiple_confirmed';
  
  // 多数策略
  majority: boolean;
  
  // 综合决策
  resolve(conflict: Conflict): Resolution;
}
```

---

## 九、知识存储

### 9.1 存储层次

```typescript
interface KnowledgeStorage {
  // 工作知识
  working: WorkingKnowledgeStorage;       // 当前任务
  
  // 短期知识
  shortTerm: ShortTermKnowledgeStorage;   // 当前会话
  
  // 中期知识
  mediumTerm: MediumTermStorage;          // 近期项目
  
  // 长期知识
  longTerm: LongTermKnowledgeStorage;     // 持久知识
  
  // 全局知识
  global: GlobalKnowledgeStorage;         // 系统级
}
```

### 9.2 存储模型

**A. 向量存储**

```typescript
interface VectorStorage {
  // 知识嵌入
  embed(knowledge: Knowledge): Embedding;
  
  // 相似度检索
  similaritySearch(query: Embedding, topK: number): SearchResult[];
  
  // 混合检索
  hybridSearch(query: string, filters: Filter[]): SearchResult[];
}
```

**B. 图存储**

```typescript
interface GraphStorage {
  // 节点
  addNode(entity: Entity): void;
  
  // 边
  addEdge(relation: Relation): void;
  
  // 路径查询
  findPath(from: string, to: string): Path[];
  
  // 子图查询
  subgraph(pattern: Pattern): Subgraph;
}
```

**C. 关系存储**

```typescript
interface RelationalStorage {
  // 结构化知识
  storeStructured(knowledge: StructuredKnowledge): void;
  
  // 查询
  query(sql: string): Result[];
}
```

**D. 文档存储**

```typescript
interface DocumentStorage {
  // 长文档
  storeDocument(doc: Document): void;
  
  // 全文检索
  fullTextSearch(query: string): Document[];
}
```

### 9.3 知识索引

- 概念索引
- 关系索引
- 来源索引
- 时间索引
- 标签索引
- 嵌入索引

---

## 十、知识检索

### 10.1 检索类型

**A. 精确检索**
- 关键词匹配
- 属性查询

**B. 语义检索**
- 相似度检索
- 概念关联

**C. 关联检索**
- 通过关系检索
- 多跳推理

**D. 综合检索**
- 多模态融合
- 重排序

### 10.2 检索优化

```typescript
interface RetrievalOptimization {
  // 查询理解
  queryUnderstanding: {
    expansion: boolean;          // 查询扩展
    rewriting: boolean;          // 查询重写
    disambiguation: boolean;     // 消歧
  };
  
  // 检索策略
  strategy: {
    multiHop: boolean;          // 多跳
    iterative: boolean;         // 迭代
    parallel: boolean;          // 并行
  };
  
  // 结果处理
  resultProcessing: {
    reranking: boolean;          // 重排序
    deduplication: boolean;      // 去重
    summarization: boolean;      // 摘要
  };
}
```

---

## 十一、知识应用

### 11.1 应用场景

**A. 决策支持**
- 用知识辅助决策
- 提供决策依据

**B. 问题解答**
- 基于知识回答问题
- RAG

**C. 任务执行**
- 知识指导执行
- 程序性知识自动化

**D. 推理支持**
- 知识作为推理前提
- 演绎、归纳

### 11.2 应用机制

```typescript
interface KnowledgeApplication {
  // 上下文注入
  contextInjection: {
    retrieval: Retrieval;
    ranking: Ranking;
    selection: Selection;
    formatting: Formatting;
  };
  
  // 提示词增强
  promptAugmentation: {
    knowledgeSnippet: string;
    relevance: number;
    injection: InjectionStrategy;
  };
  
  // 工具使用
  toolAugmentation: {
    knowledgeAsTool: boolean;
    queryInterface: KnowledgeQueryAPI;
  };
}
```

### 11.3 应用反馈

```typescript
interface ApplicationFeedback {
  // 知识应用效果
  effectiveness: number;
  
  // 应用频次
  frequency: number;
  
  // 用户满意度
  userSatisfaction: number;
  
  // 改进建议
  improvements: string[];
  
  // 反馈给知识库
  feedback: FeedbackToKB;
}
```

---

## 十二、知识更新与遗忘

### 12.1 知识更新

```typescript
interface KnowledgeUpdate {
  // 增量更新
  incremental: {
    addNew: boolean;
    updateExisting: boolean;
    deprecateOld: boolean;
  };
  
  // 批量更新
  batch: {
    fullRebuild: boolean;
    partialRebuild: boolean;
  };
  
  // 实时更新
  realtime: {
    onChange: boolean;
    streaming: boolean;
  };
}
```

### 12.2 知识衰减

```typescript
interface KnowledgeDecay {
  // 时效性衰减
  timeBasedDecay: boolean;
  
  // 使用频率衰减
  frequencyBasedDecay: boolean;
  
  // 重要性衰减
  importanceBasedDecay: boolean;
  
  // 显式衰减
  explicitDecay: boolean;
  
  // 衰减函数
  decayFunction: (knowledge: Knowledge, time: number) => number;
}
```

### 12.3 知识遗忘

```typescript
interface KnowledgeForgetting {
  // 主动遗忘
  active: {
    userRequest: boolean;
    expiration: boolean;
    invalidation: boolean;
  };
  
  // 被动遗忘
  passive: {
    capacityLimit: boolean;
    lowPriority: boolean;
  };
  
  // 遗忘策略
  strategy: {
    immediate: boolean;
    delayed: boolean;
    archival: boolean;
  };
}
```

---

## 十三、知识习得的反馈循环

### 13.1 闭环结构

```
知识习得
   ↓
知识存储
   ↓
知识应用
   ↓
应用结果
   ↓
知识评估
   ↓
知识更新/修正
   ↓
（回到知识习得）
```

### 13.2 反馈维度

**A. 应用效果反馈**
- 应用是否成功
- 用户是否满意
- 任务是否完成

**B. 准确性反馈**
- 知识是否准确
- 是否需要修正

**C. 时效性反馈**
- 知识是否过时
- 是否需要更新

**D. 适用性反馈**
- 适用场景是否正确
- 边界条件是否需要调整

### 13.3 反馈驱动的优化

```typescript
interface FeedbackDrivenOptimization {
  // 知识质量评估
  qualityAssessment: {
    accuracy: number;
    relevance: number;
    freshness: number;
    applicability: number;
  };
  
  // 优化策略
  optimization: {
    updateStrategy: UpdateStrategy;
    deletionStrategy: DeletionStrategy;
    reorganizationStrategy: ReorgStrategy;
  };
  
  // 自动调整
  autoAdjust: boolean;
}
```

---

## 十四、知识习得智能体

### 14.1 知识智能体的角色

```typescript
interface KnowledgeAcquisitionAgent {
  // 知识需求识别
  identifyKnowledgeGap(context: Context): KnowledgeGap[];
  
  // 主动学习
  activeLearn(gap: KnowledgeGap): LearningPlan;
  
  // 知识抽取
  extractFromSource(source: Source): Knowledge[];
  
  // 知识验证
  verify(knowledge: Knowledge): VerificationResult;
  
  // 知识整合
  integrate(knowledge: Knowledge): IntegrationResult;
  
  // 知识应用
  apply(knowledge: Knowledge, context: Context): ApplicationResult;
  
  // 知识维护
  maintain(): MaintenanceReport;
}
```

### 14.2 知识智能体的协作

- 与元认知智能体：识别知识缺口
- 与学习智能体：协调学习策略
- 与执行智能体：提供知识支持
- 与用户：交互确认知识

---

## 十五、知识习得的能力构建

### 15.1 知识习得能力的层次

```
L1 · 信息接收（接收信息）
   ↓
L2 · 信息理解（理解意义）
   ↓
L3 · 知识抽取（提炼知识）
   ↓
L4 · 知识整合（融入体系）
   ↓
L5 · 知识应用（指导行动）
   ↓
L6 · 知识内化（成为直觉）
```

### 15.2 习得能力的训练

```typescript
interface AcquisitionCapabilityTraining {
  // 抽取能力
  extractionSkill: TrainingData[];
  
  // 整合能力
  integrationSkill: TrainingData[];
  
  // 应用能力
  applicationSkill: TrainingData[];
  
  // 元认知
  metaCognition: TrainingData[];
}
```

### 15.3 习得能力的度量

- 习得速度
- 习得质量
- 习得广度
- 习得深度
- 应用转化率

---

## 十六、知识习得与其他系统的协作

### 16.1 与元认知的协作

- 元认知识别知识缺口
- 元认知评估知识可靠性

### 16.2 与执行的协作

- 执行提供经验来源
- 知识指导执行

### 16.3 与学习的协作

- 学习更新知识
- 知识是学习的一部分

### 16.4 与记忆的协作

- 长期记忆存储知识
- 知识影响记忆组织

---

## 十七、人类知识习得的借鉴

### 17.1 人类学习的启示

**A. 主动学习**
- 人类学习有动机
- AI也应主动寻求

**B. 建构主义**
- 知识是建构的
- 不是被动接收

**C. 社会学习**
- 通过观察他人学习
- 通过交流学习

**D. 元学习**
- 学习如何学习
- 优化学习策略

### 17.2 人类记忆的启示

**A. 艾宾浩斯遗忘曲线**
- 遗忘随时间
- 需要复习

**B. 加工深度**
- 深度加工记得牢
- 浅层加工易忘

**C. 情境依赖**
- 情境辅助记忆
- 提取线索

### 17.3 对AI的启示

- 主动识别缺口
- 深度加工知识
- 多情境应用
- 周期性复习
- 元学习能力

---

## 十八、总结

知识习得是AI助手系统的"成长引擎"，让系统能够不断积累、整合、应用知识。

**关键特征**：
1. **多源获取**：自身经验、用户、外部、智能体间
2. **形式统一**：陈述性、程序性、元认知
3. **质量保证**：多维度验证
4. **动态更新**：持续更新与遗忘
5. **应用导向**：知识必须能用

**核心价值**：
- 突破LLM知识截止
- 个性化知识
- 组织级知识
- 持续成长
- 真正"博学"

---

> 下一篇：[24_execution_capability.md](./24_execution_capability.md) · 执行能力习得详细设计
