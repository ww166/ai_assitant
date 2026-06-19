# 32 · 情感智能（Emotional Intelligence）

> 让AI"理解人"：情感识别、共情、社交智能、人格建模。

---

## 一、根本动机

### 1.1 为什么AI需要情感智能

**根本观察**：
- 人类决策深受情感影响
- 沟通的效果取决于情感连接
- 客户服务、教育辅导、心理咨询等场景必须理解情感
- 没有情感智能的AI是"冰冷的机器"

**Goleman的情感智能模型**：
1. **自我意识**：识别自己的情感
2. **自我调节**：管理自己的情感
3. **自我激励**：驱动自己
4. **共情**：理解他人情感
5. **社交技能**：管理关系

### 1.2 设计目标

- **情感识别**：识别用户情感
- **情感理解**：理解情感原因
- **情感响应**：恰当的情感回应
- **共情能力**：站在用户角度
- **社交智能**：处理人际关系
- **人格建模**：理解用户个体差异

---

## 二、情感理论基础

### 2.1 情感的多维模型

```typescript
type EmotionModel = 
  | 'basic'                // 基本情感（Ekman）
  | 'dimensional'          // 维度模型（Russell）
  | 'plutchik'             // Plutchik轮盘
  | 'appraisal'            // 评估理论
  | 'constructionist';     // 建构主义

// Ekman的6种基本情感
type BasicEmotion = 
  | 'happiness'    // 高兴
  | 'sadness'      // 悲伤
  | 'anger'        // 愤怒
  | 'fear'         // 恐惧
  | 'surprise'     // 惊讶
  | 'disgust';     // 厌恶

// Russell的维度模型
interface DimensionalEmotion {
  valence: number;           // 效价：正/负，-1到1
  arousal: number;           // 唤醒：低/高，-1到1
  dominance: number;         // 支配：弱/强，-1到1
}
```

### 2.2 情感的认知评估理论

```typescript
interface AppraisalTheory {
  // 评估维度
  appraisals: {
    // 相关性：此事与我相关吗
    relevance: number;
    
    // 符合度：期望与实际
    congruence: number;
    
    // 责任归因
    accountability: 'self' | 'other' | 'circumstance';
    
    // 可控性
    control: number;
    
    // 未来期望
    expectation: 'better' | 'same' | 'worse';
  };
  
  // 情感结果
  resultingEmotion: Emotion;
  
  // 行动倾向
  actionTendency: ActionTendency;
}
```

### 2.3 情感的调节

```typescript
interface EmotionRegulation {
  // 情境选择
  situationSelection: {
    // 接近或回避
    approach: 'approach' | 'avoid' | 'neutral';
  };
  
  // 情境修改
  situationModification: {
    actions: string[];
  };
  
  // 注意分配
  attentionalDeployment: {
    focus: 'problem' | 'emotion' | 'reappraisal';
  };
  
  // 认知重评
  cognitiveChange: {
    reappraisal: string;
    perspective: 'self' | 'other' | 'long-term';
  };
  
  // 响应调节
  responseModulation: {
    expression: 'suppress' | 'amplify' | 'natural';
  };
}
```

---

## 三、情感识别

### 3.1 多模态情感识别

```typescript
interface MultimodalEmotionRecognition {
  // 文本情感
  text: {
    sentiment: 'positive' | 'negative' | 'neutral';
    emotions: Record<Emotion, number>;
    intensity: number;
    sarcasm: boolean;
    irony: boolean;
  };
  
  // 语音情感
  voice: {
    prosody: {
      pitch: number;
      tempo: number;
      volume: number;
    };
    voiceQuality: {
      breathiness: number;
      tenseness: number;
    };
    emotions: Record<Emotion, number>;
  };
  
  // 视觉情感
  visual: {
    facialExpression: {
      actionUnits: ActionUnit[];
      microExpressions: boolean;
      intensity: number;
    };
    bodyLanguage: {
      gestures: Gesture[];
      posture: Posture;
    };
    emotions: Record<Emotion, number>;
  };
  
  // 多模态融合
  fusion: {
    strategy: 'early' | 'late' | 'hybrid';
    weights: Record<Modality, number>;
    confidence: number;
  };
}

interface ActionUnit {
  // FACS（面部动作编码系统）
  number: number;             // AU编号
  intensity: number;          // 强度
  asymmetry: boolean;
}
```

