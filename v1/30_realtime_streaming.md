# 30 · 实时流式（Realtime Streaming）

> 系统的"神经传导"：Realtime API、token级流、Voice、跨会话持久化。

---

## 一、根本动机

### 1.1 为什么需要实时流式能力

**根本观察**：
- 用户期望即时反馈
- 工业前沿已全面进入Realtime时代（OpenAI Realtime API、Gemini Live）
- 长任务必须支持流式更新
- 跨会话持久化是真实用户体验的基础
- Voice是下一代人机交互的主要形态

### 1.2 实时性的层次

```
L1 · 同步响应（<1s）        用户期望
L2 · 流式响应（<100ms/token） 工业前沿
L3 · 实时对话（<300ms往返）   语音对话
L4 · 实时协作（<100ms同步）   多用户
L5 · 流式推理（实时可见）      Extended Thinking
```

### 1.3 设计目标

- **低延迟**：毫秒级响应
- **流式处理**：边生成边返回
- **多模态流**：文本/语音/视频流
- **跨会话连续**：会话间状态保留
- **可中断**：实时响应用户打断

---

## 二、Token级流式推理

### 2.1 流式架构

```typescript
interface StreamingReasoning {
  // 流式推理器
  streamingReasoner: StreamingReasoner;
  
  // 流类型
  streamTypes: {
    thinking: AsyncIterable<ThinkingToken>;      // 思考token
    reasoning: AsyncIterable<ReasoningToken>;    // 推理token
    response: AsyncIterable<ResponseToken>;      // 响应token
    tool: AsyncIterable<ToolEvent>;              // 工具调用
    progress: AsyncIterable<ProgressUpdate>;     // 进度更新
  };
  
  // 流控制
  flowControl: FlowControl;
}

interface StreamingReasoner {
  // 流式推理
  reasonStream(input: ReasoningInput): AsyncIterable<ReasoningChunk>;
  
  // 流式响应
  respondStream(input: ResponseInput): AsyncIterable<ResponseChunk>;
  
  // 流式工具调用
  toolStream(input: ToolInput): AsyncIterable<ToolChunk>;
}
```

### 2.2 LangGraph Token级流（已验证）

基于GitHub验证的LangGraph 1.2.6实现：

```typescript
interface LangGraphTokenStreaming {
  // 核心原语
  primitives: {
    stateGraph: StateGraph;
    messageGraph: MessageGraph;
    tokenStream: AsyncIterable<Token>;
  };
  
  // 流式节点
  streamingNodes: {
    // 每个节点可流式输出
    nodeStream: AsyncIterable<NodeOutput>;
    
    // 跨节点流
    crossNodeStream: AsyncIterable<GraphOutput>;
  };
  
  // 后台运行
  backgroundRun: {
    enabled: boolean;
    checkpoint: Checkpoint;
    resume: (threadId: string) => AsyncIterable<Token>;
  };
  
  // 人机协作
  humanInTheLoop: {
    interrupt: (state: State) => Promise<UserInput>;
    resume: (input: UserInput) => AsyncIterable<Token>;
  };
}
```

### 2.3 流式推理的实现

```typescript
class StreamingReasoningEngine {
  async *reasonStream(prompt: string): AsyncIterable<ReasoningChunk> {
    // 第一阶段：思考
    yield { type: 'thinking_start' };
    
    for await (const thought of this.llm.streamThinking(prompt)) {
      yield { type: 'thinking_token', content: thought };
    }
    
    yield { type: 'thinking_complete' };
    
    // 第二阶段：响应
    yield { type: 'response_start' };
    
    for await (const token of this.llm.streamResponse(prompt)) {
      yield { type: 'response_token', content: token };
    }
    
    yield { type: 'response_complete' };
  }
}
```

---

## 三、Realtime API架构

### 3.1 OpenAI Realtime API模式

**已验证的核心特性**：
- WebSocket双向通信
- 实时语音输入/输出
- 实时中断
- 工具调用
- 多模态

