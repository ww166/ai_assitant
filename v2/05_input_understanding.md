# 05 · 输入理解（Input Understanding）

> 核心能力之一：将用户的多模态输入转化为系统可处理的信息。

---

## 一、能力定位

### 1.1 在二维矩阵中的位置

```
任务生命周期能力 → 输入 → V2_05 输入理解
```

**核心问题**：用户的输入（文本、语音、图像、文件、视频等）如何被准确理解和结构化？

### 1.2 能力边界

**包含**：
- 多模态输入的解析与转换
- 意图识别
- 上下文整合
- 实体提取
- 歧义检测与澄清
- 输入预处理与清洗

**不包括**（由其他能力负责）：
- LLM本身的理解（V2_15模型管理）
- 思考与推理（V2_06）
- 需求识别（V2_07）
- 记忆系统（V2_13）
- 上下文工程（V2_16）

### 1.3 子能力清单

```
V2_05 输入理解
├─ 文本理解
├─ 语音理解（ASR）
├─ 视觉理解（OCR/CV）
├─ 多模态融合
├─ 上下文感知
├─ 意图识别
├─ 实体提取
├─ 关系抽取
├─ 情感识别
├─ 歧义处理
└─ 输入澄清
```

---

## 二、多模态输入解析

### 2.1 文本输入

```typescript
interface TextInput {
  // 原始文本
  raw: string;
  
  // 规范化
  normalized: {
    cleaned: string;            // 清洗后
    segmented: Segment[];        // 分词后
    corrected: string;           // 纠错后
  };
  
  // 语言检测
  language: {
    detected: string;
    confidence: number;
  };
}
```

### 2.2 语音输入

```typescript
interface VoiceInput {
  audio: AudioData;
  
  // ASR结果
  transcription: {
    text: string;
    confidence: number;
    alternatives: Alternative[];
  };
  
  // 声学特征
  acoustic: {
    prosody: ProsodyFeatures;    // 韵律
    emotion: EmotionFeatures;    // 情感
    speaker: SpeakerFeatures;    // 说话人
  };
}
```

### 2.3 视觉输入

```typescript
interface VisualInput {
  image: ImageData;
  
  // OCR结果
  ocr: {
    text: string;
    regions: TextRegion[];
  };
  
  // 视觉理解
  understanding: {
    scene: string;
    objects: Object[];
    faces: Face[];
    layout: Layout;
  };
}
```

### 2.4 文件输入

```typescript
interface FileInput {
  file: FileData;
  type: 'document' | 'spreadsheet' | 'image' | 'code' | 'audio' | 'video' | 'archive';
  
  parsed: {
    text?: string;
    structure?: DocumentStructure;
    metadata?: Record<string, any>;
  };
}
```

### 2.5 多模态融合

```typescript
interface MultimodalFusion {
  // 多模态输入
  inputs: ModalityInput[];
  
  // 融合策略
  fusion: {
    strategy: 'early' | 'late' | 'hybrid' | 'attention';
    
    // 跨模态对齐
    alignment: CrossModalAlignment;
    
    // 融合结果
    representation: UnifiedRepresentation;
  };
  
  // 质量评估
  quality: {
    perModality: Record<Modality, number>;
    overall: number;
  };
}
```

---

## 三、意图识别

### 3.1 意图分类

```typescript
type UserIntent = 
  // 信息类
  | 'query-info'           // 查询信息
  | 'fact-check'           // 事实核查
  | 'explanation'          // 解释说明
  | 'comparison'           // 对比分析
  
  // 任务类
  | 'task-execution'       // 执行任务
  | 'task-planning'        // 任务规划
  | 'task-decomposition'   // 任务分解
  | 'automation'           // 自动化
  
  // 创作类
  | 'creative-writing'     // 创意写作
  | 'content-generation'   // 内容生成
  | 'design'               // 设计
  
  // 学习类
  | 'learning'             // 学习
  | 'tutoring'             // 辅导
  | 'practice'             // 练习
  
  // 陪伴类
  | 'chat'                 // 闲聊
  | 'emotional-support'    // 情感支持
  | 'companionship';       // 陪伴
```