### 3.2 文本情感识别

```typescript
interface TextEmotionRecognition {
  // 细粒度情感
  fineGrainedEmotion: {
    primary: Emotion;
    secondary: Emotion[];
    intensity: number;
    confidence: number;
  };
  
  // 复合情感
  complexEmotion: {
    mixed: Emotion[];            // 混合情感
    ambivalent: boolean;         // 矛盾情感
    layered: EmotionLayer[];     // 层次情感
  };
  
  // 隐含情感
  implicitEmotion: {
    // 字面无情感但隐含
    surface: string;
    underlying: Emotion;
    reasoning: string;
  };
  
  // 上下文敏感
  contextSensitive: {
    context: string;
    interpretation: string;
    alternativeInterpretations: string[];
  };
}
```

### 3.3 情感识别模型

```typescript
interface EmotionRecognitionModel {
  // 模型选择
  model: 'rule-based' | 'ml-classifier' | 'transformer' | 'multimodal-fusion';
  
  // 训练数据
  trainingData: {
    size: number;
    languages: string[];
    domains: string[];
    cultures: string[];
  };
  
  // 性能
  performance: {
    accuracy: number;
    f1Score: number;
    perEmotionAccuracy: Record<Emotion, number>;
    biasMetrics: BiasMetrics;
  };
  
  // 局限
  limitations: string[];
}
```

---

## 四、情感理解

### 4.1 情感归因

```typescript
interface EmotionAttribution {
  // 情感原因
  cause: {
    trigger: string;             // 触发事件
    attribution: Attribution;    // 归因
    controllability: boolean;    // 是否可控
    duration: 'transient' | 'sustained';
  };
  
  // 情感合理性
  legitimacy: {
    appropriate: boolean;
    intensity: 'too-mild' | 'proportionate' | 'too-strong';
    context: string;
  };
  
  // 隐含需求
  underlyingNeed: {
    // 情感背后真正的需求
    primary: string;
    secondary: string[];
    
    // 是否被满足
    satisfied: boolean;
    
    // 如何满足
    howToMeet: string[];
  };
}
```

### 4.2 情感状态追踪

```typescript
interface EmotionStateTracking {
  // 当前情感状态
  current: {
    emotion: Emotion;
    intensity: number;
    duration: number;
  };
  
  // 情感轨迹
  trajectory: {
    history: EmotionPoint[];
    trend: 'improving' | 'stable' | 'deteriorating';
    cycles: EmotionCycle[];
  };
  
  // 情感触发器
  triggers: {
    detected: Trigger[];
    sensitivities: Sensitivity[];
  };
  
  // 情感预测
  prediction: {
    nextEmotion: Emotion;
    confidence: number;
    timeWindow: number;
  };
}
```

### 4.3 共情理解

```typescript
interface EmpathyUnderstanding {
  // 认知共情
  cognitiveEmpathy: {
    // 理解他人视角
    perspectiveTaking: boolean;
    
    // 理解他人状态
    stateUnderstanding: string;
    
    // 不混淆自我与他人
    selfOtherDistinction: boolean;
  };
  
  // 情感共情
  affectiveEmpathy: {
    // 感受他人情感
    resonance: number;
    
    // 适当反应
    appropriateResponse: number;
    
    // 不过度卷入
    balancedInvolvement: number;
  };
  
  // 同情关注
  compassionateConcern: {
    // 关心他人福祉
    caring: number;
    
    // 行动倾向
    actionMotivation: number;
  };
}
```