```typescript
interface RealtimeAPI {
  // 连接
  connection: {
    transport: 'websocket' | 'webrtc';
    endpoint: string;
    auth: AuthConfig;
    
    // 状态
    state: 'connecting' | 'connected' | 'disconnected' | 'reconnecting';
    
    // 重连
    reconnect: {
      enabled: boolean;
      maxAttempts: number;
      backoffStrategy: BackoffStrategy;
    };
  };
  
  // 双向流
  bidirectional: {
    // 输入流
    inputStream: {
      audio: AudioInputStream;
      text: TextInputStream;
      image: ImageInputStream;
      function: FunctionInputStream;
    };
    
    // 输出流
    outputStream: {
      audio: AudioOutputStream;
      text: TextOutputStream;
      image: ImageOutputStream;
      function: FunctionOutputStream;
    };
  };
  
  // 实时事件
  events: {
    // 语音活动检测
    vad: VoiceActivityDetector;
    
    // 打断处理
    interruption: InterruptionHandler;
    
    // 工具调用
    functionCall: FunctionCallHandler;
    
    // 状态更新
    stateUpdates: StateUpdateHandler;
  };
}
```

### 3.2 WebRTC vs WebSocket

```typescript
interface TransportComparison {
  websocket: {
    pros: ['简单', '广泛支持', '易于调试'];
    cons: ['延迟较高(50-200ms)', '需自己处理VAD', '无内置音频'];
    bestFor: ['文本流', '低频交互', '服务端推送'];
  };
  
  webrtc: {
    pros: ['低延迟(20-100ms)', '内置音频处理', 'P2P可能'];
    cons: ['复杂', '需要信令', 'NAT穿透'];
    bestFor: ['语音对话', '实时音视频', '低延迟要求'];
  };
}
```

### 3.3 Realtime事件处理

```typescript
interface RealtimeEventHandler {
  // 会话事件
  sessionCreated: (event: SessionCreatedEvent) => void;
  sessionUpdated: (event: SessionUpdatedEvent) => void;
  
  // 音频事件
  audioStart: (event: AudioStartEvent) => void;
  audioDelta: (event: AudioDeltaEvent) => void;
  audioEnd: (event: AudioEndEvent) => void;
  
  // 文本事件
  textStart: (event: TextStartEvent) => void;
  textDelta: (event: TextDeltaEvent) => void;
  textEnd: (event: TextEndEvent) => void;
  
  // 工具事件
  functionCallStart: (event: FunctionCallStartEvent) => void;
  functionCallArguments: (event: FunctionCallArgumentsEvent) => void;
  functionCallComplete: (event: FunctionCallCompleteEvent) => void;
  
  // 中断事件
  interrupted: (event: InterruptedEvent) => void;
  
  // 错误事件
  error: (event: ErrorEvent) => void;
}
```

---

## 四、Voice能力

### 4.1 语音处理架构

```typescript
interface VoiceProcessing {
  // 语音识别（ASR）
  asr: {
    engine: 'whisper' | 'azure' | 'google' | 'openai-realtime';
    streaming: boolean;
    languages: string[];
    customVocabulary: boolean;
  };
  
  // 语音合成（TTS）
  tts: {
    engine: 'elevenlabs' | 'azure' | 'openai-tts' | 'cartesia';
    voices: Voice[];
    streaming: boolean;
    emotion: boolean;
    prosody: boolean;
  };
  
  // 语音活动检测（VAD）
  vad: {
    enabled: boolean;
    sensitivity: number;
    minSpeechDuration: number;
    minSilenceDuration: number;
  };
  
  // 实时音频处理
  audioProcessing: {
    noiseReduction: boolean;
    echoCancellation: boolean;
    gainControl: boolean;
  };
}
```

### 4.2 实时语音对话

```typescript
interface RealtimeVoiceConversation {
  // 对话状态
  state: {
    listening: boolean;
    thinking: boolean;
    speaking: boolean;
    idle: boolean;
  };
  
  // 转弯管理
  turnManagement: {
    // 用户说话检测
    userSpeakingDetection: VAD;
    
    // 助手说话检测
    assistantSpeakingDetection: boolean;
    
    // 打断支持
    interruptionSupport: boolean;
    
    // 回退处理
    fallbackHandling: boolean;
  };
  
  // 上下文保持
  context: {
    conversationHistory: ConversationTurn[];
    acousticContext: AcousticContext;
    semanticContext: SemanticContext;
  };
}
```

