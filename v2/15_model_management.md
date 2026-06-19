# 15 · 模型管理（Model Management）

> 支撑层5：模型的全生命周期管理——能力图谱、缺陷库、路由、提示词。⭐ V2整合多模态、LLM Experience等

---

## 一、定位

V2_15整合了V1的：
- V1_12_prompt_system（提示词体系）
- V1_27_llm_experience（LLM使用经验库）

并新增了**多模态作为模型属性**的管理。

这是支撑层中**整合内容最多**的文档，因为模型相关的所有元数据、属性、配置都应统一管理。

---

## 二、模型的元数据管理

### 2.1 模型画像

```typescript
interface ModelProfile {
  id: string;
  name: string;
  provider: string;
  version: string;
  releaseDate: Date;
  
  // 基础属性
  properties: {
    contextWindow: number;
    parameterCount?: number;
    trainingCutoff: Date;
    license: string;
  };
  
  // 能力维度
  capabilities: ModelCapabilities;
  
  // 性能特征
  performance: ModelPerformance;
  
  // 成本
  cost: ModelCost;
  
  // 缺陷特征
  knownDefects: DefectSignature[];
  
  // 经验评分
  experienceScore: ExperienceScore;
}
```

### 2.2 能力维度

```typescript
interface ModelCapabilities {
  // 认知能力
  reasoning: number;          // 推理
  coding: number;             // 代码
  writing: number;            // 写作
  creativity: number;         // 创造性
  
  // 工具能力
  toolUse: number;
  functionCall: number;
  
  // 交互能力
  instructionFollowing: number;
  multiTurnDialog: number;
  
  // 元能力
  selfCritique: number;
  uncertaintyExpression: number;
}
```

### 2.3 性能特征

```typescript
interface ModelPerformance {
  avgLatencyMs: number;
  p50LatencyMs: number;
  p90LatencyMs: number;
  p99LatencyMs: number;
  tokensPerSecond: number;
  firstTokenLatencyMs: number;
}
```

---

## 三、多模态作为模型属性⭐

V2明确将**多模态作为模型的属性**，而非独立能力。

```typescript
interface ModalityProperties {
  // 支持的模态
  supportedModalities: Modality[];
  
  // 模态特定能力
  modalityCapabilities: {
    text: ModalityCapability;
    image: ModalityCapability;      // 视觉理解、图像生成
    audio: ModalityCapability;      // 语音识别、合成
    video: ModalityCapability;      // 视频理解、生成
  };
  
  // 跨模态能力
  crossModal: {
    text2image: boolean;
    text2audio: boolean;
    text2video: boolean;
    image2text: boolean;
    audio2text: boolean;
  };
}

type Modality = 'text' | 'image' | 'audio' | 'video';
```

**为什么多模态是属性而非能力**：
1. 多模态是模型本身的特性，由训练决定
2. 同一能力（如"任务执行"）可以基于不同模态
3. 多模态影响**能力的选择和组合**，而非独立的能力

---

## 四、缺陷库

### 4.1 缺陷类型

```typescript
type DefectCategory = 
  | 'hallucination'              // 幻觉
  | 'knowledge_cutoff'           // 知识截止
  | 'context_overflow'           // 上下文溢出
  | 'reasoning_error'            // 推理错误
  | 'instruction_drift'          // 指令漂移
  | 'overconfidence'             // 过度自信
  | 'bias'                       // 偏见
  | 'lost_in_middle'             // 中部迷失
  | 'tool_use_error';            // 工具使用错误
```

### 4.2 缺陷的检测与缓解

```typescript
interface DefectSignature {
  id: string;
  category: DefectCategory;
  severity: 'critical' | 'high' | 'medium' | 'low';
  frequency: 'always' | 'often' | 'sometimes' | 'rare';
  detectionMethods: DetectionMethod[];
  mitigations: Mitigation[];
  affectedModels: string[];
}
```

---

## 五、智能路由

### 5.1 路由策略

```typescript
interface ModelRouting {
  // 路由决策
  decide(task: Task, models: ModelProfile[]): ModelDecision;
  
  // 决策因素
  factors: {
    taskRequirements: TaskRequirement;
    modelCapabilities: ModelCapability[];
    cost: CostConstraint;
    latency: LatencyConstraint;
    quality: QualityRequirement;
  };
  
  // 多模型协同
  multiModel: {
    primary: string;
    verifiers: string[];
    arbitrator?: string;
  };
}
```

