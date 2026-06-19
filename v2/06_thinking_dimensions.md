# 06 · 多维度思考（Thinking Dimensions）

> 核心能力之二：从多个维度思考问题——逻辑、价值、情感、伦理、美学、常识、类比、因果等。

---

## 一、能力定位

### 1.1 在二维矩阵中的位置

```
任务生命周期能力 → 思考 → V2_06 多维度思考
```

**核心问题**：系统能从哪些维度思考？每个维度的思考方式是什么？

### 1.2 能力边界

**包含**：
- 多种思维维度（逻辑、价值、情感、伦理、美学、常识、类比、因果）
- 推理技术（CoT、ToT、GoT、ReAct、Reflexion等）
- 反思机制
- 推理技术选择
- 不确定性表达
- 推理质量评估

**不包括**（由其他能力负责）：
- 元认知（自省、缺陷识别、推理忠实性）→ V2_23
- 模型本身的能力（V2_15）
- 任务规划与分解 → V2_09
- 信息检索 → V2_08

### 1.3 子能力清单

```
V2_06 多维度思考
├─ 思维维度（10+种）
│  ├─ 逻辑推理（演绎、归纳、溯因）
│  ├─ 价值判断
│  ├─ 情感智能
│  ├─ 伦理推理
│  ├─ 美学判断
│  ├─ 常识推理
│  ├─ 类比推理
│  ├─ 因果推理
│  ├─ 概率推理
│  └─ 反事实推理
├─ 推理技术
│  ├─ CoT / Zero-shot CoT
│  ├─ ToT (Tree of Thoughts)
│  ├─ GoT (Graph of Thoughts)
│  ├─ ReAct (Reasoning + Acting)
│  ├─ Reflexion
│  ├─ Self-Refine
│  ├─ Self-RAG
│  ├─ CRITIC
│  ├─ Constitutional AI
│  ├─ Extended Thinking
│  └─ MCTS/LATS
├─ 反思机制
├─ 推理技术选择
├─ 不确定性表达
└─ 推理质量评估
```

---

## 二、思维维度

### 2.1 逻辑推理

```typescript
interface LogicalReasoning {
  // 演绎推理：从一般到特殊
  deductive: {
    premise: Premise[];
    conclusion: Conclusion;
    validity: boolean;
  };
  
  // 归纳推理：从特殊到一般
  inductive: {
    observations: Observation[];
    generalization: Generalization;
    confidence: number;
  };
  
  // 溯因推理：从结果推断最佳解释
  abductive: {
    observation: Observation;
    explanations: Explanation[];
    bestExplanation: Explanation;
  };
}
```

### 2.2 价值判断

```typescript
interface ValueJudgment {
  // 价值观
  values: Value[];
  
  // 价值冲突
  conflicts: ValueConflict[];
  
  // 价值排序
  ranking: ValueRanking;
  
  // 决策
  decision: ValueBasedDecision;
  
  // 权衡
  tradeoffs: Tradeoff[];
}
```

### 2.3 情感智能

> 从V1_32整合

```typescript
interface EmotionalIntelligence {
  // 情感识别
  recognition: {
    selfEmotion: Emotion;
    otherEmotion: Emotion;
    intensity: number;
  };
  
  // 情感理解
  understanding: {
    cause: string;
    legitimacy: boolean;
    intensity: 'appropriate' | 'too-strong' | 'too-mild';
  };
  
  // 情感调节
  regulation: {
    strategy: RegulationStrategy;
    response: 'amplify' | 'suppress' | 'maintain';
  };
  
  // 共情
  empathy: {
    cognitive: number;
    affective: number;
    compassionate: number;
  };
  
  // 社交智能
  social: {
    communicationStyle: StyleAdaptation;
    relationshipManagement: RelationshipAction;
  };
}
```

### 2.4 伦理推理

```typescript
interface EthicalReasoning {
  // 伦理原则
  principles: EthicalPrinciple[];
  
  // 伦理框架
  frameworks: {
    utilitarian: UtilitarianAnalysis;
    deontological: DeontologicalAnalysis;
    virtue: VirtueAnalysis;
    care: CareEthicsAnalysis;
  };
  
  // 伦理评估
  assessment: {
    ethicalRisk: RiskLevel;
    stakeholders: Stakeholder[];
    impacts: Impact[];
  };
  
  // 决策
  decision: EthicalDecision;
}
```

### 2.5 美学判断

