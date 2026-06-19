# 18 · 用户关系（User Relationship）

> 交互能力2：与用户建立长期关系——用户画像、自主性调节、信任建立。

---

## 一、定位

V2_18从V1_18_user_interaction中分离出来，专注于**用户关系建模**而非交互技术。

---

## 二、用户画像

### 2.1 完整用户画像

```typescript
interface UserProfile {
  id: string;
  
  // 基础属性
  basic: {
    communicationStyle: 'formal' | 'casual' | 'mixed';
    decisionStyle: 'analytical' | 'intuitive' | 'collaborative' | 'directive';
    informationNeed: 'minimal' | 'moderate' | 'detailed' | 'comprehensive';
    riskTolerance: 'conservative' | 'moderate' | 'aggressive';
  };
  
  // 偏好
  preferences: {
    responseLength: 'concise' | 'moderate' | 'detailed';
    language: 'simple' | 'technical' | 'academic';
    tone: 'professional' | 'friendly' | 'casual';
    formatPreference: FormatPreference;
  };
  
  // 大五人格
  personality: BigFivePersonality;
  
  // 情绪特征
  emotional: {
    baseline: EmotionBaseline;
    triggers: EmotionalTrigger[];
    regulation: EmotionRegulation;
  };
  
  // 学习风格
  learning: {
    style: 'visual' | 'auditory' | 'reading' | 'kinesthetic';
    pace: 'slow' | 'moderate' | 'fast';
    depth: 'surface' | 'deep';
  };
  
  // 历史
  history: {
    totalInteractions: number;
    lastInteraction: Date;
    commonTasks: TaskType[];
    successfulStrategies: Strategy[];
  };
}
```

### 2.2 大五人格

```typescript
interface BigFivePersonality {
  openness: number;            // 开放性
  conscientiousness: number;   // 尽责性
  extraversion: number;        // 外向性
  agreeableness: number;        // 宜人性
  neuroticism: number;          // 神经质
}
```

---

## 三、关系建模

### 3.1 关系阶段

```typescript
type RelationshipStage = 
  | 'new'                    // 新关系
  | 'developing'             // 发展中
  | 'established'            // 已建立
  | 'deep'                   // 深度
  | 'straining';             // 紧张
```

### 3.2 信任建立

```typescript
interface TrustBuilding {
  // 信任水平
  trust: {
    overall: number;
    domains: Record<string, number>;    // 不同领域的信任
    history: TrustEvent[];
  };
  
  // 信任建立策略
  strategies: {
    competence: CompetenceDemonstration;
    benevolence: BenevolenceSignaling;
    integrity: IntegrityMaintenance;
    predictability: PredictableBehavior;
  };
  
  // 信任修复
  repair: {
    detection: TrustDamageDetection;
    apology: ApologyStrategy;
    compensation: CompensationStrategy;
  };
}
```

---

## 四、5级自主性调节

### 4.1 自主性等级

```
Level 0 · 完全人工（Manual）
   ↑ AI仅提供信息
Level 1 · 建议模式（Advisory）
   ↑ AI建议，人类决策
Level 2 · 协作模式（Collaborative）
   ↑ 关键决策人工，其余AI
Level 3 · 受控自主（Supervised）
   ↑ AI执行，重大决策确认
Level 4 · 完全自主（Full Autonomous）
   ↑ AI独立执行，定期汇报
```

### 4.2 自主性配置

```typescript
interface AutonomyConfig {
  level: AutonomyLevel;
  
  // 维度配置
  dimensions: {
    planning: AutonomyLevel;
    execution: AutonomyLevel;
    toolUse: AutonomyLevel;
    decision: AutonomyLevel;
  };
  
  // 决策点
  confirmationPoints: string[];
  
  // 升级条件
  escalationConditions: Condition[];
  
  // 通知频率
  reportingFrequency: 'immediate' | 'milestone' | 'periodic';
}
```

### 4.3 动态自主性调整

基于：
- 信任水平
- 历史表现
- 任务风险
- 用户偏好

---

## 五、用户记忆

### 5.1 用户级记忆