### 3.2 意图识别流程

```
原始输入
   │
   ▼
┌─────────────────┐
│ 1. 预处理        │  清洗、规范化
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 特征提取      │  文本特征、上下文特征
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 分类模型      │  意图分类
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 置信度评估    │  评估分类质量
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 歧义检测      │  识别歧义
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 澄清决策      │  是否需要澄清
└────────┬────────┘
         ▼
结构化意图
```

### 3.3 意图表示

```typescript
interface StructuredIntent {
  // 意图类型
  type: UserIntent;
  
  // 核心目标
  goal: string;
  
  // 实体
  entities: Entity[];
  
  // 约束
  constraints: Constraint[];
  
  // 偏好
  preferences: Preference[];
  
  // 上下文引用
  contextRefs: ContextRef[];
  
  // 歧义点
  ambiguities: Ambiguity[];
  
  // 整体置信度
  confidence: number;
  
  // 澄清需求
  clarificationNeeds?: ClarificationNeed[];
}
```

---

## 四、实体与关系抽取

### 4.1 实体类型

```typescript
interface Entity {
  // 标识
  id: string;
  
  // 类型
  type: EntityType;
  
  // 文本
  text: string;
  normalized: string;
  
  // 位置
  position: Span;
  
  // 属性
  attributes: Record<string, any>;
  
  // 链接（知识图谱）
  knowledgeGraphId?: string;
  
  // 置信度
  confidence: number;
}

type EntityType = 
  | 'person' | 'organization' | 'location' | 'date' 
  | 'time' | 'money' | 'number' | 'product' | 'event'
  | 'concept' | 'term' | 'code' | 'file' | 'url';
```

### 4.2 关系抽取

```typescript
interface Relation {
  // 主体
  subject: Entity;
  
  // 谓词
  predicate: RelationType;
  
  // 客体
  object: Entity;
  
  // 上下文
  context: string;
  
  // 置信度
  confidence: number;
}

type RelationType = 
  | 'is-a' | 'has-a' | 'part-of' | 'located-in'
  | 'created-by' | 'used-by' | 'causes' | 'precedes'
  | 'similar-to' | 'opposite-of' | 'example-of';
```

---

## 五、上下文整合

### 5.1 上下文类型

```typescript
interface InputContext {
  // 会话上下文
  session: {
    sessionId: string;
    history: ConversationTurn[];
    topic: Topic;
    phase: ConversationPhase;
  };
  
  // 用户上下文
  user: {
    userId: string;
    profile: UserProfile;
    preferences: Preference[];
    history: PastInteraction[];
  };
  
  // 任务上下文
  task: {
    taskId?: string;
    goal?: string;
    subtask?: string;
    progress?: number;
  };
  
  // 环境上下文
  environment: {
    time: Date;
    location?: Location;
    device: DeviceInfo;
    networkState: NetworkState;
  };
  
  // 领域上下文
  domain: {
    domain: string;
    vocabulary: Vocabulary;
    conventions: Convention[];
  };
}
```

### 5.2 上下文整合

```typescript
interface ContextIntegration {
  // 当前输入
  current: InputData;
  
  // 历史上下文
  history: InputContext;
  
  // 整合策略
  integration: {
    strategy: 'concatenate' | 'structured' | 'summarized' | 'retrieved';
    relevance: RelevanceScoring;
    compression: CompressionConfig;
  };
  
  // 整合结果
  integrated: IntegratedContext;
}
```

---

## 六、歧义检测与澄清

### 6.1 歧义类型

```typescript
type AmbiguityType = 
  | 'lexical'              // 词义歧义
  | 'syntactic'            // 句法歧义
  | 'semantic'             // 语义歧义
  | 'referential'          // 指代歧义
  | 'pragmatic'            // 语用歧义
  | 'contextual'           // 上下文歧义
  | 'intent'               // 意图歧义
  | 'scope';               // 范围歧义
```

