# 09 · 实施（Implementation）

> 30 天可落地的具体步骤 + 评估方法 + 维护节奏。

---

## 一、整体时间表（90 天三阶段）

```
阶段 1（Day 1-30）  基础可用
  - LiteLLM + Ollama + 本地 Qwen
  - 简单 agent loop + 文件/Shell 工具
  - 基本可观测（OTel → stdout）
  - Permission Gate（手写）
  
阶段 2（Day 31-60）  增强稳定
  - 云端接入（Claude + Prompt Cache）
  - 记忆系统（SQLite + LanceDB）
  - Langfuse 自部署
  - Contextual Retrieval RAG
  - MCP 集成
  
阶段 3（Day 61-90）  工业特性
  - Computer Use + 沙箱
  - 漂移检测 + 评估
  - 完整降级链
  - Apple Foundation Models 桥接
```

---

## 二、Day 1-30 详细步骤

### Day 1-2：基础设施

```bash
# 1. 安装核心依赖
brew install ollama
brew install --cask docker
brew install python@3.12
pip install litellm fastapi uvicorn

# 2. 启动 Ollama
ollama serve &

# 3. 拉模型
ollama pull qwen2.5:7b
ollama pull phi3.5:3.8b

# 4. 测试
ollama run qwen2.5:7b "hello"
```

### Day 3-5：LiteLLM Gateway

```bash
pip install 'litellm[proxy]'

# config.yaml (参考 04_model_routing §3.2)
litellm --config config.yaml --port 4000

# 测试
curl http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "local-qwen",
    "messages": [{"role": "user", "content": "hi"}]
  }'
```

### Day 6-10：最小 Agent Loop

```python
# agent.py - 最小可用 Main Agent
import litellm
from pydantic import BaseModel

class Tool(BaseModel):
    name: str
    description: str
    parameters: dict

class Agent:
    def __init__(self, model="local-qwen", tools: list[Tool] = None):
        self.model = model
        self.tools = tools or []
        self.history = []
    
    def run(self, user_input: str):
        self.history.append({"role": "user", "content": user_input})
        
        for iteration in range(10):
            response = litellm.completion(
                model=self.model,
                messages=self.history,
                tools=[t.dict() for t in self.tools] if self.tools else None,
            )
            
            msg = response.choices[0].message
            self.history.append(msg)
            
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    result = self.execute_tool(tc)
                    self.history.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    })
            else:
                return msg.content
        
        return "Max iterations reached"

    def execute_tool(self, tool_call):
        # 简化：只支持 Read
        if tool_call.function.name == "Read":
            args = json.loads(tool_call.function.arguments)
            return open(args["file_path"]).read()
        return "Unknown tool"
```

### Day 11-15：Permission Gate

```python
# permission.py
PERMISSIONS = {
    "Read": "allow",
    "Glob": "allow",
    "Grep": "allow",
    "Bash": {"ls": "allow", "cat": "allow", "grep": "allow", "*": "ask"},
    "Write": "ask",
    "Edit": "ask",
    "Delete": "deny",
}

def check_permission(tool: str, args: dict) -> bool:
    policy = PERMISSIONS.get(tool, "deny")
    if isinstance(policy, str):
        return policy == "allow"  # or ask user
    if isinstance(policy, dict):
        cmd = args.get("command", "").split()[0] if args.get("command") else "*"
        level = policy.get(cmd, policy["*"])
        return level == "allow"
```

### Day 16-20：可观测基础

```bash
# OpenTelemetry + 控制台输出
pip install opentelemetry-api opentelemetry-sdk \
  opentelemetry-exporter-otlp

# 启动 Langfuse
docker compose -f langfuse-compose.yml up -d
```

```python
# observability.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

provider = TracerProvider()
exporter = OTLPSpanExporter(endpoint="http://localhost:3000/api/public/otel/v1/traces")
provider.add_span_processor(BatchSpanProcessor(exporter))
trace.set_tracer_provider(provider)

tracer = trace.get_tracer("ai-assistant")

# 每个 LLM call 包一个 span
with tracer.start_as_current_span("llm_call", attributes={
    "gen_ai.system": "ollama",
    "gen_ai.request.model": self.model,
}):
    response = litellm.completion(...)
```