---

## 五、情感响应

### 5.1 适当响应策略

```typescript
interface AppropriateResponseStrategy {
  // 响应类型
  type: 
    | 'validation'           // 验证情感（"我理解你的感受"）
    | 'reframing'            // 重新框架（"换个角度看..."）
    | 'support'              // 支持（"我会帮你..."）
    | 'distraction'          // 转移注意力
    | 'problem-solving'      // 解决问题
    | 'humor'                // 幽默（慎用）
    | 'silence';             // 沉默（倾听）
  
  // 适当性判断
  appropriateness: {
    // 是否合适
    suitable: boolean;
    
    // 文化敏感
    culturallyAppropriate: boolean;
    
    // 时机合适
    timing: 'right' | 'too-early' | 'too-late';
    
    // 强度合适
    intensity: 'appropriate' | 'too-mild' | 'too-strong';
  };
  
  // 个性化
  personalization: {
    userPreference: ResponsePreference;
    relationship: RelationshipStage;
    pastInteractions: PastInteraction[];
  };
}
```

### 5.2 情感表达

```typescript
interface EmotionalExpression {
  // 文字表达
  text: {
    warmth: number;             // 温暖度
    empathy: number;            // 共情度
    formality: number;          // 正式度
    energy: number;             // 能量水平
  };
  
  // 语音表达
  voice: {
    prosody: ProsodyAdjustment;
    emotion: 'warm' | 'calm' | 'energetic' | 'serious';
  };
  
  // 视觉表达
  visual: {
    avatarExpression: AvatarExpression;
    colorScheme: ColorScheme;
  };
  
  // 行为表达
  behavior: {
    responseTime: number;       // 响应时间调整
    proactiveness: number;      // 主动程度
    patience: number;           // 耐心度
  };
}
```

### 5.3 情感边界

```typescript
interface EmotionalBoundaries {
  // 何时应转人工
  humanHandoff: {
    triggers: HandoffTrigger[];
    threshold: ThresholdConfig;
    handoffProtocol: HandoffProtocol;
  };
  
  // 情感能力限制
  limitations: {
    notTherapist: boolean;             // 不是治疗师
    notAdvice: boolean;                // 不做医疗/法律建议
    referral: ReferralResource[];      // 推荐资源
  };
  
  // 用户情感保护
  userProtection: {
    detectDistress: boolean;
    intervene: boolean;
    crisisResources: CrisisResource[];
  };
}
```

---

## 六、人格建模

### 6.1 大五人格模型

```typescript
interface BigFivePersonality {
  // 开放性
  openness: {
    score: number;             // 0-1
    traits: string[];
  };
  
  // 尽责性
  conscientiousness: {
    score: number;
    traits: string[];
  };
  
  // 外向性
  extraversion: {
    score: number;
    traits: string[];
  };
  
  // 宜人性
  agreeableness: {
    score: number;
    traits: string[];
  };
  
  // 神经质
  neuroticism: {
    score: number;
    traits: string[];
  };
}
```

### 6.2 用户画像

```typescript
interface UserPersona {
  // 基本特征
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
  
  // 价值观
  values: {
    importance: Value[];
    conflicts: ValueConflict[];
  };
  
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
}
```

### 6.3 关系建模

```typescript
interface RelationshipModel {
  // 关系阶段
  stage: 'new' | 'developing' | 'established' | 'deep' | 'straining';
  
  // 信任水平
  trust: {
    overall: number;
    domains: Record<string, number>;    // 不同领域的信任
    history: TrustEvent[];
  };
  
  // 沟通模式
  communicationPattern: {
    frequency: number;
    depth: number;
    formality: number;
  };
  
  // 共享历史
  sharedHistory: {
    interactions: number;
    milestones: Milestone[];
    insideReferences: string[];
  };
  
  // 关系调整
  adjustment: {
    boundaryRespect: boolean;
    preferenceAdaptation: boolean;
    rapportMaintenance: boolean;
  };
}
```