### 6.2 歧义检测

```typescript
interface AmbiguityDetection {
  // 检测歧义
  detect(input: StructuredIntent): AmbiguityReport;
  
  // 歧义评估
  evaluate(ambiguity: Ambiguity): AmbiguityEvaluation;
  
  // 多解读分析
  analyzeAlternatives(ambiguity: Ambiguity): Alternative[];
  
  // 处理决策
  decideHandling(ambiguity: Ambiguity): HandlingDecision;
}
```

### 6.3 澄清策略

```typescript
interface ClarificationStrategy {
  // 主动提问
  askQuestion(ambiguity: Ambiguity): Question;
  
  // 选项提供
  offerOptions(ambiguity: Ambiguity): Option[];
  
  // 默认推进
  proceedWithDefault(ambiguity: Ambiguity, default: Interpretation): ProceedStrategy;
  
  // 示例对比
  offerExamples(ambiguity: Ambiguity): Example[];
}
```

---

## 七、情感识别（输入侧）

> 情感识别也属于V2_06思考维度的一部分，但在输入侧是更基础的能力。

```typescript
interface InputEmotionRecognition {
  // 文本情感
  text: {
    sentiment: Sentiment;
    emotions: Record<Emotion, number>;
    intensity: number;
  };
  
  // 语音情感
  voice: {
    prosodyEmotion: EmotionAnalysis;
    voiceQuality: EmotionAnalysis;
  };
  
  // 视觉情感
  visual: {
    facialEmotion: EmotionAnalysis;
    bodyLanguage: EmotionAnalysis;
  };
  
  // 综合情感
  combined: {
    dominantEmotion: Emotion;
    confidence: number;
    nuances: EmotionNuance[];
  };
}
```

---

## 八、输入预处理

### 8.1 清洗与规范化

```typescript
interface InputPreprocessing {
  // 清洗
  cleaning: {
    removeNoise(input: string): string;
    normalizeFormat(input: string): string;
    correctTypos(input: string): string;
  };
  
  // 分割
  segmentation: {
    sentenceBoundary(input: string): string[];
    paragraphSplit(input: string): string[];
    codeBlockDetection(input: string): CodeBlock[];
  };
  
  // 标记
  markup: {
    detectMarkdown(input: string): MarkdownDoc;
    detectCode(input: string): CodeBlock[];
    detectURLs(input: string): URL[];
    detectMentions(input: string): Mention[];
  };
}
```

### 8.2 安全预处理

```typescript
interface SafePreprocessing {
  // 注入检测
  injectionCheck: {
    detectPromptInjection(input: string): RiskLevel;
    detectXSS(input: string): boolean;
    detectSQLInjection(input: string): boolean;
  };
  
  // 内容过滤
  contentFilter: {
    detectHarmfulContent(input: string): HarmfulLevel;
    detectSensitiveInfo(input: string): PIIMatch[];
  };
  
  // 长度控制
  lengthControl: {
    maxLength: number;
    truncation: TruncationStrategy;
  };
}
```

---

## 九、输入能力的实现架构

### 9.1 输入理解流水线

```typescript
interface InputUnderstandingPipeline {
  // 接收输入
  receive(input: RawInput): PipelineState;
  
  // 模态识别
  detectModality(input: RawInput): Modality;
  
  // 模态处理
  processModality(input: RawInput, modality: Modality): ProcessedInput;
  
  // 多模态融合
  fuseModalities(inputs: ProcessedInput[]): FusedInput;
  
  // 意图识别
  recognizeIntent(fused: FusedInput): Intent;
  
  // 实体抽取
  extractEntities(fused: FusedInput): Entity[];
  
  // 上下文整合
  integrateContext(intent: Intent, history: Context): IntegratedIntent;
  
  // 歧义检测
  detectAmbiguity(integrated: IntegratedIntent): AmbiguityReport;
  
  // 澄清（必要时）
  clarify(ambiguity: AmbiguityReport): ClarificationResult;
  
  // 输出
  output(result: UnderstandingResult): Output;
}
```