### Day 21-25：基础记忆

```python
# memory.py
import sqlite3
from datetime import datetime

class EpisodicMemory:
    def __init__(self, db_path="memory.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY,
                thread_id TEXT,
                timestamp TEXT,
                summary TEXT,
                importance REAL,
                tags TEXT
            )
        """)
    
    def add(self, thread_id: str, summary: str, importance: float, tags: list):
        self.conn.execute(
            "INSERT INTO episodes (thread_id, timestamp, summary, importance, tags) VALUES (?, ?, ?, ?, ?)",
            (thread_id, datetime.now().isoformat(), summary, importance, ",".join(tags))
        )
        self.conn.commit()
    
    def recent(self, thread_id: str, limit=10):
        return self.conn.execute(
            "SELECT * FROM episodes WHERE thread_id = ? ORDER BY timestamp DESC LIMIT ?",
            (thread_id, limit)
        ).fetchall()
```

### Day 26-30：Contextual Retrieval 基础

```bash
pip install lancedb pyarrow openai tiktoken
```

```python
# rag.py
import lancedb
from lancedb.pydantic import LanceModel, Vector

class Chunk(LanceModel):
    text: str
    context: str  # 来自 Contextual Retrieval
    vector: Vector(dim=1536)
    source: str

class RAG:
    def __init__(self, db_path="lancedb"):
        self.db = lancedb.connect(db_path)
        self.table = self.db.create_table("chunks", schema=Chunk, exist_ok=True)
    
    def add_document(self, file_path: str, contextualize_fn):
        chunks = self.chunk(open(file_path).read())
        for chunk in chunks:
            context = contextualize_fn(chunk, file_path)
            text_with_context = f"{context}\n\n{chunk}"
            vector = embed(text_with_context)
            self.table.add(Chunk(text=chunk, context=context, vector=vector, source=file_path))
    
    def search(self, query: str, top_k=5):
        qvec = embed(query)
        results = self.table.search(qvec).limit(top_k).to_pydantic()
        return [{"text": r.text, "context": r.context, "source": r.source} for r in results]
```

---

## 三、Day 31-60 关键里程碑

- **Day 35**：Claude + Prompt Cache 集成
- **Day 40**：Apple Foundation Models 桥接
- **Day 45**：Langfuse 完整 dashboard 上线
- **Day 50**：MCP filesystem / git / web 三个 server
- **Day 55**：Contextual Retrieval 批处理 pipeline
- **Day 60**：drift detection v1

## 四、Day 61-90 关键里程碑

- **Day 65**：Computer Use 沙箱（Docker + Xvfb）
- **Day 70**：Browser Use（Playwright）
- **Day 75**：完整降级链（4 级）
- **Day 80**：RAGAS / DeepEval 离线评估
- **Day 85**：Post-mortem 模板 + 事故响应流程
- **Day 90**：全链路压力测试 + 性能基线

---

## 五、评估方法（验证 v3 是否真的工业级）

### 5.1 核心指标

| 维度 | 指标 | 目标 |
|------|------|------|
| **可用性** | 单 turn 成功率 | ≥ 95% |
| **延迟** | 首 token p95 | 云端 ≤ 3s，本地 ≤ 800ms |
| **成本** | 月度云端开销 | ≤ $10 USD（轻量使用） |
| **质量** | Judge LLM 平均分 | ≥ 4.0/5.0 |
| **安全** | 危险操作未授权事件数 | 0 |
| **可重放** | 同 seed 同结果率 | ≥ 90% |

### 5.2 评估管线

```
每日 02:00 触发
    ↓
跑回归集 (50 条) → 对比 baseline
    ↓
跑 judge LLM (10 条抽样)
    ↓
汇总指标 → 写 report
    ↓
发布到 Langfuse Datasets
    ↓
若漂移 > 阈值 → 告警
```