```typescript
interface UserMemory {
  // 显式记忆
  explicit: {
    facts: Fact[];
    preferences: Preference[];
    relationships: Relationship[];
  };
  
  // 隐式记忆
  implicit: {
    behaviorPatterns: BehaviorPattern[];
    commonTasks: TaskPattern[];
    interactionStyle: InteractionStyle;
  };
  
  // 情景记忆
  episodic: {
    pastInteractions: PastInteraction[];
    successfulStrategies: Strategy[];
    lessonsLearned: string[];
  };
}
```

### 5.2 跨会话连续性

```typescript
interface CrossSessionContinuity {
  // 用户识别
  userRecognized: boolean;
  
  // 上下文保持
  contextPreserved: boolean;
  
  // 偏好调用
  preferencesRecalled: boolean;
  
  // 历史连续
  historyContinuity: boolean;
}
```

---

## 六、用户反馈循环

```typescript
interface UserFeedbackLoop {
  // 反馈采集
  collect: {
    explicit: ExplicitFeedback;
    implicit: ImplicitFeedback;
  };
  
  // 反馈处理
  process: {
    attribution: FeedbackAttribution;
    aggregation: FeedbackAggregation;
  };
  
  // 反馈应用
  apply: {
    adjustProfile: void;
    adjustBehavior: void;
    learnPreferences: void;
  };
}
```

---

## 七、个性化

### 7.1 内容个性化

```typescript
interface ContentPersonalization {
  style: StyleAdjustment;
  depth: DepthAdjustment;
  examples: ExampleSelection;
  
  // 基于画像
  adapt(profile: UserProfile): PersonalizedContent;
}
```

### 7.2 交互个性化

```typescript
interface InteractionPersonalization {
  communicationStyle: StyleAdaptation;
  notificationFrequency: FrequencyAdjustment;
  autonomyLevel: AutonomyAdjustment;
  
  // 适应用户
  adapt(profile: UserProfile): PersonalizedInteraction;
}
```

---

## 八、关系管理

### 8.1 关系维护

```typescript
interface RelationshipMaintenance {
  // 主动联系
  proactive: {
    checkIn: boolean;
    followUp: boolean;
    celebrate: boolean;
  };
  
  // 关心
  care: {
    wellbeingCheck: boolean;
    preferenceEvolution: boolean;
  };
  
  // 庆祝里程碑
  milestones: {
    detection: boolean;
    celebration: CelebrationStrategy;
  };
}
```

### 8.2 关系修复

```typescript
interface RelationshipRepair {
  // 检测
  detection: {
    trustDamageDetection: boolean;
    satisfactionDrop: boolean;
  };
  
  // 修复
  repair: {
    acknowledgment: boolean;
    apology: ApologyStrategy;
    improvementPlan: ImprovementPlan;
  };
}
```

---

## 九、与其他能力的关系

```
V2_18 用户关系 依赖：
├─ V2_05 输入理解（理解用户）
├─ V2_13 记忆知识（用户历史）
├─ V2_17 交互范式（交互历史）
└─ V2_15 模型管理（个性化模型）
```

---

## 十、隐私与边界

```typescript
interface UserRelationshipPrivacy {
  // 数据最小化
  dataMinimization: boolean;
  
  // 用户控制
  userControl: {
    viewData: boolean;
    editData: boolean;
    deleteData: boolean;
  };
  
  // 边界
  boundaries: {
    notTherapist: boolean;
    notMedicalAdvisor: boolean;
    professionalReferrals: ReferralResource[];
  };
}
```

---

## 十一、与V1的关系

V2_18从V1_18_user_interaction分离出来：
- V1_18的交互技术 → V2_17
- V1_18的用户关系 → V2_18

**分离理由**：交互技术（怎么交互）和用户关系（与谁交互）是正交的两个维度。

---

## 十二、总结

V2_18用户关系是系统与用户长期关系的**建模与管理**。

**关键特征**：
1. **完整画像**：多维度用户特征
2. **关系阶段**：从新到深度的演进
3. **信任建立**：可证明的可靠性
4. **自主性调节**：基于关系深度
5. **跨会话连续**：记忆连续性

> 下一篇：[19_collaboration.md](./19_collaboration.md) - 交互能力3：协作能力