### 5.2 路由算法

- 简单规则路由
- 加权评分路由
- 多模型协同路由
- ML驱动的路由

---

## 六、提示词管理

### 6.1 提示词模型

```typescript
interface Prompt {
  id: string;
  name: string;
  pattern: PromptPattern;
  template: string;
  variables: PromptVariable[];
  examples: PromptExample[];
  performance: PromptPerformance;
}
```

### 6.2 提示词模式

- 角色扮演
- 指令模式
- 示例模式（Few-Shot）
- 思维链（CoT）
- 思维树（ToT）
- 反思模式
- 模板模式

### 6.3 提示词生命周期

- 创建 → 评估 → 优化 → 废弃

---

## 七、模型评估

### 7.1 评估维度

```typescript
interface ModelEvaluation {
  quality: {
    correctness: number;
    completeness: number;
    consistency: number;
  };
  
  performance: {
    speed: number;
    latency: number;
  };
  
  cost: {
    perCall: number;
    perToken: number;
  };
  
  reliability: {
    successRate: number;
    errorRate: number;
  };
}
```

### 7.2 评估方法

- 离线评估（标准基准）
- 在线评估（A/B测试）
- 用户反馈
- 持续监控

---

## 八、LLM使用经验库

### 8.1 经验类型

```typescript
interface LLMExperience {
  modelId: string;
  
  // 统计
  totalCalls: number;
  successRate: number;
  avgQuality: number;
  
  // 场景表现
  scenarios: ScenarioPerformance[];
  
  // 组合经验
  combinations: CombinationPerformance[];
  
  // 错误模式
  errorPatterns: ErrorPattern[];
  
  // 用户反馈
  userRatings: UserRating[];
}
```

### 8.2 经验的应用

- 智能路由（基于经验）
- 缺陷预防（基于历史错误）
- 优化决策（基于表现）

---

## 九、模型版本管理

```typescript
interface ModelVersionManagement {
  registry: {
    models: Map<string, ModelVersion[]>;
    activeVersion: Record<string, string>;
  };
  
  versioning: {
    strategy: 'semantic' | 'date-based' | 'sequential';
  };
  
  // A/B测试
  abTesting: ABTestFramework;
  
  // 灰度发布
  canaryRelease: CanaryStrategy;
  
  // 回滚
  rollback: {
    automatic: boolean;
    threshold: number;
  };
}
```

---

## 十、模型差异识别

```typescript
interface ModelDivergenceDetection {
  // 多模型对比
  compare(model1: ModelProfile, model2: ModelProfile, task: Task): DivergenceReport;
  
  // 差异类型
  divergenceTypes: ('factual' | 'reasoning' | 'style' | 'capability')[];
  
  // 建议
  recommendation: 'useA' | 'useB' | 'merge' | 'arbitrate';
}
```

---

## 十一、兜底降级引用 ⭐ V2_32

V2_15模型管理的弹性能力依赖V2_32：

```typescript
interface ModelManagementResilience {
  // Provider级兜底链
  providerFallbackChain: {
    primary: string;              // 主Provider
    secondary: string;           // 备选Provider
    tertiary: string;            // 兜底Provider
    local: string;               // 本地模型
  };
  
  // 模型级降级路径
  modelDegradationPath: {
    level1: 'opus-4-8';         // 顶级
    level2: 'sonnet-4-6';       // 标准
    level3: 'haiku-4-5';        // 经济
    level4: 'local-llama';      // 本地兜底
  };
  
  // 限流处理
  rateLimitHandling: {
    queueWait: boolean;
    providerSwitch: boolean;
    downgradeToSmaller: boolean;
  };
  
  // 引用V2_32
  references: {
    circuitBreaker: 'V2_32.CircuitBreaker';       // 防止provider雪崩
    adaptiveTimeout: 'V2_32.AdaptiveTimeout';    // 自适应超时
    fallbackPattern: 'V2_32.FallbackPattern';    // 通用兜底模式
    degradationStrategy: 'V2_32.Degradation';   // 降级策略
  };
}
```