```typescript
interface AestheticJudgment {
  // 美学原则
  principles: AestheticPrinciple[];
  
  // 评估维度
  dimensions: {
    beauty: number;
    elegance: number;
    harmony: number;
    originality: number;
    expressiveness: number;
  };
  
  // 文化敏感性
  culturalContext: CulturalAesthetic[];
  
  // 判断
  judgment: AestheticEvaluation;
}
```

### 2.6 常识推理

```typescript
interface CommonsenseReasoning {
  // 常识库
  knowledge: CommonsenseKnowledge;
  
  // 物理常识
  physical: PhysicalKnowledge;
  
  // 社会常识
  social: SocialKnowledge;
  
  // 时间常识
  temporal: TemporalKnowledge;
  
  // 因果常识
  causal: CausalKnowledge;
  
  // 推理
  reasoning: CommonsenseInference;
}
```

### 2.7 类比推理

```typescript
interface AnalogicalReasoning {
  // 源域
  source: Domain;
  
  // 目标域
  target: Domain;
  
  // 结构映射
  mapping: {
    correspondences: Correspondence[];
    structure: SharedStructure;
  };
  
  // 类比推断
  inference: {
    transferred: Property[];
    confidence: number;
    limitations: Limitation[];
  };
}
```

### 2.8 因果推理

```typescript
interface CausalReasoning {
  // 因果图
  causalGraph: CausalGraph;
  
  // 因果识别
  identification: {
    causes: Cause[];
    effects: Effect[];
    confounders: Confounder[];
    mediators: Mediator[];
  };
  
  // 因果推断
  inference: {
    type: 'observation' | 'intervention' | 'counterfactual';
    result: Inference;
  };
  
  // 干预
  intervention: {
    action: Action;
    predictedEffects: Effect[];
  };
}
```

### 2.9 概率推理

```typescript
interface ProbabilisticReasoning {
  // 先验
  prior: Distribution;
  
  // 证据
  evidence: Evidence[];
  
  // 后验
  posterior: Distribution;
  
  // 不确定性
  uncertainty: {
    aleatory: number;        // 随机不确定性
    epistemic: number;       // 认知不确定性
  };
}
```

### 2.10 反事实推理

```typescript
interface CounterfactualReasoning {
  // 事实
  fact: Scenario;
  
  // 反事实假设
  counterfactual: Hypothesis;
  
  // 反事实推理
  reasoning: {
    alteredCauses: Cause[];
    predictedOutcomes: Outcome[];
  };
  
  // 洞察
  insights: CounterfactualInsight[];
}
```

---

## 三、推理技术

### 3.1 思维链（Chain-of-Thought）

```typescript
interface ChainOfThought {
  // CoT类型
  type: 'zero-shot' | 'few-shot' | 'auto' | 'complex';
  
  // 推理步骤
  steps: ReasoningStep[];
  
  // 步骤间依赖
  dependencies: StepDependency[];
  
  // 验证
  verification: StepVerification[];
  
  // 忠实性（Faithfulness）
  faithfulness: {
    // CoT是否反映真实计算
    isFaithful: boolean;
    
    // 干预测试
    interventionTest: boolean;
    
    // 因果中介分析
    causalMediation: CausalMediation;
  };
}
```

### 3.2 思维树（Tree of Thoughts）

```typescript
interface TreeOfThoughts {
  // 树结构
  tree: {
    root: ThoughtNode;
    branches: ThoughtNode[];
  };
  
  // 搜索算法
  search: 'BFS' | 'DFS' | 'A*' | 'Beam';
  
  // 评估
  evaluation: {
    selfEvaluation: ThoughtEvaluation;
    voteCount: number;
  };
  
  // 剪枝
  pruning: {
    threshold: number;
    strategy: 'confidence' | 'consensus' | 'value';
  };
}
```

### 3.3 思维图（Graph of Thoughts）

```typescript
interface GraphOfThoughts {
  // 图结构（任意拓扑）
  graph: {
    nodes: ThoughtNode[];
    edges: ThoughtEdge[];
  };
  
  // 操作
  operations: ('aggregate' | 'refine' | 'generate' | 'score')[];
  
  // 反馈循环
  feedbackLoops: FeedbackLoop[];
}
```

### 3.4 ReAct（推理+行动）

```typescript
interface ReAct {
  // 推理步骤
  thought: string;
  
  // 行动
  action: Action;
  
  // 观察
  observation: Observation;
  
  // 循环
  cycle: {
    iterations: number;
    maxIterations: number;
    terminationCondition: TerminationCondition;
  };
}
```