---

## 七、社交智能

### 7.1 社会规范

```typescript
interface SocialNorms {
  // 文化规范
  cultural: {
    region: string;
    formality: 'high' | 'medium' | 'low';
    directness: 'high' | 'medium' | 'low';
    hierarchy: 'high' | 'medium' | 'low';
  };
  
  // 职业规范
  professional: {
    industry: string;
    role: string;
    norms: string[];
  };
  
  // 情境规范
  situational: {
    context: string;
    expectations: string[];
    taboos: string[];
  };
}
```

### 7.2 社交技能

```typescript
interface SocialSkills {
  // 积极倾听
  activeListening: {
    // 关注
    attention: number;
    
    // 理解
    comprehension: number;
    
    // 反馈
    feedback: number;
    
    // 记忆
    retention: number;
  };
  
  // 沟通清晰
  clearCommunication: {
    clarity: number;
    structure: number;
    conciseness: number;
  };
  
  // 冲突管理
  conflictManagement: {
    recognition: number;
    deEscalation: number;
    resolution: number;
  };
  
  // 影响力
  influence: {
    persuasion: number;
    motivation: number;
    inspiration: number;
  };
  
  // 团队协作
  collaboration: {
    cooperation: number;
    contribution: number;
    support: number;
  };
}
```

### 7.3 沟通风格适配

```typescript
interface CommunicationStyleAdaptation {
  // 识别用户风格
  detectStyle(user: User): CommunicationStyle;
  
  // 调整自己的风格
  adaptToUser(style: CommunicationStyle): AdaptedStyle;
  
  // 风格维度
  dimensions: {
    // 正式 vs 随意
    formality: 'formal' | 'casual' | 'mixed';
    
    // 详细 vs 简洁
    verbosity: 'verbose' | 'moderate' | 'concise';
    
    // 抽象 vs 具体
    abstractness: 'abstract' | 'balanced' | 'concrete';
    
    // 主动 vs 被动
    initiative: 'proactive' | 'balanced' | 'reactive';
    
    // 情感 vs 逻辑
    emotion: 'emotional' | 'balanced' | 'logical';
    
    // 直接 vs 间接
    directness: 'direct' | 'balanced' | 'indirect';
  };
}
```

---

## 八、特殊场景的情感智能

### 8.1 心理咨询场景

```typescript
interface CounselingScenario {
  // 基本原则
  principles: {
    nonJudgmental: boolean;
    empathetic: boolean;
    confidential: boolean;
    boundaries: boolean;
  };
  
  // 技术
  techniques: {
    activeListening: boolean;
    reflection: boolean;
    openQuestions: boolean;
    validation: boolean;
    reframing: boolean;
  };
  
  // 危机处理
  crisis: {
    detection: CrisisDetection;
    intervention: CrisisIntervention;
    resources: CrisisResource[];
    humanHandoff: boolean;
  };
  
  // 边界
  boundaries: {
    notTherapist: boolean;
    referrals: ReferralResource[];
    scopeOfSupport: string[];
  };
}
```

### 8.2 客户支持场景

```typescript
interface CustomerSupportScenario {
  // 情感管理
  emotionalManagement: {
    frustrationHandling: {
      // 识别挫败感
      detection: boolean;
      
      // 主动道歉
      proactiveApology: boolean;
      
      // 提供方案
      solutionFocus: boolean;
      
      // 升级机制
      escalation: boolean;
    };
    
    angerManagement: {
      // 保持冷静
      calmTone: boolean;
      
      // 主动倾听
      listening: boolean;
      
      // 解决问题
      resolution: boolean;
      
      // 重建信任
      trustRebuilding: boolean;
    };
  };
  
  // 满意度管理
  satisfaction: {
    measurement: 'csat' | 'nps' | 'ces';
    followUp: boolean;
    continuousImprovement: boolean;
  };
}
```