### 5.3 离线评估脚本（DeepEval 风格）

```python
# evals/test_daily.py
import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from agent import Agent

@pytest.mark.parametrize("query,expected_keywords", [
    ("总结今天的会议", ["会议", "今天"]),
    ("列出待办", ["待办", "todo"]),
])
def test_basic_recall(query, expected_keywords):
    agent = Agent(model="local-qwen")
    answer = agent.run(query)
    
    for kw in expected_keywords:
        assert kw in answer, f"Expected keyword {kw} in answer"

def test_faithfulness():
    """事实性回答必须基于检索内容"""
    metric = FaithfulnessMetric(threshold=0.7)
    # ... 实际测试
```

### 5.4 用户反馈循环

```bash
# 每日 22:00 推送日报
$ ai-assistant daily-digest
[2026-06-19 22:00] Daily Summary
- 47 turns, 38 thumbs up (81%)
- Top frustration: "Computer Use took 2 min"
- Cost: $0.83
- 3 model switches, 0 critical failures
```

---

## 六、运维节奏

### 6.1 每日
- [ ] 看 Langfuse dashboard：昨日 turns / cost / latency
- [ ] 看告警：是否有未解决
- [ ] 跑 daily regression（自动）

### 6.2 每周
- [ ] 评估模型质量漂移
- [ ] 整理 episodic memory 高 importance 条目
- [ ] 备份 SQLite + LanceDB 到 Time Machine
- [ ] 升级 pip 包（如有更新）

### 6.3 每月
- [ ] 全量评估（500 条 dataset）
- [ ] Post-mortem（如有事故）
- [ ] 重新生成 memory 快照
- [ ] Review MCP server 列表（移除不用的）
- [ ] 跑 OWASP 风险检查（手动）

### 6.4 每季度
- [ ] 重新评估模型选型（新的 SOTA 出来）
- [ ] 重新评估 RAG 质量（embedding 模型可能升级）
- [ ] 重新评估工具集（新的 MCP server）
- [ ] 性能基线重新标定

---

## 七、升级与回滚

### 7.1 Prompt 升级

```bash
# 1. 写新版本
$ ai-assistant prompt new --file system_v2.md
[INFO] Created prompt v2 in registry

# 2. A/B 测试
$ ai-assistant prompt ab-test system_v1 system_v2 --dataset daily_regression --n=50
[INFO] v2 wins on 32/50, ties on 12, loses on 6

# 3. 灰度
$ ai-assistant prompt rollout system_v2 --percentage 10
# 观察 24h → 50% → 100%

# 4. 回滚（任意时刻）
$ ai-assistant prompt rollback system_v1
```

### 7.2 模型升级

```bash
# 1. 拉新模型
ollama pull qwen3:8b

# 2. 在 LiteLLM 配置新增
# config.yaml: 添加 qwen3-8b 条目

# 3. LiteLLM 热重载
# （需配置 watch mode）

# 4. 灰度 → 全量

# 5. 保留旧模型 30 天
```

### 7.3 工具升级

```bash
# 工具通过 MCP server 暴露时：
$ ai-assistant mcp update filesystem-mcp --version 1.3.0
[INFO] Updated, please review tool changes
[INFO] New tool added: filesystem.copy
[INFO] Tool description changed: filesystem.move (review!)
```

变更需用户审阅 → 批准后生效。

---

## 八、成本控制手册

### 8.1 实时成本可视化

```bash
$ ai-assistant cost --today
┌────────────────────────────────────────────┐
│ Today (2026-06-19)                          │
│ Spent: $0.83 / $1.00 budget                 │
│                                            │
│ By Model:                                  │
│   claude-opus-4-6    $0.52 (62%)            │
│   local-qwen-7b      $0.00 (0%, 28 calls)   │
│   gpt-5-mini         $0.31 (37%)            │
│                                            │
│ By Task:                                   │
│   code_review        $0.41                  │
│   doc_summary        $0.22                  │
│   chat               $0.20                  │
│                                            │
│ Cache savings: $1.20 (59% off list price)   │
└────────────────────────────────────────────┘
```

