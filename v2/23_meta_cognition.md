# 23 · 元认知（Meta-Cognition）

> 系统元能力1：让系统"看见自己"——自省、缺陷识别、推理监督。⭐ V2整合

---

## 一、定位

V2_23整合了V1的：
- V1_22_meta_cognition（核心部分）
- V1_29_reasoning_models的PRM/忠实性部分

V2明确元认知属于**系统元能力**（对内），而非任务能力。

---

## 二、元认知架构

```
┌──────────────────────────────────────────────┐
│         元认知知识（Meta-Knowledge）           │
│  - 自身能力边界                                │
│  - 已完成任务经验                              │
│  - 大模型缺陷知识                              │
└──────────────────────────────────────────────┘
                     ↕
┌──────────────────────────────────────────────┐
│        元认知监控（Meta-Monitoring）           │
│  - 推理过程监控                                │
│  - 决策合理性监控                              │
│  - 输出质量监控                                │
└──────────────────────────────────────────────┘
                     ↕
┌──────────────────────────────────────────────┐
│        元认知调节（Meta-Regulation）           │
│  - 计划调整                                    │
│  - 策略切换                                    │
│  - 求助决策                                    │
└──────────────────────────────────────────────┘
```

---

## 三、LLM缺陷识别

### 3.1 缺陷类型

```typescript
type LLMDefect = 
  | 'hallucination'           // 幻觉
  | 'knowledge_cutoff'        // 知识截止
  | 'context_overflow'        // 上下文溢出
  | 'reasoning_error'         // 推理错误
  | 'instruction_drift'       // 指令漂移
  | 'overconfidence'          // 过度自信
  | 'bias'                    // 偏见
  | 'lost_in_middle';         // 中部迷失
```

### 3.2 缺陷检测

```typescript
interface DefectDetection {
  // 自动检测
  detect(output: any, context: Context): DefectDetectionResult;
  
  // 检测方法
  methods: ('pattern' | 'consistency' | 'fact-check' | 'multi-model' | 'tool-verify')[];
}
```

### 3.3 缺陷缓解

```typescript
interface DefectMitigation {
  strategy: MitigationStrategy;
  fallback: FallbackStrategy;
  learning: LearningFromDefect;
}
```

---

## 四、模型差异察觉

```typescript
interface ModelDivergenceDetection {
  // 多模型对比
  compare(model1: ModelProfile, model2: ModelProfile, task: Task): DivergenceReport;
  
  // 差异类型
  divergenceType: 'factual' | 'reasoning' | 'style' | 'capability';
  
  // 建议
  recommendation: 'useA' | 'useB' | 'merge' | 'arbitrate';
}
```

---

## 五、全过程自省

### 5.1 思考阶段自省

```typescript
interface ThinkingReflection {
  isUnderstandingCorrect(): ConfidenceAssessment;
  hasReasoningGaps(): GapAnalysis;
  hasBias(): BiasCheck;
  isOverconfident(): CalibrationCheck;
  revise(): RevisedPlan;
}
```

### 5.2 计划阶段自省

```typescript
interface PlanningReflection {
  isPlanComplete(): CompletenessCheck;
  isPlanFeasible(): FeasibilityCheck;
  hasAlternatives(): AlternativesCheck;
  optimize(): OptimizedPlan;
}
```

### 5.3 执行阶段自省

```typescript
interface ExecutionReflection {
  isCurrentStepCorrect(): StepCheck;
  isOnTarget(): AlignmentCheck;
  hasAnomalies(): AnomalyCheck;
  continueOrAdjust(): Decision;
}
```

### 5.4 评估阶段自省

```typescript
interface EvaluationReflection {
  isGoalAchieved(): GoalAchievement;
  varianceAnalysis(): VarianceReport;
  lessonsLearned(): Lesson[];
  improvementSuggestions(): Suggestion[];
}
```

---

## 六、推理忠实性

### 6.1 忠实性问题

LLM的CoT可能不忠实于实际计算（Lanham et al. 2023）。

### 6.2 忠实性保障

```typescript
interface FaithfulnessGuarantee {
  alignment: {
    explicitReasoning: boolean;
    intermediateSteps: boolean;
    verifiableComputation: boolean;
  };
  
  verification: {
    internal: InternalCheck;
    external: ExternalVerification;
    counterfactual: CounterfactualCheck;
  };
}
```

---

## 七、PRM（过程奖励模型）

```typescript
interface ProcessRewardModel {
  // 步骤级监督
  evaluateStep(step: ReasoningStep, context: Context): StepEvaluation;
  
  // 应用
  application: {
    bestOfN: BestOfNConfig;
    stepGuidance: StepGuidance;
    adaptive: AdaptiveConfig;
  };
}
```

---

## 八、自省的实现

### 8.1 自省智能体

