# 07 · 需求识别（Requirement Identification）

> 核心能力之三：准确识别用户的真实需求。

---

## 一、能力定位

### 1.1 在二维矩阵中的位置

```
任务生命周期能力 → 需求识别 → V2_07 需求识别
```

**核心问题**：用户表面说的是什么，真正想要的是什么？

### 1.2 能力边界

**包含**：
- 显性需求识别
- 隐性需求推断
- 需求分类
- 需求澄清
- 需求优先级
- 需求确认
- 需求变更

**不包括**：
- 输入理解（V2_05）
- 思考推理（V2_06）
- 信息检索（V2_08）
- 任务执行（V2_09）

### 1.3 子能力清单

```
V2_07 需求识别
├─ 显性需求提取
├─ 隐性需求推断
├─ 需求分类
├─ 需求澄清
├─ 需求优先级
├─ 需求确认
├─ 需求变更管理
└─ 需求转化
```

---

## 二、需求的层次模型

### 2.1 显性与隐性

```typescript
interface UserRequirement {
  // 显性需求（用户明确说出的）
  explicit: {
    statement: string;
    measurable: boolean;
    priority: 'must' | 'should' | 'could';
  };
  
  // 隐性需求（用户未明说但需要的）
  implicit: {
    inferred: string[];
    source: 'context' | 'history' | 'domain' | 'user-profile';
    confidence: number;
  };
  
  // 真实需求（用户真正想要的）
  real: {
    underlying: string;
    rationale: string;
  };
  
  // 表面需求（用户以为想要的）
  surface: {
    appearance: string;
    mayNotSatisfy: boolean;
  };
}
```

### 2.2 需求层次（基于马斯洛）

```typescript
interface RequirementLevel {
  // 基础需求：完成任务
  basic: 'function-complete' | 'task-done';
  
  // 体验需求：过程愉快
  experience: 'easy-to-use' | 'responsive' | 'pleasant';
  
  // 价值需求：真正有帮助
  value: 'solves-real-problem' | 'saves-time' | 'improves-outcome';
  
  // 情感需求：被理解
  emotional: 'understood' | 'respected' | 'supported';
  
  // 成长需求：自我提升
  growth: 'learns-something' | 'develops-skill' | 'empowers';
}
```

---

## 三、需求分类

### 3.1 用户诉求分类

```typescript
type UserAppeal = 
  // 查询类
  | 'information-query'      // 信息查询
  | 'fact-verification'      // 事实核查
  | 'definition-explanation' // 定义解释
  | 'comparison-analysis'    // 对比分析
  
  // 任务类
  | 'task-execution'         // 任务执行
  | 'task-automation'        // 自动化
  | 'task-coordination'      // 协调多个任务
  
  // 创作类
  | 'creative-content'       // 创意内容
  | 'writing-drafting'       // 写作起草
  | 'design-creation'        // 设计创作
  | 'media-production'       // 媒体制作
  
  // 学习类
  | 'knowledge-learning'     // 知识学习
  | 'skill-training'         // 技能培训
  | 'concept-understanding'  // 概念理解
  
  // 决策类
  | 'decision-support'       // 决策支持
  | 'option-analysis'        // 选项分析
  | 'risk-assessment'        // 风险评估
  
  // 情感类
  | 'emotional-support'      // 情感支持
  | 'companionship'          // 陪伴
  | 'motivation'             // 激励
  
  // 协作类
  | 'collaboration'          // 协作
  | 'communication'          // 沟通
  | 'mediation';             // 调解
```

### 3.2 分类决策

```typescript
interface RequirementClassification {
  // 主要诉求
  primary: UserAppeal;
  
  // 次要诉求
  secondary: UserAppeal[];
  
  // 置信度
  confidence: number;
  
  // 多诉求处理
  multiAppealHandling: 'sequential' | 'parallel' | 'prioritized';
}
```

---

## 四、需求澄清

### 4.1 何时澄清

```typescript
interface ClarificationTriggers {
  // 关键信息缺失
  missingCritical: boolean;
  
  // 多重解读可能
  multipleInterpretations: boolean;
  
  // 高风险决策
  highRisk: boolean;
  
  // 用户偏好未知
  unknownPreferences: boolean;
  
  // 资源承诺
  resourceCommitment: boolean;
}
```

### 4.2 澄清策略

```typescript
type ClarificationStrategy = 
  | 'direct-question'        // 直接提问
  | 'multiple-choice'        // 多选
  | 'default-proceed'        // 默认推进
  | 'example-clarify'        // 示例对比
  | 'progressive-disclose';  // 渐进披露
```

### 4.3 澄清的成本效益

