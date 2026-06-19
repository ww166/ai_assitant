# 17 · 交互范式（Interaction Paradigms）

> 交互能力1：系统与用户的交互方式——同步/异步/流式/Realtime/Voice等。⭐ V2整合Realtime Streaming

---

## 一、定位

V2_17整合了V1的：
- V1_18_user_interaction（用户交互）的交互部分
- V1_30_realtime_streaming（实时流式）⭐

V2将"Realtime"、"Streaming"、"Voice"统一作为**交互范式**的子方式，而非独立能力。

---

## 二、交互范式的分类

```
交互范式（Interaction Paradigms）
├─ 时序维度
│  ├─ 同步交互
│  ├─ 异步交互
│  └─ 流式交互
├─ 通道维度
│  ├─ 文本交互
│  ├─ 语音交互（Voice）
│  ├─ 视频交互
│  └─ 多模态交互
├─ 实时性维度
│  ├─ 阻塞响应
│  ├─ 流式响应（SSE）
│  └─ 实时交互（Realtime）
└─ 持续性维度
   ├─ 单次交互
   ├─ 会话内交互
   └─ 跨会话交互
```

---

## 三、同步交互

```typescript
interface SyncInteraction {
  // 一次性请求-响应
  request: Request;
  response: Response;
  
  // 阻塞等待
  blocking: true;
  
  // 适用
  bestFor: ['simple-queries', 'quick-tasks'];
}
```

---

## 四、异步交互

```typescript
interface AsyncInteraction {
  // 提交任务
  submit: TaskSubmission;
  
  // 任务ID
  taskId: string;
  
  // 状态查询
  status: TaskStatus;
  
  // 结果获取（稍后）
  result: Result;
  
  // 适用
  bestFor: ['long-tasks', 'background-jobs'];
}
```

---

## 五、流式交互（SSE）⭐

### 5.1 什么是流式交互

服务端可以**边生成边返回**，客户端**边接收边显示**。

### 5.2 流式架构

```typescript
interface StreamingInteraction {
  // 流类型
  streams: {
    thinking: AsyncIterable<ThinkingToken>;       // 思考流
    reasoning: AsyncIterable<ReasoningToken>;     // 推理流
    response: AsyncIterable<ResponseToken>;        // 响应流
    progress: AsyncIterable<ProgressUpdate>;      // 进度流
    toolCall: AsyncIterable<ToolEvent>;            // 工具调用流
  };
  
  // 传输协议
  transport: 'SSE' | 'WebSocket' | 'HTTP2';
  
  // 流控制
  flowControl: {
    backpressure: boolean;
    bufferSize: number;
  };
}
```

### 5.3 Token级流式响应

```typescript
class StreamingResponse {
  async *stream(prompt: string): AsyncIterable<Token> {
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

## 六、Realtime交互 ⭐ V2整合自V1_30

### 6.1 什么是Realtime交互

真正的双向实时通信，支持：
- 语音对话（实时）
- 实时打断
- 实时工具调用
- 跨会话持久化

### 6.2 Realtime架构

```typescript
interface RealtimeInteraction {
  // 连接
  connection: {
    transport: 'websocket' | 'webrtc';
    bidirectional: boolean;
    state: ConnectionState;
  };
  
  // 双向流
  bidirectional: {
    inputStream: {
      audio: AudioInputStream;
      text: TextInputStream;
      function: FunctionInputStream;
    };
    outputStream: {
      audio: AudioOutputStream;
      text: TextOutputStream;
      function: FunctionOutputStream;
    };
  };
  
  // 实时特性
  realtime: {
    voiceActivityDetection: VAD;
    interruptionHandling: boolean;
    functionCallRealTime: boolean;
    stateUpdates: StateUpdateHandler;
  };
}
```

### 6.3 Realtime vs 流式

| 维度 | 流式（SSE） | Realtime |
|------|------------|----------|
| 通信 | 单向 | 双向 |
| 延迟 | 中等（50-200ms） | 低（20-100ms） |
| 适合 | 文本长输出 | 语音对话 |
| 协议 | HTTP SSE | WebSocket/WebRTC |
| 中断 | 需客户端处理 | 原生支持 |

---

## 七、Voice交互

### 7.1 语音能力

```typescript
interface VoiceInteraction {
  // 语音识别（ASR）
  asr: {
    engine: 'whisper' | 'azure' | 'google' | 'openai-realtime';
    streaming: boolean;
    languages: string[];
  };
  
  // 语音合成（TTS）
  tts: {
    engine: 'elevenlabs' | 'azure' | 'openai-tts';
    voices: Voice[];
    streaming: boolean;
    emotion: boolean;
  };
  
  // 语音活动检测（VAD）
  vad: {
    enabled: boolean;
    sensitivity: number;
  };
  