### 4.3 情感语音

```typescript
interface EmotionalVoice {
  // 情感识别
  emotionRecognition: {
    userEmotion: EmotionDetector;
    contextEmotion: ContextEmotionAnalyzer;
  };
  
  // 情感表达
  emotionExpression: {
    textEmotion: TextEmotionAnalyzer;
    voiceEmotion: VoiceEmotionSynthesizer;
    matchingStrategy: MatchingStrategy;
  };
  
  // 情感自适应
  adaptiveResponse: {
    empathy: boolean;
    encouragement: boolean;
    calmness: boolean;
    enthusiasm: boolean;
  };
}
```

---

## 五、跨会话持久化

### 5.1 持久化的层次

```typescript
interface SessionPersistence {
  // 短期：会话内
  intraSession: {
    conversationBuffer: ConversationBuffer;
    workingMemory: WorkingMemory;
  };
  
  // 中期：会话间
  interSession: {
    userPreferences: UserPreferences;
    recentContext: RecentContext;
    taskHistory: TaskHistory;
  };
  
  // 长期：用户级
  userLevel: {
    userProfile: UserProfile;
    learnedSkills: LearnedSkill[];
    accumulatedKnowledge: AccumulatedKnowledge;
    feedbackHistory: FeedbackHistory;
  };
  
  // 永久：组织级
  organizationLevel: {
    sharedKnowledge: SharedKnowledge;
    teamConventions: TeamConventions;
    institutionalMemory: InstitutionalMemory;
  };
}
```

### 5.2 LangGraph跨会话存储（已验证）

```typescript
interface LangGraphPersistence {
  // Checkpointer
  checkpointer: {
    type: 'in-memory' | 'sqlite' | 'postgres' | 'redis';
    namespace: string;
    ttl: number;
  };
  
  // Store
  store: {
    type: 'in-memory' | 'postgres' | 'redis';
    schema: StoreSchema;
    index: IndexConfig;
  };
  
  // Thread管理
  thread: {
    id: string;
    create(config?: ThreadConfig): Promise<Thread>;
    get(threadId: string): Promise<Thread>;
    list(filter?: ThreadFilter): Promise<Thread[]>;
    delete(threadId: string): Promise<void>;
  };
  
  // 状态保存
  state: {
    save(state: State): Promise<StateId>;
    load(stateId: StateId): Promise<State>;
    list(filter?: StateFilter): Promise<State[]>;
  };
  
  // 恢复
  resume: {
    fromCheckpoint(checkpointId: string): AsyncIterable<Token>;
    fromState(stateId: string): AsyncIterable<Token>;
    withHistory(threadId: string): AsyncIterable<Token>;
  };
}
```

### 5.3 用户记忆系统

```typescript
interface UserMemorySystem {
  // 显式记忆
  explicit: {
    facts: Fact[];
    preferences: Preference[];
    skills: Skill[];
    relationships: Relationship[];
  };
  
  // 隐式记忆
  implicit: {
    behaviorPatterns: BehaviorPattern[];
    commonTasks: TaskPattern[];
    interactionStyle: InteractionStyle;
    expertiseLevel: ExpertiseLevel;
  };
  
  // 情景记忆
  episodic: {
    pastInteractions: PastInteraction[];
    successfulStrategies: Strategy[];
    failedAttempts: FailedAttempt[];
    lessonsLearned: string[];
  };
  
  // 记忆更新
  update: {
    addMemory(memory: Memory): void;
    updateMemory(id: string, update: MemoryUpdate): void;
    forgetMemory(id: string, reason: string): void;
    consolidate(): void;
  };
  
  // 记忆检索
  retrieve: {
    byContext(context: Context): Memory[];
    byQuery(query: Query): Memory[];
    bySimilarity(situation: Situation): Memory[];
  };
}
```