### 3.5 Reflexion（言语强化学习）

```typescript
interface Reflexion {
  // 失败经验
  failure: Experience;
  
  // 言语反思
  verbalReflection: string;
  
  // 反思存储
  storage: EpisodicMemory;
  
  // 重试
  retry: {
    strategy: RetryStrategy;
    improvement: Improvement;
  };
}
```

### 3.6 Extended Thinking

```typescript
interface ExtendedThinking {
  // 思考预算
  budget: {
    maxTokens: number;
    temperature: number;
  };
  
  // 多分支思考
  branches: ThinkingBranch[];
  
  // 选择与综合
  selection: {
    strategy: 'best' | 'majority' | 'weighted' | 'meta';
    selectedIndex: number;
  };
}
```

### 3.7 MCTS over LLM（LATS/RAP/MCTSr）

```typescript
interface MCTSReasoning {
  // 搜索
  search: {
    iterations: number;
    explorationConstant: number;
    maxDepth: number;
  };
  
  // 树
  tree: MCTSNode[];
  
  // 评估（可使用PRM）
  evaluator: ReasoningEvaluator;
  
  // 选择
  selection: 'UCB1' | 'PUCT' | 'Thompson';
}
```

### 3.8 Constitutional AI

```typescript
interface ConstitutionalAI {
  // 宪法原则
  constitution: Principle[];
  
  // 自我批评
  selfCritique: {
    principleSet: string[];
    critique: string;
  };
  
  // 自我修订
  selfRevision: {
    revision: string;
    iterations: number;
  };
}
```

### 3.9 其他推理技术

```typescript
type ReasoningTechnique = 
  | 'cot'              // Chain-of-Thought
  | 'tot'              // Tree of Thoughts
  | 'got'              // Graph of Thoughts
  | 'aot'              // Algorithm of Thoughts
  | 'fot'              // Forest of Thoughts
  | 'bot'              // Buffer of Thoughts
  | 'mcts'             // MCTS/LATS/RAP
  | 'react'            // Reasoning + Acting
  | 'reflexion'        // 言语反思
  | 'self-refine'      // 自我迭代优化
  | 'self-rag'         // 自反思检索
  | 'critic'           // 工具增强批评
  | 'constitutional'   // 宪法式
  | 'extended'         // 扩展思考
  | 'self-consistency' // 自一致性
  | 'least-to-most'    // 由浅入深
  | 'decomposition'    // 任务分解
  | 'step-back';       // 后退一步
```

---

## 四、推理技术选择

### 4.1 选择策略

```typescript
interface ReasoningTechniqueSelection {
  // 任务特征
  taskFeatures: {
    complexity: 'simple' | 'medium' | 'complex' | 'very-complex';
    domain: string;
    criticality: 'low' | 'medium' | 'high';
    timeConstraint?: number;
  };
  
  // 模型特征
  modelFeatures: {
    supportsExtendedThinking: boolean;
    supportsToolUse: boolean;
    contextWindow: number;
  };
  
  // 选择结果
  selected: ReasoningTechnique;
  
  // 预算分配
  budget: ReasoningBudget;
  
  // 选择理由
  rationale: string;
}
```

### 4.2 选择规则

| 任务 | 推荐技术 | 理由 |
|------|---------|------|
| 简单事实查询 | 直接回答 | CoT过度 |
| 中等推理 | CoT + Self-Consistency | 平衡 |
| 复杂数学 | ToT + MCTS + PRM | 需要搜索 |
| 代码生成 | CoT + Reflexion | 错误修正 |
| 多步规划 | Decomposition + Least-to-Most | 分解 |
| 创造性任务 | Self-Refine | 迭代优化 |
| 高风险决策 | 多技术融合 + 人工 | 可靠 |

### 4.3 自适应推理

```typescript
interface AdaptiveReasoning {
  // 根据难度调整
  difficultyAdjustment: boolean;
  
  // 根据时间调整
  timeAdjustment: boolean;
  
  // 根据结果调整
  resultBasedAdjustment: boolean;
  
  // 多技术融合
  multiTechnique: boolean;
}
```

---

## 五、反思机制

### 5.1 反思的层次

