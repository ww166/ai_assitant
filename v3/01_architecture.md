# 01 · 整体架构（Architecture）

> v3 的系统骨架。所有能力文档（02–08）都基于此架构。

---

## 一、设计目标与硬约束

| 约束 | 数值/行为 | 来源 |
|------|----------|------|
| 主硬件 | Apple M1, 16 GB 统一内存, macOS 26 | 用户实际硬件 |
| 主力本地模型 | 7B–9B Q4_K_M 量化（Ollama / MLX） | 训练知识中可信的实测区间 <sup>[已验证·子代理报告]</sup> |
| 长上下文本地模型 | 3.8B 128K（如 Phi-3.5-mini） | 训练知识中可信 <sup>[已验证·子代理报告]</sup> |
| 云端主力 | Claude Opus 4.6 / Sonnet 4.6 + OpenAI GPT-5.2 + DeepSeek V3 | 行业 SOTA <sup>[待验证]</sup> |
| 首 token 延迟（p95） | 本地 ≤ 800 ms；云端 ≤ 3 s；Realtime ≤ 1 s | v3 内部 SLA |
| 单会话 token 预算 | ≤ 1M（含 prompt cache 复用） | v3 内部 SLA |
| 离线运行 | 必须可，核心路径不依赖云端 | v3 硬约束 |
| 全链路 trace | 100% 覆盖（OTel GenAI semconv） | 工业实践 <sup>[已验证·子代理报告]</sup> |

---

## 二、五层架构（v3 标准模型）

```
┌──────────────────────────────────────────────────────────────────────┐
│ L5 · 用户交互层                                                       │
│   - CLI (Claude Code 风格：REPL + 工具调用)                            │
│   - Web UI (Tauri/Electron 单窗口)                                    │
│   - Voice I/O (Realtime API / Whisper + TTS)                          │
│   - 系统级通知 (macOS Notification Center / Shortcuts)                │
├──────────────────────────────────────────────────────────────────────┤
│ L4 · 编排服务层                                                       │
│   - Session Manager (会话生命周期、断点恢复)                            │
│   - Task Manager (任务分解、依赖图、checkpoint)                        │
│   - Knowledge Service (记忆读写、RAG 检索、知识图谱查询)                │
│   - Evaluation Service (离线/在线评估、回归测试)                        │
├──────────────────────────────────────────────────────────────────────┤
│ L3 · 智能体协作层 (Agent Collaboration)                                 │
│   - Main Agent: 单进程主对话循环 (借鉴 Claude Code 架构)                │
│   - Sub-Agents: 隔离上下文的子任务 (借鉴 Claude Code Task tool)         │
│   - Permission Gate: 危险操作显式授权                                  │
│   - Tool Sandbox: 沙箱内执行高风险工具                                  │
├──────────────────────────────────────────────────────────────────────┤
│ L2 · 核心能力层 (Core Capability)                                      │
│   - 输入理解 (multimodal: text/image/audio)                           │
│   - 规划与任务分解 (HTN/CoT/ReAct)                                     │
│   - 工具调用 (JSON schema + function calling)                         │
│   - 记忆读写 (working / episodic / long-term)                          │
│   - 评估自检 (self-critic + judge model)                              │
├──────────────────────────────────────────────────────────────────────┤
│ L1 · 基础设施层 (Foundation)                                           │
│   - LLM Gateway: LiteLLM proxy (本地 OpenAI 兼容端口)                  │
│   - 本地推理: Ollama (易用) / MLX (性能) / llama.cpp (细粒度)            │
│   - Vector DB: LanceDB (本地嵌入式 / 列式)                              │
│   - KV / Structured: SQLite + DuckDB (分析查询)                       │
│   - Sandbox: Docker + macOS Seatbelt (双层防御)                        │
│   - Observability: OpenTelemetry → Langfuse (本地 self-host)           │
│   - Secrets: macOS Keychain                                           │
└──────────────────────────────────────────────────────────────────────┘
```

> **设计依据**：Claude Code 公开的工程做法表明，**单一主 agent + 隔离 sub-agent + 工具沙箱** 是当前生产级个人 AI 助手的标准形态；真多 agent 协作（AutoGen / LangGraph 多 role）目前主要在开发框架层面，而非用户面产品。 <sup>[已验证·子代理报告]</sup>

---

## 三、二维能力矩阵（任务能力 × 元能力）

### 3.1 任务能力（对用户的能力）