### 5.4 Letta持久化模式（已验证）

```typescript
interface LettaPersistenceModel {
  // 核心记忆
  coreMemory: {
    persona: PersonaBlock;
    human: HumanBlock;
    limits: {
      personaTokens: number;
      humanTokens: number;
    };
  };
  
  // 归档存储
  archivalMemory: {
    type: 'vector-database';
    index: VectorIndex;
    storage: ArchivalStorage;
    retrieval: {
      query: string;
      topK: number;
      threshold: number;
    };
  };
  
  // 回忆搜索
  recallMemory: {
    type: 'message-search';
    search: {
      query: string;
      filter?: MessageFilter;
    };
  };
  
  // 安全加固（v0.16.x：JSON替代pickle）
  security: {
    serialization: 'json';         // 替代pickle
    sandboxServerSeparation: boolean;
    transportSecurity: TransportSecurity;
  };
}
```

---

## 六、流式UI更新

### 6.1 流式UI组件

```typescript
interface StreamingUIComponents {
  // 思考展示
  thinkingDisplay: {
    component: 'ThinkingBox';
    collapsible: boolean;
    realTime: boolean;
    showProgress: boolean;
  };
  
  // 推理展示
  reasoningDisplay: {
    component: 'ReasoningTree';
    expandable: boolean;
    stepByStep: boolean;
    highlightDecisions: boolean;
  };
  
  // 工具调用展示
  toolDisplay: {
    component: 'ToolCard';
    showArguments: boolean;
    showResult: boolean;
    collapsible: boolean;
  };
  
  // 进度展示
  progressDisplay: {
    component: 'ProgressBar';
    stages: ProgressStage[];
    estimatedTime: boolean;
  };
  
  // 中间结果展示
  intermediateResults: {
    component: 'IntermediatePanel';
    live: boolean;
    diff: boolean;
  };
}
```

### 6.2 流式交互模式

```typescript
interface StreamingInteraction {
  // 用户可中断
  interruptible: boolean;
  
  // 用户可暂停
  pausable: boolean;
  
  // 用户可修改方向
  redirectable: boolean;
  
  // 用户可追问
  followUpSupport: boolean;
  
  // 进度可见
  progressVisible: boolean;
}
```

### 6.3 渐进式信息披露

```typescript
interface ProgressiveDisclosure {
  // 信息分层
  layers: {
    // 高层概览
    overview: {
      show: 'always' | 'on-demand';
      detail: 'minimal' | 'summary' | 'full';
    };
    
    // 详细过程
    details: {
      show: 'on-demand' | 'auto-expand';
      expandable: boolean;
    };
    
    // 原始数据
    rawData: {
      show: 'developer-mode';
      format: 'json' | 'yaml' | 'xml';
    };
  };
  
  // 用户偏好
  preferences: {
    autoExpand: boolean;
    detailLevel: DetailLevel;
    formatPreference: FormatPreference;
  };
}
```

---

## 七、Voice的特殊考虑

### 7.1 语音UX设计

```typescript
interface VoiceUX {
  // 反馈机制
  feedback: {
    // 听觉反馈
    auditoryCues: AuditoryCue[];
    
    // 视觉反馈
    visualCues: VisualCue[];
    
    // 触觉反馈
    hapticCues: HapticCue[];
  };
  
  // 错误处理
  errorHandling: {
    // 未理解
    notUnderstood: ResponseStrategy;
    
    // 多说话人
    multiSpeaker: HandlingStrategy;
    
    // 噪声环境
    noisyEnvironment: AdaptationStrategy;
  };
  
  // 隐私
  privacy: {
    onDeviceProcessing: boolean;
    endToEndEncryption: boolean;
    dataRetention: DataRetentionPolicy;
  };
}
```

### 7.2 多模态融合