  // 实时语音对话
  realtimeConversation: {
    turnManagement: TurnManagement;
    interruptionSupport: boolean;
  };
}
```

### 7.2 实时语音对话

```typescript
interface RealtimeVoiceConversation {
  // 对话状态
  state: 'listening' | 'thinking' | 'speaking' | 'idle';
  
  // 转弯管理
  turnManagement: {
    userSpeakingDetection: VAD;
    assistantSpeakingDetection: boolean;
    interruptionSupport: boolean;
  };
  
  // 上下文保持
  context: {
    conversationHistory: Turn[];
    semanticContext: Context;
  };
}
```

---

## 八、多模态交互

```typescript
interface MultimodalInteraction {
  // 输入模态
  inputs: {
    text: TextInput;
    voice: VoiceInput;
    image: ImageInput;
    gesture: GestureInput;
    gaze: GazeInput;
  };
  
  // 输出模态
  outputs: {
    text: TextOutput;
    voice: VoiceOutput;
    visual: VisualOutput;
    haptic: HapticOutput;
  };
  
  // 模态融合
  fusion: MultimodalFusion;
  
  // 模态协调
  coordination: ModalityCoordination;
}
```

---

## 九、交互范式的选择

### 9.1 选择矩阵

| 场景 | 推荐范式 | 理由 |
|------|----------|------|
| 简单查询 | 同步响应 | 简单直接 |
| 长任务 | 异步+轮询/SSE | 不阻塞 |
| 长输出 | 流式（SSE） | 边生成边显示 |
| 语音对话 | Realtime | 实时双向 |
| 视频交互 | Realtime (WebRTC) | 低延迟 |
| 文档编辑 | 多模态协作 | 综合交互 |

### 9.2 选择算法

```typescript
interface InteractionParadigmSelector {
  // 基于任务特征
  byTask(task: Task): Paradigm;
  
  // 基于用户偏好
  byUserPreference(pref: Preference): Paradigm;
  
  // 基于上下文
  byContext(context: Context): Paradigm;
}
```

---

## 十、跨会话交互

```typescript
interface CrossSessionInteraction {
  // 跨会话记忆
  memory: {
    shortTerm: ShortTermMemory;
    mediumTerm: MediumTermMemory;
    longTerm: LongTermMemory;
  };
  
  // 状态保存
  state: {
    checkpoint: Checkpoint;
    resume: (threadId: string) => Session;
  };
  
  // 连续性
  continuity: {
    userRecognized: boolean;
    contextPreserved: boolean;
    preferenceRecalled: boolean;
  };
}
```

---

##十一、交互的可中断性

```typescript
interface InterruptibleInteraction {
  // 用户可中断
  userInterrupt: boolean;
  
  // 用户可暂停
  userPause: boolean;
  
  // 用户可修改
  userModify: boolean;
  
  // 用户可追问
  userFollowUp: boolean;
}
```

---

## 十二、交互协议

### 12.1 协议层

```typescript
interface InteractionProtocol {
  // 传输协议
  transport: 'http' | 'websocket' | 'webrtc' | 'grpc';
  
  // 数据格式
  format: 'json' | 'protobuf' | 'msgpack';
  
  // 状态码
  statusCodes: StatusCode[];
  
  // 错误处理
  errorHandling: ErrorProtocol;
}
```

### 12.2 标准化

- **OpenAI Realtime API**
- **Anthropic Streaming**
- **WebSocket Standard**
- **WebRTC Standard**

---

## 十三、与其他能力的关系

### 13.1 上游

```
V2_17 交互范式 依赖：
├─ V2_05 输入理解（理解用户输入）
├─ V2_15 模型管理（多模态模型）
└─ V2_13 记忆知识（跨会话记忆）
```

### 13.2 下游

```
V2_17 交互范式 为以下服务：
├─ V2_18 用户关系（交互历史）
└─ V2_19 协作（多方交互）
```

---

## 十四、与V1的关系

V2_17整合了V1的：
- V1_18_user_interaction的交互部分 → V2_17
- V1_30_realtime_streaming ⭐ → V2_17（Realtime子方式）
- V1_30的Voice部分 → V2_17（Voice子方式）
- V1_30的Streaming部分 → V2_17（流式子方式）

**整合成果**：V1的1个文档（V1_30）作为子方式融入V2_17，避免独立成文档。

---

## 十五、兜底降级引用 ⭐ V2_32

V2_17交互范式的弹性能力依赖V2_32：

```typescript
interface InteractionResilience {
  // 连接中断的兜底
  connectionInterruption: {
    // 兜底：自动重连
    autoReconnect: 'V2_32.ReconnectStrategy';
    
    // 兜底：状态保存
    statePreservation: 'V2_32.Checkpoint';
    
    // 兜底：异步通知
    asyncNotification: 'V2_32.AsyncNotify';
    
    // 兜底：等待用户重连
    waitForUser: 'V2_32.HumanIntervention';
  };
  