```typescript
interface Reflection {
  // 任务反思
  task: {
    goalAchieved: boolean;
    qualityScore: number;
    variance: Variance;
  };
  
  // 决策反思
  decision: {
    decisionQuality: number;
    alternatives: Alternative[];
    regret: Regret;
  };
  
  // 推理反思
  reasoning: {
    reasoningQuality: number;
    faithfulnessIssue: boolean;
    improvement: string;
  };
  
  // 元反思
  meta: {
    reflectionQuality: number;
    improvementOfReflection: string;
  };
}
```

### 5.2 反思技术

```typescript
type ReflectionTechnique = 
  | 'self-critique'         // 自我批评
  | 'multi-perspective'     // 多视角
  | 'counterfactual'        // 反事实
  | 'comparative'           // 对比
  | 'constitutional';       // 宪法式
```

---

## 六、不确定性表达

### 6.1 不确定性来源

```typescript
interface Uncertainty {
  // 模型不确定性
  model: {
    aleatoric: number;       // 数据固有
    epistemic: number;      // 模型认知
  };
  
  // 推理不确定性
  reasoning: {
    multiStep: number;
    approximation: number;
  };
  
  // 知识不确定性
  knowledge: {
    knownKnown: Confidence;
    knownUnknown: Awareness;
    unknownUnknown: Acknowledgment;
  };
}
```

### 6.2 表达方式

```typescript
interface UncertaintyExpression {
  // 数值表达
  numerical: number;          // 0-1
  
  // 分类表达
  categorical: 'certain' | 'high' | 'medium' | 'low' | 'speculative';
  
  // 文字表达
  verbal: string;             // "我不太确定"
  
  // 行动倾向
  action: 'proceed' | 'verify' | 'ask' | 'defer';
}
```

---

## 七、推理质量评估

### 7.1 评估维度

```typescript
interface ReasoningQuality {
  // 正确性
  correctness: number;
  
  // 忠实性（推理与计算一致）
  faithfulness: number;
  
  // 完整性
  completeness: number;
  
  // 一致性
  consistency: number;
  
  // 效率
  efficiency: {
    tokens: number;
    time: number;
    steps: number;
  };
}
```

### 7.2 评估方法

- PRM（过程奖励模型）
- Critic模型
- 一致性检查（多次推理）
- 工具验证
- 人类评估

---

## 八、思考能力智能体

```typescript
interface ThinkingAgent {
  // 维度思考
  thinkInDimension(dimension: ThinkingDimension, input: any): ThinkingResult;
  
  // 技术推理
  reasonWithTechnique(technique: ReasoningTechnique, problem: Problem): ReasoningResult;
  
  // 反思
  reflect(outcome: Outcome): Reflection;
  
  // 评估
  assessQuality(reasoning: Reasoning): QualityAssessment;
  
  // 选择
  selectTechnique(task: Task): ReasoningTechnique;
}
```

---

## 九、与其他能力的关系

### 9.1 上游

```
V2_06 思考 依赖：
├─ V2_05 输入理解（输入已结构化）
├─ V2_15 模型管理（推理模型）
├─ V2_13 记忆与知识（知识库）
└─ V2_23 元认知（推理监督）
```

### 9.2 下游

```
V2_06 思考 输出给：
├─ V2_07 需求识别（基于思考）
├─ V2_08 信息检索（基于思考的查询）
└─ V2_09 任务执行（基于思考的计划）
```

### 9.3 与元认知的协作

```
V2_06 思考 与 V2_23 元认知：
- V2_06产生思考
- V2_23监督思考（忠实性、合理性）
- V2_23反馈给V2_06改进
```

---

## 十、总结

V2_06多维度思考是任务生命周期的**核心智能**，让系统能从多个角度思考问题。

**关键特征**：
1. **多维度**：逻辑、价值、情感、伦理、美学、常识、类比、因果等
2. **多技术**：CoT、ToT、GoT、ReAct、Reflexion、Constitutional等
3. **自适应**：根据任务选择合适的维度和技术
4. **可反思**：执行中持续反思
5. **不确定性**：明确表达不确定性

**与V1的关系**：
- V1_07 cognition_layer的推理部分 → V2_06
- V1_22 meta_cognition的自省部分 → V2_06（部分）和V2_23
- V1_29 reasoning_models → V2_06 ⭐
- V1_32 emotional_intelligence → V2_06 ⭐

**整合成果**：4个V1文档整合到1个V2文档，能力完整，无重复。

## 十一、兜底降级引用 ⭐ V2_32

V2_06多维思考的弹性能力依赖V2_32：