```typescript
interface ClarificationTradeoff {
  // 澄清成本（用户的时间、注意力）
  cost: number;
  
  // 澄清收益（避免错误）
  benefit: number;
  
  // 决策
  decision: 'clarify' | 'proceed';
  
  // 默认假设
  defaultAssumption?: string;
}
```

---

## 五、需求优先级

### 5.1 MoSCoW优先级

```typescript
interface RequirementPriority {
  // Must have：必须有
  must: Requirement[];
  
  // Should have：应该有
  should: Requirement[];
  
  // Could have：可以有
  could: Requirement[];
  
  // Won't have：暂不做
  wont: Requirement[];
}
```

### 5.2 优先级决策

```typescript
interface PriorityDecision {
  // 用户指定优先级
  userSpecified: PriorityLevel;
  
  // 系统推断优先级
  systemInferred: PriorityLevel;
  
  // 风险评估
  risk: RiskLevel;
  
  // 最终优先级
  final: PriorityLevel;
  
  // 理由
  rationale: string;
}
```

---

## 六、需求确认

### 6.1 确认机制

```typescript
interface RequirementConfirmation {
  // 显式确认
  explicit: {
    summary: string;
    userApproved: boolean;
  };
  
  // 隐式确认
  implicit: {
    proceedSignal: boolean;
    clarificationAsked: boolean;
  };
  
  // 确认后处理
  proceed: {
    toNextPhase: string;
    recorded: boolean;
  };
}
```

### 6.2 确认的展示

```typescript
interface ConfirmationDisplay {
  // 简洁确认
  concise: string;
  
  // 详细确认
  detailed: {
    what: string;
    why: string;
    how: string;
    alternatives: string[];
  };
  
  // 风险提示
  risks: string[];
  
  // 期望管理
  expectations: string;
}
```

---

## 七、需求变更管理

### 7.1 变更处理

```typescript
interface RequirementChange {
  // 变更检测
  detection: {
    newInput: InputData;
    changes: RequirementDelta[];
  };
  
  // 变更评估
  evaluation: {
    impact: 'low' | 'medium' | 'high';
    cost: number;
    time: number;
  };
  
  // 变更决策
  decision: 'accept' | 'reject' | 'merge' | 'defer';
  
  // 变更实施
  implementation: ChangePlan;
}
```

---

## 八、需求转化的输出

### 8.1 结构化需求

```typescript
interface StructuredRequirement {
  // 需求ID
  id: string;
  
  // 类型
  type: UserAppeal;
  
  // 描述
  description: string;
  
  // 验收标准
  acceptanceCriteria: Criterion[];
  
  // 约束
  constraints: Constraint[];
  
  // 优先级
  priority: PriorityLevel;
  
  // 估算
  estimate: {
    effort: number;
    duration: number;
    cost: number;
    complexity: ComplexityLevel;
  };
  
  // 依赖
  dependencies: Requirement[];
}
```

### 8.2 任务规格

```typescript
interface TaskSpecification {
  // 来源需求
  requirements: StructuredRequirement[];
  
  // 任务边界
  scope: {
    included: string[];
    excluded: string[];
  };
  
  // 验收标准
  acceptance: AcceptanceCriteria;
  
  // 交付物
  deliverables: Deliverable[];
}
```

---

## 九、与其他能力的关系

### 9.1 上游

```
V2_07 需求识别 依赖：
├─ V2_05 输入理解（结构化输入）
├─ V2_06 多维思考（推理）
├─ V2_13 记忆知识（用户历史）
└─ V2_18 用户关系（用户偏好）
```

### 9.2 下游

```
V2_07 需求识别 输出到：
├─ V2_08 信息检索（基于需求）
├─ V2_09 任务执行（基于需求）
└─ V2_10 过程管控（基于需求）
```

---

## 十、评估

### 10.1 评估维度

```typescript
interface RequirementIdentificationEvaluation {
  // 准确性
  accuracy: {
    explicitAccuracy: number;
    implicitAccuracy: number;
    classificationAccuracy: number;
  };
  
  // 完整性
  completeness: {
    realNeedsCoverage: number;
    implicitNeedsDiscovery: number;
  };
  
  // 效率
  efficiency: {
    clarificationCount: number;
    timeToIdentify: number;
  };
  
  // 用户满意度
  userSatisfaction: number;
}
```

---

## 十一、总结

V2_07需求识别是从"理解输入"到"完成任务"的关键桥梁。

**关键特征**：
1. **显性vs隐性**：识别用户未说出口的需求
2. **分类清晰**：准确归类用户诉求
3. **澄清有效**：在合适时机澄清
4. **优先级合理**：合理安排需求
5. **变更管理**：应对需求变化

> 下一篇：[08_information_retrieval.md](./08_information_retrieval.md) - 核心能力4：信息检索