```typescript
interface MultimodalFusion {
  // 多模态输入
  inputs: {
    voice: VoiceInput;
    text: TextInput;
    image: ImageInput;
    gesture: GestureInput;
    gaze: GazeInput;
  };
  
  // 多模态理解
  understanding: {
    crossModalAlignment: CrossModalAligner;
    multimodalGrounding: MultimodalGrounding;
    contextualInterpretation: ContextualInterpreter;
  };
  
  // 多模态输出
  outputs: {
    voice: VoiceOutput;
    text: TextOutput;
    visual: VisualOutput;
    haptic: HapticOutput;
  };
  
  // 协调
  coordination: {
    modalitySelection: ModalitySelector;
    synchronization: Synchronizer;
    conflictResolution: ConflictResolver;
  };
}
```

---

## 八、Realtime的工具调用

### 8.1 流式工具调用

```typescript
interface StreamingToolCalls {
  // 工具调用流
  callStream: AsyncIterable<ToolCallEvent>;
  
  // 事件类型
  events: {
    callStart: ToolCallStartEvent;
    argumentsDelta: ToolCallArgumentsDelta;
    callComplete: ToolCallCompleteEvent;
    executionStart: ExecutionStartEvent;
    executionProgress: ExecutionProgressEvent;
    executionComplete: ExecutionCompleteEvent;
    resultDelta: ResultDeltaEvent;
  };
  
  // 并行调用
  parallel: {
    enabled: boolean;
    maxParallel: number;
  };
  
  // 错误处理
  errorHandling: {
    retry: RetryPolicy;
    fallback: FallbackStrategy;
    notifyUser: boolean;
  };
}
```

### 8.2 Realtime的MCP集成

```typescript
interface RealtimeMCP {
  // MCP over Realtime
  mcpStream: AsyncIterable<MCPEvent>;
  
  // 工具发现
  discovery: {
    streamTools(): AsyncIterable<Tool>;
  };
  
  // 工具调用
  call: {
    streamCall(tool: Tool, args: any): AsyncIterable<ToolResult>;
  };
  
  // 安全认证（Claude Code v2.1.183修复）
  auth: {
    oauth: OAuthConfig;
    sessionManagement: SessionManager;
    tokenRefresh: TokenRefresher;
  };
}
```

---

## 九、Realtime的可观测性

### 9.1 实时监控

```typescript
interface RealtimeMonitoring {
  // 延迟监控
  latency: {
    timeToFirstToken: HistogramMetric;
    interTokenLatency: HistogramMetric;
    endToEndLatency: HistogramMetric;
    roundTripTime: HistogramMetric;
  };
  
  // 流式健康
  streamHealth: {
    streamCompleteness: number;
    streamErrors: number;
    reconnectionRate: number;
    bufferedTokens: number;
  };
  
  // 资源监控
  resources: {
    activeConnections: number;
    memoryUsage: number;
    bandwidthUsage: number;
    cpuUsage: number;
  };
  
  // 实时告警
  alerts: {
    highLatency: Alert;
    streamBroken: Alert;
    resourceExhausted: Alert;
  };
}
```

### 9.2 实时分析

```typescript
interface RealtimeAnalytics {
  // 用户体验指标
  uxMetrics: {
    perceivedLatency: number;          // 用户感知延迟
    interactionSmoothness: number;
    interruptionRate: number;
    completionRate: number;
  };
  
  // 业务指标
  businessMetrics: {
    taskCompletionRate: number;
    userSatisfaction: number;
    engagementTime: number;
    returnRate: number;
  };
}
```

---

## 十、Realtime的可扩展性

### 10.1 水平扩展

```typescript
interface RealtimeScaling {
  // 连接扩展
  connectionScaling: {
    maxConnectionsPerNode: number;
    loadBalancing: LoadBalancer;
    sessionAffinity: boolean;
  };
  
  // 流处理扩展
  streamScaling: {
    streamPartitioning: boolean;
    parallelProcessing: number;
    backpressureHandling: BackpressureStrategy;
  };
  
  // 资源池化
  resourcePooling: {
    connectionPool: ConnectionPool;
    streamPool: StreamPool;
    workerPool: WorkerPool;
  };
}
```

### 10.2 边缘部署

