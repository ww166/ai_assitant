# 03 · 记忆与知识（Memory & Knowledge）

> 3 层记忆 + Contextual Retrieval + 个人知识图谱。
> 借鉴 Letta memory_blocks 抽象 <sup>[已验证·官方](https://raw.githubusercontent.com/letta-ai/letta/main/README.md)</sup> + Anthropic Contextual Retrieval 思想 <sup>[待验证·Anthropic 博客]</sup>。

---

## 一、为什么是 3 层（不是 5 层或 8 层）

v2 设计的 5 层记忆 + 8 层经验传播体系偏向理论框架。v3 收敛到工业可落地形态：

| 层 | 名称 | 存储 | 容量 | 写入时机 | 检索方式 |
|----|------|------|------|---------|---------|
| L1 | Working Memory | 内存 / SQLite | ≤ 16K tokens | 每个 turn | 全量加载 |
| L2 | Episodic Memory | SQLite + JSON | 数千条事件 | turn 结束 | 向量 + 时间 |
| L3 | Long-term Knowledge | LanceDB (向量) + KG (DuckDB) | 百万级 chunk | 异步提取 | 混合检索 |

**理由**：
- 工业产品（Letta、Mem0、Anthropic Project）都收敛到 2-3 层；再多层只是理论漂亮，工程不必要
- v3 与 Claude Code 的 CLAUDE.md 风格项目记忆兼容（CLAUDE.md ≈ L3 的项目级子集）

---

## 二、Working Memory（工作记忆）

### 2.1 内容

```typescript
interface WorkingMemory {
  threadId: string;
  // 系统提示与长期上下文（高 cache 命中）
  systemPrompt: string;
  // 当前 turn 的状态
  currentTurn: {
    userInput: string;
    steps: AgentStep[];            // 推理步骤
    pendingToolCalls: ToolCall[];
    toolResults: ToolResult[];
    scratchpad: string;            // 自由文本
  };
  // 短期上下文窗口
  budget: {
    maxTokens: number;            // 8000-16000
    currentTokens: number;
  };
}
```

### 2.2 管理策略

- **每个 turn 重置 scratchpad**（避免脏数据）
- **systemPrompt + project context 走 Anthropic Prompt Cache**（命中时 90% 节省 <sup>[已验证·官方](https://raw.githubusercontent.com/anthropics/anthropic-cookbook/main/misc/prompt_caching.ipynb)</sup>）
- **超 80% 容量触发压缩**（LLMLingua 或本地 LLM 摘要）

### 2.3 Project Memory 加载顺序（借鉴 Claude Code）

v3 的项目级长期记忆（CLAUDE.md 风格）采用**Claude Code 同款 scope 优先级** <sup>[已验证·官方](https://code.claude.com/docs/en/memory.md)</sup>，从最宽到最窄顺序加载：

| Scope | 位置 | 用途 |
|-------|------|------|
| **Managed** | `/Library/Application Support/ClaudeCode/CLAUDE.md` (macOS) | 系统/IT 统一管理 |
| **User** | `~/.claude/CLAUDE.md` | 个人偏好（所有项目共享） |
| **Project** | `./CLAUDE.md` 或 `./.claude/CLAUDE.md` | 项目级（团队共享，走 git） |
| **Local** | `./CLAUDE.local.md` | 个人项目偏好（加 `.gitignore`） |

**v3 实现**：
- 把 v3 的 `~/.config/ai-assistant/profile.md` 映射到 **User** scope
- 把项目根的 `CLAUDE.md` 映射到 **Project** scope
- 加载顺序：Managed → User → Project → Local（后者覆盖前者，**不冲突**）
- 每个 scope 文件 **< 200 行**（超过会降低 LLM 遵循度，Claude Code 实测结论 <sup>[已验证·官方]</sup>）

### 2.4 Auto Memory（agent 自主学习）

v3 增加"**agent 自我积累的长期记忆**"（区别于 user 写的 CLAUDE.md），完全对齐 Claude Code 的 auto memory <sup>[已验证·官方](https://code.claude.com/docs/en/memory.md)</sup>：

- **谁写**：agent 自身（基于用户纠正、模式发现）
- **写什么**：build commands、debugging insights、用户偏好
- **存储**：`~/.local/share/ai-assistant/auto-memory/MEMORY.md`（每项目一个）
- **加载**：每个 session 启动时加载**前 200 行 或 25KB**（取先到者）
- **用户可编辑**：用户随时修改/删除，agent 不会覆盖
- **sub-agent 可拥有独立 auto memory**

**v3 增强**：auto memory 也可被 RAG 检索（用 embedding 索引），解决"只加载前 200 行"导致的冷启动遗漏。

---

## 三、Episodic Memory（情景记忆）

### 3.1 内容

```typescript
interface EpisodicEvent {
  id: string;
  threadId: string;
  timestamp: ISODate;
  type: 'turn' | 'task' | 'milestone' | 'failure' | 'success';
  summary: string;                 // LLM 生成的 1-2 句摘要
  // 关键指针
  refs: {
    checkpointIds: string[];
    artifactIds: string[];
    topicTags: string[];
  };
  // 情绪/重要度
  sentiment?: number;              // -1 to 1
  importance: number;              // 0 to 1（系统 + 用户可调）
}
```

### 3.2 写入策略

```
每个 turn 结束
  ↓
  background: extract_episode(turn_log)
  - 输入: user_input + agent_actions + outcome
  - 输出: { summary, tags, importance, sentiment }
  - 模型: 本地 3B Qwen（成本零）
  - 失败: 重试一次 + 记录
  ↓
  write to episodic table (SQLite)
```

### 3.3 检索策略

```python
def recall(query: str, top_k: int = 5) -> list[EpisodicEvent]:
    # 1. 向量检索（最近 30 天）
    vec = embed(query)
    candidates = lance.search("episodes", vec, top_k=20, time_window="30d")
    
    # 2. 重排序（用本地 cross-encoder）
    scored = rerank(candidates, query, top_k=top_k)
    
    # 3. 时间窗口保护（确保不全是旧事）
    return merge_recent_with_relevant(scored, recent_7d=3)
```

---

## 四、Long-term Knowledge（长期知识）

### 4.1 三类存储

| 存储 | 引擎 | 用途 |
|------|------|------|
| **Vector Store** | LanceDB (embedded) | chunk 检索、semantic search |
| **Knowledge Graph** | DuckDB + 边表 | 实体关系、因果链 |
| **Structured Records** | SQLite (项目表) | 项目元数据、用户偏好 |

### 4.2 RAG 流水线

```
文档进入 (PDF/MD/Notion export/web clip)
    ↓
[1] 解析: 文本提取 + 结构识别
    ↓
[2] 分块: 语义分块 (semantic chunking, 200-800 tokens)
    ↓
[3] Contextual Enrichment (借鉴 Anthropic Contextual Retrieval)
    - 给每 chunk 加 50-100 token 上下文（"该 chunk 来自 X 文档第 Y 节，关于 Z"）
    - 离线批处理，避免在线 LLM 成本
    ↓
[4] Embedding
    - 默认: text-embedding-3-small (cloud) 或 BGE-small (local)
    - 元数据记录 embedding model 版本（见 §6.2）
    ↓
[5] 入库
    - LanceDB: vector + metadata
    - DuckDB: 提取的实体/关系入知识图谱
    ↓
[6] 检索 (query-time)
    - Hybrid: BM25 + vector (RRF fusion)
    - Rerank: bge-reranker-base 或 Cohere Rerank
    - Top-k: 20 → 5 (rerank 后)
```

### 4.3 Anthropic Contextual Retrieval 的具体做法

> 来源：Anthropic 博客 *Introducing Contextual Retrieval* (2024) <sup>[待验证·Anthropic 官方博客]</sup>

**核心思想**：在 embedding 之前，给每个 chunk 注入"上下文"——即该 chunk 在源文档中的角色与位置。

**具体步骤**：
1. 用 LLM 给每个 chunk 生成 50-100 token 的 context string
   - 模板：`"<document_title>: <section>. 该 chunk 讨论: <brief>. 关键概念: <entities>."`
2. 把 context 拼到 chunk 前面，再 embedding
3. 检索时也用相同模板 query → 召回率显著提升

**个人场景的实现**：
- **批处理**：每月一次，离线 LLM 处理所有新文档
- **成本**：本地 Qwen2.5 7B 处理 1 万 chunk ≈ 几小时、零成本
- **不在线 LLM 处理**：避免每次插入新文档都触发云端 LLM

### 4.4 知识图谱

**节点类型**：
- Person, Project, Concept, Document, Task, Event

**边类型**：
- `person_works_on_project`, `project_uses_concept`, `document_references`, `event_occurred_at`

**实现**：
- 存储：DuckDB 单文件（嵌入式）
- 抽取：本地 LLM 做 NER + 关系抽取
- 查询：Cypher-like DSL → SQL 转译
- 用途：跨文档推理、"谁/什么/何时"的精确回答

> 借鉴 Mem0 / GraphRAG 思路 <sup>[已验证·子代理报告]</sup>，但用 DuckDB 替代专用图库，降低部署复杂度。

---

## 五、用户画像与偏好

```typescript
interface UserProfile {
  // 静态偏好
  preferences: {
    language: 'zh' | 'en';
    verbosity: 'terse' | 'normal' | 'detailed';
    tone: 'formal' | 'casual' | 'technical';
    tools_allowed: Record<string, PermissionLevel>;
  };
  // 动态习惯
  habits: {
    activeHours: TimeRange;          // "09:00-23:00"
    frequentTopics: TopicCount[];    // 最近 30 天主题
    commonWorkflows: WorkflowRef[];  // 常用工作流
  };
  // 长期目标
  goals: Goal[];
  // 隐私边界
  privacy: {
    piiRedaction: boolean;           // 输出前脱敏
    externalShareAllowed: boolean;   // 是否允许数据上云
    sensitiveTopics: string[];       // 永不入记忆
  };
}
```

**存储位置**：`~/.config/ai-assistant/profile.json`（明文）+ LanceDB（向量化偏好）

---

## 六、版本管理

### 6.1 记忆快照

每月 1 号自动生成"记忆快照"（含 working/episodic/long-term 全部）：

```
~/.local/share/ai-assistant/snapshots/
  ├── 2026-06-01.parquet
  ├── 2026-07-01.parquet
  └── ...
```

### 6.2 Embedding 版本

```python
# 每条向量化记录带 metadata
{
    "vector": [...],
    "metadata": {
        "embedding_model": "text-embedding-3-small",
        "embedding_model_version": "v3.0",
        "embedding_dim": 1536,
        "created_at": "2026-06-15T10:00:00Z"
    }
}
```

切换 embedding 模型时：
1. 新 chunk 用新模型 → 双写期
2. 旧 chunk 标记 `needs_reembed: true` → 后台迁移
3. 迁移完成后切换默认

### 6.3 删除与撤回

```python
# 立即硬删除 + 标记 cascade
def delete_user_data(scope: Literal['all', 'topic', 'thread']):
    if scope == 'all':
        confirm_required()  # 二次确认
    # SQLite + LanceDB + KG 三处一起删
    # 30 天后从快照也清除
```

---

## 七、与 LangGraph Checkpoint 的关系

LangGraph 公开文档强调"durable execution"——agent 可跨故障恢复 <sup>[已验证·官方](https://raw.githubusercontent.com/langchain-ai/langgraph/main/README.md)</sup>。v3 的 Checkpoint 设计与 LangGraph 一致：

| 概念 | v3 实现 | LangGraph 对应 |
|------|---------|---------------|
| Checkpoint | SQLite `checkpoints` 表 | `BaseCheckpointSaver` |
| Thread | `thread_id` | `thread_id` |
| State | `state` JSON | `StateGraph` state |
| Resume | `agent.resume(checkpoint_id)` | `graph.invoke(None, config)` |

> v3 不直接依赖 LangGraph 框架（避免引入 LangChain 依赖），但实现其核心模式。

---

## 八、跨会话一致性

### 8.1 用户识别
- 单机系统：使用 `~/.config/ai-assistant/user_id`（UUID）
- 显式用户切换：`/switch-user <name>`

### 8.2 项目上下文
- 每个项目根目录放 `.ai-assistant/CLAUDE.md`（项目级 system context）
- 自动注入到该目录下任何会话的 working memory
- 项目记忆与全局记忆分离存储

### 8.3 记忆冲突处理
- 新提取的事实若与已有事实矛盾 → 标记 `needs_review`
- 用户可在 TUI 中确认保留哪个

---

## 九、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 5 层记忆（working/episodic/semantic/procedural/external） | 3 层（working/episodic/long-term） | semantic/procedural 并入 long-term |
| 8 层经验传播体系 | L1-L3 + 1 个 L7（监测） | 个人场景不需要 L4-L6 团队/系统级 |
| Mem0 / Letta / Zep / Cognee 详细对比 | 默认 Letta memory_blocks 风格 + LanceDB | 减少选型负担 |
| GraphRAG 复杂图查询 | DuckDB 嵌入式 + Cypher-like DSL | 个人场景用不到复杂图操作 |

---

> 下一篇：[04_model_routing.md](./04_model_routing.md) — 模型路由