```typescript
interface MetaCognitionAgent {
  assessCapability(task: Task): CapabilityAssessment;
  superviseReasoning(reasoning: ReasoningTrace): SupervisionResult;
  evaluateDecision(decision: Decision): Evaluation;
  monitorExecution(execution: ExecutionState): MonitoringResult;
  comprehensiveReflect(context: ReflectionContext): ReflectionReport;
}
```

### 8.2 自省触发

- 时间触发（周期性）
- 事件触发（异常）
- 阈值触发（指标超限）
- 主动触发（自检）

---

## 九、自省的可观测性

```typescript
interface MetaCognitionMetrics {
  reflectionFrequency: number;
  reflectionAccuracy: number;
  defectPredictionAccuracy: number;
  improvementRate: number;
}
```

---

## 十、与V1的关系

V2_23整合了V1的：
- V1_22_meta_cognition → V2_23（核心）
- V1_29_reasoning_models的PRM/忠实性 → V2_23

**整合理由**：这些都属于"系统对自身认知的认知"，归类为系统元能力。

---

## 十一、总结

V2_23元认知是系统对自身认知能力的**自我审视**。

**关键特征**：
1. **缺陷识别**：识别LLM固有缺陷
2. **模型差异察觉**：察觉不同模型的差异
3. **全过程自省**：思考/计划/执行/评估
4. **忠实性保障**：推理与计算一致
5. **PRM验证**：步骤级质量评估

> 下一篇：[24_learning_system.md](./24_learning_system.md) - 学习系统

---

## 十一、元系统层的核心实现 ⭐ V2.3新增

V2_23元认知是V2_33多层经验传播体系中**L8元系统层**的核心实现：

### 11.1 元认知在多层体系中的角色

借鉴Constitutional AI的层次应用思想：

```typescript
interface MetaCognitionInMLEPS {
  // L8元系统层的核心
  L8_meta: {
    principleExtraction: '从L7监测中提炼原则';
    crossSystemReflection: '跨系统反思';
    ethicalImplication: '伦理含义';
  };
  
  // L8→L1的反馈应用
  topDownFeedback: {
    principlesToRules: '元原则 → 具体规则';
    principlesToPractices: '元原则 → 实践';
    principlesToBehaviors: '元原则 → 行为';
  };
  
  // L1→L8的升级触发
  bottomUpTrigger: {
    patternAbstraction: '抽象为原则';
    principleFormation: '形成新原则';
  };
}
```

### 11.2 跨层次反思模式

借鉴MetaGPT的反思机制：

```typescript
interface CrossLayerReflection {
  // 单层反思
  intraLayer: {
    selfReflection: '同层内反思';
    selfCriticism: '自我批评';
    selfImprovement: '自我改进';
  };
  
  // 跨层反思
  interLayer: {
    upwardReflection: '向上反思（L1→L8）';
    downwardReflection: '向下反思（L8→L1）';
    lateralReflection: '横向反思（同层之间）';
  };
  
  // 元反思
  metaReflection: {
    reflectionQuality: '反思方法本身的质量';
    reflectionImprovement: '反思方法的改进';
  };
}
```

### 11.3 反思的时机

```typescript
interface ReflectionTiming {
  // 周期性反思
  periodic: {
    dailyReflection: '每日反思';
    weeklyReflection: '每周反思';
    monthlyReflection: '每月反思';
  };
  
  // 事件触发反思
  eventTriggered: {
    onFailure: '失败时反思';
    onPatternShift: '模式变化时';
    onMilestone: '里程碑时';
  };
  
  // 异常触发反思
  abnormalTriggered: {
    onAnomaly: '异常检测触发';
    onDrift: '性能漂移触发';
    onUserFeedback: '用户反馈触发';
  };
}
```

### 11.4 反思的产出

```typescript
interface ReflectionOutputs {
  // 原则提炼
  principles: {
    newPrinciples: Principle[];
    updatedPrinciples: Principle[];
    deprecatedPrinciples: Principle[];
  };
  
  // 知识更新
  knowledgeUpdates: {
    addedKnowledge: Knowledge[];
    modifiedKnowledge: Knowledge[];
    removedKnowledge: Knowledge[];
  };
  
  // 行为调整
  behaviorAdjustments: {
    newBehaviors: Behavior[];
    modifiedBehaviors: Behavior[];
  };
  
  // 反馈传播
  feedbackPropagation: {
    toUser: '推送个人级反馈';
    toTeam: '推送团队级反馈';
    toSystem: '推送系统级反馈';
  };
}
```

**关键引用**：V2_33多层经验传播体系的L8层核心实现

> 下一篇：[24_learning_system.md](./24_learning_system.md) - 学习系统
> 关联：[33_multi_layer_experience_system.md](./33_multi_layer_experience_system.md)（L8元系统层的具体实现）