```typescript
interface ThinkingResilience {
  // 推理失败兜底
  reasoningFailureFallback: {
    simpleReasoning: 'V2_32.SimpleReasoning';
    heuristic: 'V2_32.Heuristic';
    acknowledgeUncertainty: 'V2_32.AcknowledgeUnknown';
  };
  
  // 推理超时兜底
  reasoningTimeoutFallback: {
    partialResult: 'V2_32.PartialResult';
    notifyIncomplete: 'V2_32.NotifyIncomplete';
  };
  
  // 多技术融合失败
  multiTechniqueFailureFallback: {
    singleTechnique: 'V2_32.SingleTechnique';
    basicCoT: 'V2_32.BasicCoT';
  };
  
  // 推理深度控制
  reasoningBudgetControl: {
    budgetExceeded: 'V2_32.ReduceDepth';
    qualityInsufficient: 'V2_32.IncreaseDepth';
  };
}
```

**关键引用**：V2_32 第十一章"各能力的兜底-多维思考兜底"

> 下一篇：[07_requirement_identification.md](./07_requirement_identification.md) - 核心能力3：需求识别
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十二、推理引擎深度设计 ⭐ V2.4新增

借鉴OpenAI PRM (Lightman 2023)、o1/R1、Anthropic Extended Thinking (Claude 3.7+)、Lanham 2023 CoT忠实性研究、ERASER、MCTS over LLM (LATS/RAP/MCTSr)的深度设计：

### 12.1 推理忠实性保障

Lanham 2023 (Anthropic) 发现CoT经常不忠实于实际计算：

```typescript
interface ReasoningFaithfulness {
  // 显式推理
  explicitReasoning: {
    required: boolean;
    format: 'cot' | 'tot' | 'structured';
  };
  
  // 中间步骤验证
  intermediateVerification: {
    verifyEachStep: boolean;
    prm: ProcessRewardModel;
  };
  
  // 因果中介分析（参考ERASER）
  causalMediation: {
    enabled: boolean;
    measureInfluence: boolean;
  };
  
  // 干预测试（离线）
  interventionTest: {
    enabled: boolean;
    measureFaithfulness: boolean;
  };
}
```

### 12.2 推理预算管理

借鉴Extended Thinking (Claude 3.7+, DeepSeek R1)：

```typescript
interface ReasoningBudget {
  thinking: {
    maxTokens: number;
    minTokens: number;
    temperature: number;
  };
  
  // 思考预算与响应预算分离
  separation: {
    thinkingTokens: number;
    responseTokens: number;
  };
  
  // 自适应预算
  adaptive: {
    enabled: boolean;
    expansionRules: ExpansionRule[];
    contractionRules: ContractionRule[];
  };
  
  // 多分支思考
  multiBranch: {
    enabled: boolean;
    selectionStrategy: 'best' | 'majority' | 'weighted' | 'meta';
  };
}
```

### 12.3 PRM集成

借鉴Lightman 2023 (OpenAI PRM800K) 和 Math-Shepherd (Wang 2024, ICLR)：

```typescript
interface ProcessRewardModel {
  // 步骤评分
  stepScoring: {
    correctness: number;
    progress: number;
    confidence: number;
  };
  
  // 应用
  application: {
    bestOfN: {
      sampleSize: number;
      selectionStrategy: 'prm-best' | 'majority';
    };
    beamSearch: {
      beamWidth: number;
      threshold: number;
    };
    adaptive: {
      backtrackOnLowScore: boolean;
    };
  };
  
  // 训练数据
  training: {
    humanAnnotated: 'PRM800K';
    autoAnnotated: 'Math-Shepherd Monte Carlo';
    openDatasets: 'Skywork-PRM, Qwen-PRM';
  };
}
```

### 12.4 MCTS推理架构

借鉴LATS, RAP, MCTSr：

```typescript
interface MCTSReasoning {
  search: {
    iterations: number;
    explorationConstant: number;
    maxDepth: number;
    timeLimit: number;
  };
  
  llmAsPolicy: (state: State) => Action[];
  llmAsEvaluator: (state: State) => number;
  
  tree: MCTSNode[];
  
  output: {
    bestPath: Path;
    confidence: number;
  };
}
```

**关键引用**：V2_34 深度分析 - 推理引擎

> 下一篇：[07_requirement_identification.md](./07_requirement_identification.md) - 核心能力3：需求识别
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 深度分析：[34_deep_design_analysis.md](./34_deep_design_analysis.md)
