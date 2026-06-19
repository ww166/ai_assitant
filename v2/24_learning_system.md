# 24 · 学习系统（Learning System）

> 系统元能力2：持续学习——经验积累、知识学习、决策反思。

---

## 一、定位

V2_24整合了V1_17_learning_system的核心内容。

---

## 二、学习类型

```typescript
type LearningType = 
  | 'experience'           // 经验学习
  | 'feedback'             // 反馈学习
  | 'meta'                 // 元学习
  | 'supervised'           // 监督学习
  | 'reinforcement'        // 强化学习
  | 'self-supervised';     // 自监督学习
```

---

## 三、经验积累

### 3.1 经验结构

```typescript
interface Experience {
  id: string;
  timestamp: Date;
  task: Task;
  actions: Action[];
  decisions: Decision[];
  results: Result[];
  outcomes: Outcome;
  reflections: Reflection[];
  importance: number;
}
```

### 3.2 经验采集

- 自动采集（执行过程）
- 手动标注（用户/管理员）

### 3.3 经验检索

- 基于情境
- 基于相似度
- 基于任务类型

---

## 四、决策反思

### 4.1 反思流程

```
执行 → 结果观察 → 因果分析 → 决策评价 → 教训提取 → 知识更新
```

### 4.2 反思类型

- **任务反思**：任务结果如何
- **决策反思**：决策是否正确
- **推理反思**：推理是否正确
- **元反思**：反思方法是否有效

---

## 五、知识图谱构建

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

## 六、强化学习

### 6.1 奖励信号

- 任务成功/失败
- 用户反馈
- 质量评估

### 6.2 探索与利用

- ε-greedy
- UCB
- Thompson Sampling

---

## 七、学习的稳定性

- A/B测试
- 回滚机制
- 渐进部署

---

## 八、与其他能力的关系

```
V2_24 学习 依赖：
├─ V2_09 任务执行（提供经验）
├─ V2_13 记忆知识（存储学习成果）
└─ V2_25 能力习得（能力层面的学习）
```

---

## 九、与V1的关系

V2_24保留V1_17的核心内容。

---

## 十、多层经验传播引擎 ⭐ V2.3新增

V2_24作为多层经验传播体系（V2_33）的**核心升级引擎**，实现L1→L8的跨层次经验流动：

### 10.1 升级引擎在多层体系中的角色

```typescript
interface LearningEngineInMLEPS {
  // 升级引擎负责L1→L8的所有层次间升级
  
  // L1→L2：会话经验 → 兴趣模式
  sessionToInterest: {
    detection: '多次出现的模式';
    gate: '≥3次 [质量≥0.7]';
  };
  
  // L2→L3：兴趣模式 → 个人画像
  interestToProfile: {
    detection: '稳定≥2周';
    gate: '跨领域一致性';
  };
  
  // L3→L4：个人画像 → 团队共享（需授权）
  profileToTeam: {
    detection: '用户授权';
    gate: '匿名化通过';
  };
  
  // L4→L5：团队实践 → 领域模式
  teamToDomain: {
    detection: '≥3个团队验证';
    gate: '效果显著';
  };
  
  // L5→L6：领域模式 → 全局知识
  domainToGlobal: {
    detection: '跨域一致';
    gate: '≥4个领域验证';
  };
  
  // L6→L7：全局知识 → 监测洞察
  globalToMonitoring: {
    detection: '可监测化';
    gate: '指标可量化';
  };
  
  // L7→L8：监测洞察 → 元系统反思
  monitoringToMeta: {
    detection: '模式异常';
    gate: '反思价值高';
  };
}
```

### 10.2 升级质量门控

```typescript
interface LearningQualityGate {
  // 数量门控
  quantity: {
    minOccurrences: number;          // 默认10
    timeWindow: number;              // 默认7天
  };
  
  // 质量门控
  quality: {
    minScore: number;                // 默认0.7
    evalMethod: 'multi-criteria';
  };
  
  // 多样性门控
  diversity: {
    minContexts: number;             // 默认3
    minDomains: number;              // 默认2
  };
  
  // 时间门控
  temporal: {
    minDuration: number;             // 默认7天
    maxDecay: number;                // 默认30天
  };
}
```

### 10.3 反馈应用引擎

借鉴Netflix推荐和Constitutional AI：

```typescript
interface FeedbackApplicationEngine {
  // L8→L1的反馈应用
  topDownApplication: {
    relevanceScoring: boolean;        // 相关性评分
    timingJudgment: boolean;          // 时机判断
    formatAdaptation: boolean;        // 形式适配
    effectTracking: boolean;          // 效果跟踪
  };
  
  // 渐进式集成
  progressiveIntegration: {
    stages: ('observe' | 'hint' | 'recommend' | 'default' | 'enforce')[];
    stageAdvancement: '基于效果';
  };
}
```

### 10.4 衰减与遗忘

```typescript
interface DecayAndForgetting {
  // 时间衰减
  timeDecay: {
    function: 'exponential';
    halfLife: number;                // 默认14天
  };
  
  // 重要性加权
  importanceWeight: boolean;
  
  // 重新激活
  reactivation: {
    onUse: boolean;
    onRelevance: boolean;
  };
}
```

**关键引用**：V2_33 多层经验传播体系（完整的8层架构与升级机制）

> 下一篇：[25_capability_evolution.md](./25_capability_evolution.md) - 能力习得
> 关联：[33_multi_layer_experience_system.md](./33_multi_layer_experience_system.md)（完整的经验传播体系）