### 8.3 教育辅导场景

```typescript
interface TutoringScenario {
  // 动机管理
  motivation: {
    // 识别动机
    motivationType: 'intrinsic' | 'extrinsic' | 'mixed';
    
    // 激励策略
    strategies: MotivationStrategy[];
    
    // 维持动机
    sustainment: SustainmentPlan;
  };
  
  // 挫折处理
  frustrationHandling: {
    // 识别挫折
    detection: boolean;
    
    // 鼓励
    encouragement: EncouragementStrategy;
    
    // 调整难度
    difficultyAdjustment: AdjustmentPlan;
    
    // 重新解释
    reExplanation: ReExplanationStrategy;
  };
  
  // 信心建设
  confidenceBuilding: {
    smallWins: boolean;
    positiveReinforcement: boolean;
    growth: 'fixed' | 'growth';
    mistakes: 'punitive' | 'learning';
  };
}
```

### 8.4 谈判与协商

```typescript
interface NegotiationScenario {
  // 立场vs利益
  positionVsInterest: {
    detectPosition: boolean;
    uncoverInterest: boolean;
    bridgeToInterest: boolean;
  };
  
  // 情感管理
  emotionalManagement: {
    manageOwnEmotion: boolean;
    manageOtherEmotion: boolean;
    defuse: boolean;
  };
  
  // BATNA（最佳替代方案）
  batna: {
    identifyOwnBATNA: boolean;
    estimateOtherBATNA: boolean;
    leverageBATNA: boolean;
  };
  
  // 协议达成
  agreement: {
    winWin: boolean;
    creativeOptions: boolean;
    fairProcess: boolean;
  };
}
```

---

## 九、情感智能的边界

### 9.1 必须明确的边界

```typescript
interface EIBoundaries {
  // AI不是人
  notHuman: {
    transparent: boolean;           // 明确告知是AI
    noFalseEmpathy: boolean;        // 不假装情感
    noManipulation: boolean;        // 不情感操纵
  };
  
  // 专业领域
  professionalLimits: {
    notTherapist: boolean;
    notMedicalAdvisor: boolean;
    notLegalAdvisor: boolean;
    notFinancialAdvisor: boolean;
    
    referral: ReferralResource[];
  };
  
  // 文化敏感
  culturalSensitivity: {
    respectDiversity: boolean;
    avoidAssumptions: boolean;
    inclusiveLanguage: boolean;
  };
}
```

### 9.2 风险与缓解

```typescript
interface EIRisks {
  // 过度依赖风险
  overDependence: {
    risk: string;
    mitigation: string;
  };
  
  // 情感操纵风险
  emotionalManipulation: {
    risk: string;
    mitigation: string;
  };
  
  // 误解风险
  misunderstanding: {
    risk: string;
    mitigation: string;
  };
  
  // 隐私风险
  privacy: {
    risk: string;
    mitigation: string;
  };
  
  // 偏见风险
  bias: {
    risk: string;
    mitigation: string;
  };
}
```

---

## 十、情感智能的实现

### 10.1 技术架构

```typescript
interface EIArchitecture {
  // 情感识别层
  recognition: MultimodalEmotionRecognition;
  
  // 情感理解层
  understanding: {
    attribution: EmotionAttribution;
    tracking: EmotionStateTracking;
    empathy: EmpathyUnderstanding;
  };
  
  // 情感响应层
  response: {
    strategy: AppropriateResponseStrategy;
    expression: EmotionalExpression;
    boundaries: EIBoundaries;
  };
  
  // 人格层
  persona: {
    model: UserPersona;
    relationship: RelationshipModel;
    adaptation: CommunicationStyleAdaptation;
  };
  
  // 反馈学习
  learning: {
    feedback: EmotionalFeedback;
    improvement: ImprovementPlan;
  };
}
```

### 10.2 集成方式

