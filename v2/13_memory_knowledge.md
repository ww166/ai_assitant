# 13 · 记忆与知识（Memory & Knowledge）

> 支撑层3：系统的记忆与知识体系——五层记忆、知识图谱、知识习得。

---

## 一、定位

V2_13整合了V1的：
- V1_08_memory_context（记忆与上下文）→ 主要整合到这里
- V1_17_learning_system（学习系统）的记忆部分 → 这里
- V1_23_knowledge_acquisition（知识习得）的存储部分 → 这里

V2_16（上下文工程）独立出来，专注于上下文的组装与优化。

---

## 二、五层记忆模型

```
┌──────────────────────────────────────────────┐
│   L1 · Working Memory（工作记忆）              │
│       当前任务的关键信息、实时状态               │
└──────────────────────────────────────────────┘
                     ↑↓
┌──────────────────────────────────────────────┐
│   L2 · Episodic Memory（情景记忆）              │
│       过去的具体执行经历                        │
└──────────────────────────────────────────────┘
                     ↑↓
┌──────────────────────────────────────────────┐
│   L3 · Semantic Memory（语义记忆）             │
│       抽象的概念、关系、知识                    │
└──────────────────────────────────────────────┘
                     ↑↓
┌──────────────────────────────────────────────┐
│   L4 · Procedural Memory（程序性记忆）         │
│       流程、技能、最佳实践                      │
└──────────────────────────────────────────────┘
                     ↑↓
┌──────────────────────────────────────────────┐
│   L5 · External Memory（外部记忆）             │
│       持久化的向量库、文档库、知识图谱          │
└──────────────────────────────────────────────┘
```

---

## 三、各层详细

### 3.1 工作记忆（Working Memory）

```typescript
interface WorkingMemory {
  taskId: string;
  state: TaskState;
  steps: Step[];
  intermediateResults: Result[];
  pendingActions: Action[];
  variables: Record<string, any>;
}
```

### 3.2 情景记忆（Episodic Memory）

```typescript
interface EpisodicMemory {
  timestamp: Date;
  task: Task;
  actions: Action[];
  decisions: Decision[];
  results: Result[];
  lessons: string[];
}
```

### 3.3 语义记忆（Semantic Memory）

```typescript
interface SemanticMemory {
  concepts: Concept[];
  facts: Fact[];
  relations: Relation[];
  rules: Rule[];
}
```

### 3.4 程序性记忆（Procedural Memory）

```typescript
interface ProceduralMemory {
  skills: Skill[];
  procedures: Procedure[];
  heuristics: Heuristic[];
  patterns: Pattern[];
}
```

### 3.5 外部记忆（External Memory）

```typescript
interface ExternalMemory {
  vectorStore: VectorStore;
  documentStore: DocumentStore;
  knowledgeGraph: KnowledgeGraph;
}
```

---

## 四、知识图谱

```typescript
interface KnowledgeGraph {
  entities: Entity[];
  relations: Relation[];
  schemas: Schema[];
  query(pattern: Pattern): Result[];
  infer(premises: Premise[]): Conclusion[];
}
```

---

## 五、知识习得（简版）

> 完整知识习得设计见V2_25能力习得

### 5.1 知识来源

- 自身经验
- 用户输入
- 外部世界
- 智能体间

### 5.2 知识流程

获取 → 抽取 → 验证 → 整合 → 存储 → 应用

---

## 六、记忆检索

```typescript
interface MemoryRetrieval {
  bySituation(situation: Situation): Memory[];
  bySimilarity(query: Query): Memory[];
  byTaskType(taskType: string): Memory[];
  byTimeRange(range: TimeRange): Memory[];
}
```

---

## 七、记忆的存储后端

- **向量数据库**：Pinecone、Milvus、Weaviate、Chroma
- **关系数据库**：PostgreSQL
- **文档数据库**：MongoDB
- **图数据库**：Neo4j
- **缓存**：Redis

---

## 八、跨会话持久化

```typescript
interface CrossSessionPersistence {
  // 跨会话记忆
  crossSession: {
    userPreferences: UserPreferences;
    recentContext: RecentContext;
    taskHistory: TaskHistory;
    learnedSkills: LearnedSkill[];
  };
  
  // 持久化机制
  persistence: {
    checkpointer: Checkpointer;   // 来自LangGraph
    store: Store;
  };
  
  // 恢复
  resume: (threadId: string) => AsyncIterable<Token>;
}
```

---

## 九、记忆的安全与隐私

```typescript
interface MemorySecurity {
  // 数据隔离
  isolation: {
    userLevel: boolean;
    taskLevel: boolean;
  };
  
  // 加密
  encryption: {
    transit: 'TLS';
    atRest: 'AES';
  };
  
  // 隐私
  privacy: {
    dataMinimization: boolean;
    consentAware: boolean;
    rightToDelete: boolean;
  };
}
```

---

## 十、记忆的可观测性

```typescript
interface MemoryMetrics {
  readLatency: number;
  writeLatency: number;
  retrievalAccuracy: number;
  hitRate: number;
  capacityUsage: number;
}
```