  // 流中断的兜底
  streamInterruption: {
    // 流续传
    streamResume: 'V2_32.StreamResume';
    
    // 重发请求
    resendRequest: 'V2_32.Resend';
    
    // 降级为同步
    degradeToSync: 'V2_32.SyncMode';
  };
  
  // Realtime降级路径
  realtimeDegradation: {
    // Realtime → 流式
    toStreaming: 'V2_32.StreamingMode';
    
    // Realtime → 同步
    toSync: 'V2_32.SyncMode';
    
    // Realtime → 异步+通知
    toAsync: 'V2_32.AsyncMode';
  };
  
  // Voice特殊兜底
  voiceFallback: {
    // 语音失败 → 文本
    voiceToText: 'V2_32.AlternativeInterface';
    
    // 网络差 → 仅文本
    networkPoor: 'V2_32.TextOnly';
  };
}
```

**关键引用**：
- 连接中断重连 → V2_32 第七章"重试策略"
- 流续传 → V2_32 第六章"超时管理"
- Realtime降级 → V2_32 第十章"降级"
- 跨会话状态 → V2_32 第十二章"默认兜底值-缓存兜底"

---

## 十六、总结

V2_17交互范式是系统与用户交互的**完整体系**，将Realtime、Streaming、Voice统一为交互的不同维度。

**关键特征**：
1. **多范式**：同步/异步/流式/Realtime
2. **多通道**：文本/语音/视频/多模态
3. **跨会话**：状态保持与连续性
4. **可中断**：用户随时介入（V2_32兜底支撑）
5. **标准化**：基于业界协议
6. **弹性**：连接中断自动恢复

**核心价值**：
- 用户体验最佳
- 真实连续对话
- 实时反馈
- 工业级交互
- 弹性恢复

---

> 下一篇：[18_user_relationship.md](./18_user_relationship.md) - 交互能力2：用户关系
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 十七、Realtime深度设计 ⭐ V2.4新增

借鉴OpenAI Realtime API、Gemini Live、Cartesia Sonic、LiveKit的深度设计：

### 17.1 协议选择决策树

```typescript
interface ProtocolSelection {
  factors: {
    latencyRequirement: number;
    isBidirectional: boolean;
    needsMedia: boolean;
    browserSupport: boolean;
    scalability: number;
  };
  
  // 决策规则
  rules: [
    { condition: 'latency < 200ms && bidirectional && media', choice: 'webrtc' },
    { condition: 'latency < 300ms && bidirectional && !media', choice: 'websocket' },
    { condition: 'isReadOnly && !bidirectional', choice: 'sse' },
  ];
  
  // 借鉴LiveKit（开源WebRTC SFU）
  liveKit: {
    deployment: 'self-hosted' | 'managed';
    scalability: 'SFU架构';
    features: ['video', 'audio', 'data'];
  };
}
```

### 17.2 背压处理

```typescript
interface BackpressureHandling {
  detection: {
    bufferHighWatermark: number;
    clientLagThreshold: number;
  };
  
  clientStrategy: 'pause' | 'drop' | 'coalesce';
  
  serverStrategy: {
    buffer: 'ring-buffer';
    overflow: 'drop-oldest';
    flowControl: {
      adaptiveRate: boolean;
      ackMechanism: boolean;
    };
  };
}
```

### 17.3 中断恢复

借鉴LangGraph interrupt机制：

```typescript
interface InterruptionRecovery {
  detection: {
    userStopped: boolean;
    timeoutReached: boolean;
    errorOccurred: boolean;
  };
  
  statePreservation: {
    currentState: State;
    pendingActions: Action[];
    partialResults: Result[];
  };
  
  recovery: {
    resumeFromCheckpoint: boolean;
    summarizeThenContinue: boolean;
  };
}
```

### 17.4 语音活动检测（VAD）

```typescript
interface VoiceActivityDetection {
  // 借鉴OpenAI Realtime VAD
  vad: {
    enabled: boolean;
    type: 'server-vad' | 'semantic-vad';
    silenceThreshold: number;
    minSpeechDuration: number;
    minSilenceDuration: number;
  };
  
  // 打断支持
  interruption: {
    enabled: boolean;
    flushUserAudio: boolean;
    responseCancel: boolean;
  };
}
```

**关键引用**：V2_34 深度分析 - Realtime流式

> 下一篇：[18_user_relationship.md](./18_user_relationship.md) - 交互能力2：用户关系
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 深度分析：[34_deep_design_analysis.md](./34_deep_design_analysis.md)