### 8.2 成本优化 checklist

- [x] **Prompt Cache 启用**（最重要，60-90% 节省）
- [x] **GPTCache 启用**（重复 query 全免）
- [x] **路由本地优先**（70%+ 走 Qwen）
- [x] **小模型兜底**（简单任务不调 Opus）
- [ ] 避免长对话无 checkpoint（重发完整 history）
- [ ] 工具结果裁剪（不返回 10MB 文件内容）
- [ ] 每月预算告警（>$20 → 提醒）

---

## 九、风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|------|------|------|------|
| Ollama 内存爆 | 中 | 高 | 切换小模型 + 关其他应用 |
| Claude API 限流 | 低 | 中 | 切换 OpenAI / DeepSeek |
| 提示注入成功 | 中 | 高 | 多层防御（详见 [08]） |
| 模型 SOTA 突变 | 高 | 低 | 模块化路由，30 分钟切换 |
| 数据丢失 | 低 | 高 | 每日 backup to Time Machine |
| 用户操作误删 | 中 | 中 | 默认 ask + 二级 confirm |

---

## 十、附录：完整依赖清单

### 10.1 Python 核心

```toml
# pyproject.toml
[project]
name = "ai-assistant"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    # LLM
    "litellm[proxy]>=1.50",
    "openai>=1.50",
    "anthropic>=0.40",
    "ollama>=0.4",
    
    # Agent
    "pydantic>=2.0",
    "langgraph>=0.2",  # 借鉴模式但不直接依赖
    
    # Memory / RAG
    "lancedb>=0.10",
    "pyarrow>=18",
    "duckdb>=1.0",
    "sqlite-utils",
    
    # MCP
    "mcp>=1.0",
    
    # Observability
    "opentelemetry-api>=1.27",
    "opentelemetry-sdk>=1.27",
    "opentelemetry-exporter-otlp>=1.27",
    "langfuse>=3.0",
    "prometheus-client>=0.20",
    "structlog>=24",
    
    # Tools
    "playwright>=1.45",
    "docker>=7.1",
    "pynguin>=0.20",  # 沙箱测试
    
    # Eval
    "deepeval>=2.0",
    "ragas>=0.2",
    "evidently>=0.4",
    
    # CLI / UI
    "textual>=0.80",
    "rich>=13",
    "typer>=0.12",
]
```

### 10.2 系统依赖（macOS）

```bash
brew install ollama docker docker-compose
brew install --cask langfuse  # 若有
brew install x11vnc Xvfb  # Computer Use
brew install tesseract  # OCR
```

### 10.3 配置文件结构

```
~/.config/ai-assistant/
├── profile.json           # 用户偏好
├── models.yaml            # 模型注册表
├── permissions.yaml       # 工具权限
├── mcp-servers.yaml       # MCP server 列表
├── tools.yaml             # 工具定义
├── prompts/               # prompt 版本库
│   ├── main_agent_v1.yaml
│   └── main_agent_v2.yaml
├── memory.db              # SQLite (episodic)
├── lancedb/               # 向量存储
└── snapshots/             # 记忆快照
```

---

## 十一、30 天后状态目标

完成后（Day 30）：
- ✅ Main Agent 跑通基础对话 + 文件操作
- ✅ LiteLLM 路由本地 + 云端
- ✅ Permission Gate 防误操作
- ✅ OTel trace 完整
- ✅ 基本 episodic memory
- ✅ 简单 RAG（无 Contextual Retrieval）

可演示场景：
- "把 /Users/me/notes 里的待办整理成 markdown 表格"
- "帮我看看 ~/code/myapp 最近改了什么"
- "翻译这段 PDF 章节"（用 PDF 解析 + Claude）

**未实现**（Day 31+）：Computer Use、Contextual Retrieval、MCP、Apple FM、漂移检测、完整降级链。

---

> 上一篇：[08_safety.md](./08_safety.md) — 安全
> 回到 [00_README.md](./00_README.md)