| 能力 | 文档 | 核心抽象 |
|------|------|---------|
| **输入理解** | 02_agent_runtime §4 | 多模态 → 内部表示 |
| **任务规划** | 02_agent_runtime §3 | HTN + ReAct |
| **工具调用** | 05_tools_mcp | JSON schema + sandbox |
| **记忆读写** | 03_memory_knowledge | 3 层 + RAG |
| **结果交付** | 02_agent_runtime §7 | Deliverable 验证 + 反思 |
| **交互范式** | 02_agent_runtime §6 | 同步/异步/Realtime |

### 3.2 元能力（对自身的能力）

| 能力 | 文档 | 核心抽象 |
|------|------|---------|
| **可观测** | 07_observability | OTel trace + Langfuse |
| **弹性** | 06_resilience | 重试/熔断/降级链 |
| **安全** | 08_safety | OWASP LLM Top 10 防御 |
| **成本** | 04_model_routing | 路由 + cache + budget |
| **评估** | 09_implementation | 离线/在线回归 |

> **关键简化**：v2 的 6 个元能力（V2_23-V2_28 + V2_32）在 v3 合并为 5 个；v2 的 6 个任务能力合并为 6 个（无变化），但去除了与"元能力"的边界重叠。

---

## 四、核心数据流（一次典型交互）

```
用户输入 (text/voice/image)
    │
    ▼
[L5] UI 解析 → 归一化为 UserTurn
    │
    ▼
[L4] Session Manager
    │  加载 thread_state、working memory、user profile
    ▼
[L3] Main Agent
    │  1) 读 working memory + episodic recall (≤2K tokens)
    │  2) 决定是否需要 RAG / 工具调用
    │  3) 调用 LLM (via LLM Gateway, with prompt cache)
    │  4) 解析 tool_calls → Permission Gate
    │  5) Sandbox 执行工具
    │  6) 写回 working memory
    │  7) 评估自检 (self-critic)
    │  8) 增量写 episodic / long-term memory
    ▼
[L4] Task Manager
    │  若任务有副作用 → 落 checkpoint + 异步通知
    ▼
[L5] Stream 交付 (text token / file / desktop action)
    │
    ▼
[全链路] OTel span + Langfuse 记录
```

**关键属性**：
- 步骤 1-6 在 1 个用户回合内可循环多次（ReAct loop）
- 步骤 7 触发时延 ≤ 200ms 内的本地 LLM 自评；云端主 LLM 复用 prompt cache
- 步骤 8 是异步后台，不阻塞响应

---

## 五、部署拓扑（M1 16GB 单机版）

```
┌────────────────────────────────────────────────────┐
│  macOS 26 (Apple M1, 16 GB)                         │
│  ┌──────────────────────────────────────────────┐  │
│  │  Main Process (Python / Rust)                 │  │
│  │  - Agent runtime                              │  │
│  │  - Session / Task / Knowledge Service         │  │
│  └──────┬───────────────────────────────────────┘  │
│         │                                            │
│  ┌──────▼──────┐  ┌────────────┐  ┌────────────┐  │
│  │ Ollama      │  │ LiteLLM    │  │ Langfuse   │  │
│  │ (本地 LLM)  │  │ (Gateway)  │  │ (本地观测) │  │
│  │ :11434      │  │ :4000      │  │ :3000      │  │
│  └──────┬──────┘  └─────┬──────┘  └────────────┘  │
│         │               │                           │
│  ┌──────▼───────────────▼──────────────────────┐    │
│  │  SQLite (会话/KV) + LanceDB (向量) + DuckDB │    │
│  └────────────────────────────────────────────┘    │
│                                                     │
│  ┌──────────────────────────────────────────────┐  │
│  │  Docker (Computer Use Sandbox)               │  │
│  │  - Xvfb + VNC + 隔离网络                      │  │
│  │  - Seatbelt 二次沙箱 (Apple macOS sandbox)    │  │
│  └──────────────────────────────────────────────┘  │
│                                                     │
│  ┌──────────────────────────────────────────────┐  │
│  │  Apple Foundation Models (系统级 3B on-device)│  │
│  │  - 短文本/分类/抽取/快速响应                    │  │
│  │  - 完全离线、零成本                              │  │
│  └──────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────┘
         │
         │ HTTPS (outbound only, 显式白名单)
         ▼
  ┌──────────────────┐
  │ Anthropic API    │
  │ OpenAI API       │
  │ DeepSeek API     │
  │ (云端回退)        │
  └──────────────────┘
```

**硬件说明**：
- Ollama 占 ~5–6 GB（加载 7B Q4_K_M 模型后）
- 系统 + IDE + 浏览器占 ~6–8 GB
- **可用内存余量 ~2–4 GB**，因此**单进程同时只能加载 1 个 7B 模型**；切换模型需 unload/load
- macOS 26 Foundation Models 是 on-device 3B，**与 Ollama 共存可走 Apple 私有 NPU 路径不占主内存** <sup>[已验证·子代理报告]</sup>