### 9.2 输入理解的智能体

```typescript
interface InputUnderstandingAgent {
  // 接收输入
  receive(raw: RawInput): Promise<UnderstandingResult>;
  
  // 多模态处理
  processMultimodal(raw: RawInput): Promise<FusedInput>;
  
  // 意图识别
  recognizeIntent(fused: FusedInput): Promise<Intent>;
  
  // 上下文整合
  integrateContext(intent: Intent): Promise<IntegratedIntent>;
  
  // 澄清决策
  decideClarification(integrated: IntegratedIntent): Promise<ClarificationDecision>;
  
  // 与其他能力协作
  collaborate: {
    withMemory: MemoryAgent;
    withContext: ContextAgent;
    withSafety: SafetyAgent;
  };
}
```

---

## 十、与其他能力的关系

### 10.1 上游（依赖）

```
V2_05 输入理解 依赖：
├─ V2_15 模型管理（多模态模型）
├─ V2_13 记忆与知识（历史记忆）
├─ V2_16 上下文工程（上下文组装）
└─ V2_21 安全工程（输入安全检查）
```

### 10.2 下游（被依赖）

```
V2_05 输入理解 是以下能力的前置：
├─ V2_06 多维思考
├─ V2_07 需求识别
└─ V2_08 信息检索
```

### 10.3 横向（协同）

```
V2_05 输入理解 与以下能力协同：
├─ V2_17 交互范式（交互上下文）
├─ V2_18 用户关系（用户画像）
└─ V2_23 元认知（输入质量自评）
```

---

## 十一、评估

### 11.1 评估维度

```typescript
interface InputUnderstandingEvaluation {
  // 准确性
  accuracy: {
    intentAccuracy: number;
    entityAccuracy: number;
    modalityAccuracy: number;
  };
  
  // 完整性
  completeness: {
    intentCoverage: number;
    entityCoverage: number;
  };
  
  // 鲁棒性
  robustness: {
    noisyInput: number;
    ambiguousInput: number;
    multiModal: number;
  };
  
  // 效率
  efficiency: {
    latency: number;
    throughput: number;
  };
}
```

### 11.2 评估方法

- 标准测试集（意图分类、NER）
- A/B测试
- 用户反馈
- 失败分析

---

## 十二、总结

V2_05输入理解是任务生命周期的**第一道门槛**，决定了系统能否正确理解用户。

**关键特征**：
1. **多模态**：文本/语音/视觉/文件
2. **意图识别**：分类与置信度
3. **实体抽取**：结构化信息
4. **上下文整合**：结合历史
5. **歧义处理**：检测与澄清

**与V1的关系**：
- V1_07 cognition_layer中的输入理解部分 → V2_05
- V2_05更聚焦于"输入"，不包含思考

## 十二、兜底降级引用 ⭐ V2_32

V2_05输入理解的弹性能力依赖V2_32：

```typescript
interface InputUnderstandingResilience {
  // 输入验证失败兜底
  validationFailureFallback: {
    lenientParse: 'V2_32.LenientParse';
    askClarification: 'V2_32.AskUser';
  };
  
  // 多模态融合失败兜底
  multimodalFailureFallback: {
    textOnly: 'V2_32.TextOnly';
    askUser: 'V2_32.AskUser';
  };
  
  // 意图识别失败兜底
  intentFailureFallback: {
    defaultIntent: 'V2_32.DefaultIntent';
    listIntents: 'V2_32.ListOptions';
  };
  
  // 输入过长处理
  overlongInputHandling: 'V2_32.TruncationStrategy';
}
```

**关键引用**：V2_32 第十一章"各能力的兜底-输入理解兜底"

> 下一篇：[06_thinking_dimensions.md](./06_thinking_dimensions.md) - 核心能力2：多维度思考
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