```typescript
interface EdgeRealtime {
  // CDN边缘
  cdn: {
    enabled: boolean;
    edgeLocations: string[];
    cacheStrategy: CacheStrategy;
  };
  
  // WebRTC SFU
  sfu: {
    type: 'mediasoup' | 'janus' | 'livekit' | 'ion-sfu';
    deployment: 'self-hosted' | 'managed';
  };
  
  // 边缘推理
  edgeInference: {
    enabled: boolean;
    smallModelsAtEdge: string[];
  };
}
```

---

## 十一、Realtime的安全

### 11.1 实时安全挑战

```typescript
interface RealtimeSecurityChallenges {
  // 实时注入
  realtimeInjection: {
    audioInjection: 'voice deepfake';
    textInjection: 'real-time prompt injection';
  };
  
  // 中间人
  mitm: {
    transportSecurity: 'TLS 1.3+';
    certificatePinning: boolean;
  };
  
  // 数据泄露
  dataLeakage: {
    streamingData: 'in-flight encryption';
    audioStorage: 'encrypted at rest';
  };
  
  // 滥用
  abuse: {
    rateLimiting: boolean;
    abuseDetection: boolean;
    killSwitch: boolean;
  };
}
```

### 11.2 安全机制

```typescript
interface RealtimeSecurityMechanisms {
  // 认证
  authentication: {
    oauth: 'OAuth 2.0';
    apiKeys: boolean;
    sessionTokens: boolean;
  };
  
  // 授权
  authorization: {
    scopeBased: boolean;
    realtime: boolean;
    granular: boolean;
  };
  
  // 审计
  audit: {
    realtimeLogging: boolean;
    auditTrail: boolean;
    retentionPolicy: RetentionPolicy;
  };
  
  // 加密
  encryption: {
    transport: 'TLS 1.3';
    application: 'E2E optional';
    storage: 'AES-256';
  };
}
```

---

## 十二、Realtime的成本

### 12.1 成本模型

```typescript
interface RealtimeCostModel {
  // 按使用计费
  usage: {
    perMinute: number;              // 实时对话每分钟
    perToken: number;               // 流式token
    perConnection: number;          // 连接
    perBandwidth: number;           // 带宽
  };
  
  // 优化策略
  optimization: {
    modelSelection: boolean;        // 任务-模型匹配
    streamCompression: boolean;     // 流压缩
    connectionReuse: boolean;       // 连接复用
    intelligentBatching: boolean;   // 智能批处理
  };
  
  // 预算控制
  budget: {
    perSession: number;
    perUser: number;
    perDay: number;
    alertThreshold: number;
  };
}
```

---

## 十三、Realtime的应用场景

### 13.1 客户支持

- 实时语音对话
- 情感识别与共情
- 工具调用查询
- 升级到人工

### 13.2 教育辅导

- 实时答疑
- 语音互动
- 个性化反馈
- 进度跟踪

### 13.3 创意协作

- 实时头脑风暴
- 多模态创作
- 协作编辑
- 语音+视觉结合

### 13.4 编程辅助

- 实时语音编程
- 代码讲解
- 调试对话
- 工具集成

### 13.5 智能客服

- 24/7实时响应
- 多轮对话
- 上下文保持
- 个性化服务

---

## 十四、与其他系统的协作

### 14.1 与记忆系统的协作

- 流式记忆更新
- 跨会话持久化
- 用户画像实时演进

### 14.2 与编排系统的协作

- 长任务流式进度
- 后台运行
- 实时中断

### 14.3 与Computer Use的协作

- 视觉+语音融合
- 实时操控反馈
- 多模态决策

---

## 十五、总结

实时流式是AI助手系统的"神经系统"，让AI能够即时响应、连续对话、跨会话保留。

**关键特征**：
1. **Token级流**：毫秒级响应
2. **Realtime API**：WebSocket/WebRTC双向
3. **Voice**：原生语音交互
4. **跨会话持久**：用户级记忆
5. **可中断**：实时响应打断
6. **多模态融合**：文本/语音/视觉

**核心价值**：
- 用户体验最佳
- 真实连续对话
- 实时反馈
- 工业化能力

---

> 下一篇：[31_ops_engineering.md](./31_ops_engineering.md) · 运维工程