---

## 六、关键架构决策（ADR 风格）

> 每条 ADR 含：决策、理由、后果、替代方案。

### ADR-001：单一主 agent + 隔离 sub-agent
- **决策**：所有用户面对交互走 Main Agent；重型子任务（长 RAG、大文件分析、多步浏览器）通过 sub-agent 隔离上下文
- **理由**：Claude Code 公开做法；避免多 agent 通信开销；保持调试可解释
- **后果**：sub-agent 上下文不共享 → 需要显式 write-back；任务长时成本增加
- **替代**：真多 agent（AutoGen / LangGraph group chat）—— 留作 [04_model_routing] 的可选扩展，但默认不启用

### ADR-002：本地默认 + 云端增强
- **决策**：所有"日常"任务走 Ollama（Qwen2.5 7B / Phi-3.5-mini 3.8B）；复杂推理、长上下文、多模态走云端
- **理由**：用户硬件 M1 16GB 本地可承受 7B；零成本、零延迟、隐私优先
- **后果**：需 LiteLLM 路由层（详见 [04_model_routing]）；本地模型质量上限低于云端 SOTA
- **替代**：纯云端 — 隐私和成本问题；纯本地 — 质量上限

### ADR-003：Anthropic Prompt Caching 作为成本/延迟优化核心
- **决策**：所有 Anthropic 调用必须使用 prompt cache（automatic 模式）
- **理由**：官方文档承诺"成本节省最高 90%，延迟降低 >2x" <sup>[已验证·官方](https://raw.githubusercontent.com/anthropics/anthropic-cookbook/main/misc/prompt_caching.ipynb)</sup>
- **后果**：prompt 模板必须结构化（system + 长期上下文 + 工具定义 三段固定）
- **替代**：GPTCache 语义级缓存 — 作为二级缓存叠加（见 [04_model_routing]）

### ADR-004：沙箱内执行所有高风险工具
- **决策**：Computer Use、Browser Use、Shell 命令、文件删除、网络外发统一走 Docker + macOS Seatbelt 双层沙箱
- **理由**：OWASP LLM01:2025 Prompt Injection 防御需纵深隔离 <sup>[已验证·官方](https://genai.owasp.org/llm-top-10/)</sup>
- **后果**：开发复杂度增加；需要 macOS sandbox profile 维护
- **替代**：纯进程级权限 — 不接受

### ADR-004a：Permission Gate 是执行层，不是意图层
- **决策**：Permission Gate 必须由应用代码强制执行，**不能**依赖 LLM 自律
- **理由**：Claude Code 官方文档原话："Permission rules are enforced by Claude Code, not by the model. Instructions in your prompt or CLAUDE.md shape what Claude tries to do, but they don't change what Claude Code allows." <sup>[已验证·官方](https://code.claude.com/docs/en/permissions.md)</sup>
- **后果**：必须实现独立于 LLM 的执行检查点；system prompt 仅用于引导意图
- **替代**：仅靠 prompt 工程 — 不接受（被 OWASP LLM01 攻破风险太高）

### ADR-005：Langfuse 自我托管（自部署）
- **决策**：观测性数据全部本地（Langfuse self-host），不外发
- **理由**：观测数据含完整 prompt/response，是高敏感信息
- **后果**：需 Docker Compose 维护 Langfuse + Postgres + ClickHouse
- **替代**：Langfuse Cloud — 隐私和成本问题；纯 stdout 日志 — 不可查询

### ADR-006：3 层记忆（不做 5 层/8 层）
- **决策**：working / episodic / long-term 三层 + Contextual Retrieval 增强
- **理由**：Letta 的 memory_blocks 抽象可直接落地；与 Anthropic Contextual Retrieval 工程做法一致 <sup>[待验证·Anthropic 博客]</sup>
- **后果**：长期记忆质量依赖提取 pipeline；需定期反思整理
- **替代**：纯 RAG（无 episodic）— 失去个人时间线感；纯上下文（无 long-term）— token 爆炸

---

## 七、与其他 v3 文档的关系

```
00_README ──┐
            ├── 01_architecture (本文) ← 基础
01_arch ────┤
            ├── 02_agent_runtime (基于主 agent + sub-agent)
            ├── 03_memory_knowledge (基于 3 层 + RAG)
            ├── 04_model_routing (基于 LiteLLM + Ollama)
            ├── 05_tools_mcp (基于 sandbox)
            ├── 06_resilience (跨切)
            ├── 07_observability (跨切)
            ├── 08_safety (跨切)
            └── 09_implementation (整合落地)
```

> 下一篇：[02_agent_runtime.md](./02_agent_runtime.md) — 智能体运行时