---

## 十一、与V1的关系

- V1_08_memory_context → V2_13 ⭐
- V1_17_learning_system的记忆部分 → V2_13
- V1_23_knowledge_acquisition的存储部分 → V2_13

**整合成果**：V1的3个文档相关内容整合为1个支撑层文档。

---

## 十二、多层经验存储架构 ⭐ V2.3新增

V2_13的多层记忆与V2_33的多层经验体系**深度对齐**：

### 12.1 8层存储映射

借鉴MemGPT/Letta分层记忆，V2_13的5层记忆映射到V2_33的8层经验体系：

```
V2_33 八层经验体系          ↔    V2_13 存储实现
─────────────────────────────────────────────
L1 个人会话层              ↔    工作记忆（短期）
L2 个人兴趣层              ↔    情景记忆（特定）
L3 个人账号层              ↔    语义记忆（个人）
L4 多人协作层              ↔    语义记忆（团队）
L5 系统领域层              ↔    语义记忆（领域）
L6 系统全局层              ↔    程序性记忆
L7 系统监测层              ↔    外部记忆（监测数据）
L8 元系统层                ↔    外部记忆（元认知）
```

### 12.2 分层存储设计

```typescript
interface MultiLayerStorage {
  // L1：会话存储
  L1_session: {
    backend: 'in-memory';
    ttl: number;                      // 默认24小时
    access: 'private';
    queryMethod: 'sequential';
  };
  
  // L2：兴趣存储
  L2_interest: {
    backend: 'vector-db + relational';
    ttl: number;                      // 默认30天
    access: 'private';
    queryMethod: 'semantic + filter';
  };
  
  // L3：账号存储
  L3_account: {
    backend: 'vector-db + relational + knowledge-graph';
    ttl: 'permanent';
    access: 'private';
    queryMethod: 'semantic + graph';
  };
  
  // L4：协作存储
  L4_team: {
    backend: 'shared vector-db';
    ttl: 'long-term';
    access: 'team';
    queryMethod: 'semantic + filter';
  };
  
  // L5-L6：系统存储
  L5_L6_system: {
    backend: 'distributed + vector + graph';
    ttl: 'permanent';
    access: 'system';
    queryMethod: 'multi-modal';
  };
  
  // L7-L8：元系统存储
  L7_L8_meta: {
    backend: 'distributed time-series + graph';
    ttl: 'permanent';
    access: 'system';
    queryMethod: 'analytics + graph';
  };
}
```

### 12.3 跨层访问控制

借鉴GDPR和Federated Analytics的隐私原则：

```typescript
interface CrossLayerAccess {
  // L1-L3：用户私有
  userPrivate: {
    accessControl: 'only_owner';
    anonymization: 'none_needed';
    retention: 'user_controlled';
  };
  
  // L4：团队共享
  teamShared: {
    accessControl: 'team_members';
    anonymization: 'user_identified';
    retention: 'team_controlled';
  };
  
  // L5-L8：系统级
  systemLevel: {
    accessControl: 'system_users';
    anonymization: 'differential_privacy';
    retention: 'permanent';
  };
}
```

**关键引用**：V2_33多层经验传播体系的L1-L8与本记忆存储对齐

> 下一篇：[14_tools_skills.md](./14_tools_skills.md) - 支撑层4：工具与技能
> 关联：[33_multi_layer_experience_system.md](./33_multi_layer_experience_system.md)（完整的8层经验体系）

---

## 十三、数据治理 ⭐ V2.43新增

V2_13增加**数据治理**实践：

### 借鉴业界成熟方案

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Apache Atlas** | atlas.apache.org | 数据治理元数据 |
| **DataHub** (LinkedIn) | github.com/datahub-project/datahub | 元数据平台 |
| **Amundsen** (Lyft) | github.com/amundsen-io/amundsen | 数据发现 |
| **Unity Catalog** (Databricks) | unitycatalog.io | 数据目录 |

```typescript
interface DataGovernance {
  metadata: {
    catalog: '数据目录';
    lineage: '数据血缘';
    ownership: '数据所有权';
    classification: '数据分类';
  };
  
  dataClassification: {
    pii: '个人识别信息';
    phi: '健康信息';
    pci: '支付信息';
    confidential: '机密';
    public: '公开';
  };
  
  dataQuality: {
    metrics: ('completeness' | 'accuracy' | 'consistency' | 'timeliness')[];
    thresholds: Record<string, number>;
  };
  
  accessControl: {
    policies: 'ABAC/RBAC';
    masking: '动态脱敏';
    audit: '访问审计';
  };
  
  lifecycle: {
    retention: '保留策略';
    archival: '归档策略';
    deletion: '删除策略';
  };
}
```

详细设计见V2_43补充工程化。

> 下一篇：[14_tools_skills.md](./14_tools_skills.md) - 支撑层4：工具与技能
> 关联：[33_multi_layer_experience_system.md](./33_multi_layer_experience_system.md)（完整的8层经验体系）
> 补充工程化：[43_supplementary_engineering.md](./43_supplementary_engineering.md)