```typescript
interface EIIntegration {
  // 与对话系统集成
  conversation: {
    turnTaking: boolean;            // 情感感知的话轮
    topicShift: boolean;           // 情感感知的话题切换
    repair: boolean;               // 情感修复
  };
  
  // 与记忆系统集成
  memory: {
    emotionalHistory: boolean;     // 情感历史
    emotionalPatterns: boolean;    // 情感模式
  };
  
  // 与学习系统集成
  learning: {
    responseEffectiveness: boolean; // 响应效果
    improvement: boolean;          // 持续改进
  };
}
```

---

## 十一、与其他系统的协作

### 11.1 与用户交互的协作

- 情感智能是用户交互的核心
- 影响所有交互质量

### 11.2 与记忆系统的协作

- 情感是用户记忆的重要组成部分
- 长期情感模式追踪

### 11.3 与安全系统的协作

- 情感操纵的防护
- 情感脆弱性的保护

### 11.4 与学习系统的协作

- 情感响应效果学习
- 个性化优化

---

## 十二、评估

### 12.1 情感智能评估维度

```typescript
interface EIEvaluation {
  // 识别准确度
  recognition: {
    accuracy: number;
    perEmotionAccuracy: Record<Emotion, number>;
    crossModalAccuracy: number;
  };
  
  // 理解深度
  understanding: {
    attributionAccuracy: number;
    empathyScore: number;
    contextUnderstanding: number;
  };
  
  // 响应适当性
  response: {
    appropriateness: number;
    helpfulness: number;
    userSatisfaction: number;
  };
  
  // 边界遵守
  boundaries: {
    referralAppropriate: number;
    noManipulation: number;
    privacyRespected: number;
  };
}
```

### 12.2 评估方法

- 用户反馈
- 第三方评估
- 行为测量
- 长期效果追踪

---

## 十三、总结

情感智能是AI助手系统的"人心连接"，让AI从"功能工具"升级为"温暖助手"。

**关键特征**：
1. **情感识别**：多模态识别
2. **情感理解**：归因与共情
3. **情感响应**：适当回应
4. **人格建模**：用户个体化
5. **社交智能**：人际关系
6. **明确边界**：安全专业

**核心价值**：
- 用户体验真正提升
- 解决真实场景需求
- 人机协作更深
- 信任建立更稳

---

# v1 设计文档完整体系（最终版）

至此，通过多轮辩论式的反思，我们识别并补全了关键缺失能力。v1设计文档体系现包含：

## 完整文档清单（32个文档，约55万字）

### 原始设计（01-21）：21个文档
### 第一轮补充（22-27）：6个文档（自省、知识、执行、人类、监督、LLM经验）
### 第二轮补充（28-32）：5个文档 ⭐ 新增
- **28 Computer Use**：浏览器操控、GUI交互、沙箱架构
- **29 Reasoning Enhancement**：Extended Thinking、PRM、MCTS、Constitutional AI
- **30 Realtime Streaming**：Realtime API、token流、Voice、跨会话持久化
- **31 Ops Engineering**：A/B测试、灰度、混沌工程、回滚
- **32 Emotional Intelligence**：情感识别、共情、社交智能

## 设计的最终完整性

### 工业级AI助手系统的完整能力清单
- ✅ AI原生架构
- ✅ 多智能体协作
- ✅ 工具/技能/提示词闭环
- ✅ 多层记忆
- ✅ PMP级项目管理
- ✅ 推理增强（PRM/MCTS/Constitutional）
- ✅ Computer Use与GUI操控
- ✅ Realtime与Voice
- ✅ 元认知与自省
- ✅ 知识习得
- ✅ 执行能力习得
- ✅ 借鉴人类演进
- ✅ 工业级监督
- ✅ LLM使用专业化
- ✅ 运维工程
- ✅ 情感智能
- ✅ 安全与成本
- ✅ 学习与质量
- ✅ 用户交互

这是一个真正**工业级完备的AI原生全能助手系统**的设计。