**关键引用**：
- 模型降级路径 → V2_32 第十章"降级"
- Provider兜底 → V2_32 第十一章"各能力的兜底-模型调用"
- 限流策略 → V2_32 第九章"限流"
- 熔断器应用 → V2_32 第五章"熔断器"

详细见V2_32。

---

## 十二、与V1的关系

V2_15是V1中整合内容最多的支撑层文档：

- V1_12_prompt_system → V2_15（提示词部分）
- V1_27_llm_experience → V2_15（LLM经验部分）
- 多模态 → V2_15（模型属性）⭐

**整合成果**：2个V1文档 + 多模态概念整合为1个支撑层文档。

---

## 十二、版本管理 ⭐ V2.42新增

V2_15增加对**Prompt、Model、Embedding**三类版本管理的支持，借鉴业界真实方案：

### 12.1 Prompt版本管理

借鉴业界成熟方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **Langfuse** | github.com/langfuse/langfuse | 开源LLM工程平台 |
| **PromptLayer** | promptlayer.com | Prompt版本控制 |
| **Agenta** | github.com/agenta-ai/agenta | 开源prompt管理 |
| **Promptfoo** | github.com/promptfoo/promptfoo | Prompt评估 |
| **MLflow Prompt Registry** | mlflow.org | 2024新增 |

```typescript
interface PromptVersionManagement {
  versioning: {
    semanticVersioning: 'major.minor.patch';
    branching: 'main / develop / experiment';
    commit: { message: string; metrics: any };
  };
  
  registry: {
    stage: ('development' | 'staging' | 'production' | 'archived')[];
    promotion: 'auto / gated';
  };
  
  testing: {
    yamlTests: boolean;
    abTesting: boolean;
    regressionTesting: boolean;
  };
}
```

详细设计见V2_42工程化实践。

### 12.2 Model版本管理

借鉴业界成熟方案：

| 方案 | 来源 | 核心能力 |
|------|------|---------|
| **MLflow Model Registry** | github.com/mlflow/mlflow | 模型注册表+阶段转换 |
| **W&B Artifacts** | wandb.ai | 模型+数据集制品 |
| **BentoML** | github.com/bento/bentoml | 模型服务+版本化 |

```typescript
interface ModelVersionManagement {
  registry: {
    versions: 'semver / timestamp / git-sha';
    stages: ('staging' | 'production' | 'archived')[];
    transition: 'approval-required';
  };
  
  lineage: {
    inputData: string[];
    codeVersion: string;
    hyperparameters: Record<string, any>;
    outputMetrics: Record<string, number>;
  };
  
  modelStore: {
    storage: 's3 / gcs / azure-blob';
    metadata: ModelMetadata;
  };
}
```

### 12.3 Embedding版本管理

借鉴业界实践（**注**：没有专门的embedding版本管理产品，常见做法是组合方案）：

| 方案 | 来源 | 用途 |
|------|------|------|
| **LanceDB** | github.com/lancedb/lancedb | 列式存储+版本 |
| **Chroma** | github.com/chroma-core/chroma | 自动embedding function版本 |
| **Milvus+元数据** | github.com/milvus-io/milvus | 向量库+模型元数据 |

```typescript
interface EmbeddingVersionManagement {
  modelVersion: {
    modelName: string;             // 'text-embedding-3-small'
    embeddingHash: string;
    embeddingDims: number;
  };
  
  indexVersion: {
    indexName: string;
    indexType: 'HNSW' | 'IVF' | 'Flat';
    indexParams: Record<string, any>;
  };
  
  dataVersion: {
    sourceDatasetHash: string;
    chunkingStrategy: string;
  };
  
  compositeVersion: {
    modelVersion: string;
    indexVersion: string;
    dataVersion: string;
    compositeHash: string;
  };
}
```

---

## 十三、与其他V2文档的引用

```
V2_15 模型管理 集成：
├─ V2_42.PromptVersionManagement（新增）
├─ V2_42.ModelVersionManagement（新增）
├─ V2_42.EmbeddingVersionManagement（新增）
└─ V2_32 兜底降级（已有）
```

> 下一篇：[16_context_engineering.md](./16_context_engineering.md) - 支撑层6：上下文工程
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 工程化实践：[42_engineering_practices.md](./42_engineering_practices.md)
