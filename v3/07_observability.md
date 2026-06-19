# 07 · 可观测性（Observability）

> OpenTelemetry 三支柱 + Langfuse LLM 专用 + 漂移检测 + 个人仪表板。
> 自部署 Langfuse，观测数据不出本机。
> v3 实现细节与 Claude Code 官方 OTel 配置对齐 <sup>[已验证·官方](https://code.claude.com/docs/en/monitoring-usage.md)</sup>。

---

## 一、三大支柱

### 1.1 日志（Logs）

**结构化 + JSONL**：

```python
import structlog

logger = structlog.get_logger()

logger.info("llm_call",
    session_id=sid,
    model="claude-opus-4-6",
    input_tokens=1200,
    output_tokens=350,
    latency_ms=2300,
    cost_usd=0.012,
    cache_hit=True,
)
```

**日志级别**：
- DEBUG：replay 详细信息
- INFO：每次 turn 摘要
- WARNING：降级事件
- ERROR：失败（含 trace_id）
- CRITICAL：所有 fallback 耗尽

**PII 处理**：logger 在写之前过一遍 `redact_pii()`，移除 email/phone/SSN 等。

### 1.2 指标（Metrics）

```python
from prometheus_client import Counter, Histogram, Gauge

# LLM 调用
llm_calls = Counter("llm_calls_total", ["model", "status", "cache_hit"])
llm_latency = Histogram("llm_latency_seconds", ["model"], buckets=[0.1, 0.5, 1, 2, 5, 10, 30])
llm_tokens = Counter("llm_tokens_total", ["model", "direction"])  # input/output
llm_cost = Counter("llm_cost_usd_total", ["model"])

# 工具调用
tool_calls = Counter("tool_calls_total", ["tool", "status"])
tool_latency = Histogram("tool_latency_seconds", ["tool"])

# 业务
turns_total = Counter("turns_total", ["status"])  # success | failed | partial
user_satisfaction = Gauge("user_satisfaction_last_7d")
```

**v3 关键指标**（最少应追踪）：
- `llm_calls_total{model, status, cache_hit}`
- `llm_latency_seconds{model}`（histogram，按 P50/P95/P99）
- `llm_cost_usd_total{model}`（每日/月累计）
- `tool_calls_total{tool, status}`
- `degradation_events_total{level, cause}`
- `turns_total{status}`
- `memory_recall_hit_rate`（episodic 检索命中率）

### 1.3 追踪（Traces）

**OpenTelemetry GenAI Semantic Conventions** <sup>[已验证·子代理报告]</sup>：

```python
from opentelemetry import trace

tracer = trace.get_tracer("ai-assistant")

with tracer.start_as_current_span("llm_call", attributes={
    "gen_ai.system": "anthropic",
    "gen_ai.request.model": "claude-opus-4-6",
    "gen_ai.usage.input_tokens": 1200,
    "gen_ai.usage.output_tokens": 350,
    "gen_ai.response.finish_reason": "end_turn",
    "gen_ai.cache_hit": True,
}) as span:
    response = await call_llm(...)
    span.set_attribute("gen_ai.usage.cached_tokens", 800)
```

**Span 类型**：
- `llm_call`（每次 LLM 调用）
- `tool_call`（每次工具调用）
- `retrieval`（每次 RAG 检索）
- `embedding`（每次 embedding 生成）
- `sub_agent`（sub-agent 整个生命周期）
- `degradation`（降级事件）

---

## 二、Langfuse（自部署）

### 2.1 角色

Langfuse 是开源 LLM 工程平台 <sup>[已验证·官方](https://raw.githubusercontent.com/langfuse/langfuse/main/README.md)</sup>，v3 自部署它来：
- 统一 trace 存储
- Prompt 版本管理
- 数据集 + 评估
- 用户面 dashboard

### 2.2 部署

```yaml
# docker-compose.yml
services:
  langfuse:
    image: langfuse/langfuse:latest
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: postgresql://langfuse:pass@postgres:5432/langfuse
      NEXTAUTH_SECRET: ${NEXTAUTH_SECRET}
      NEXTAUTH_URL: http://localhost:3000
    depends_on: [postgres]

  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: langfuse
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: langfuse
    volumes:
      - langfuse-db:/var/lib/postgresql/data

volumes:
  langfuse-db:
```

启动后访问 `http://localhost:3000`。

### 2.3 v3 集成

LiteLLM 内置 Langfuse callback（见 [04_model_routing]），自动上报每次 LLM 调用。

应用层也通过 Langfuse Python SDK 上报 span：

```python
from langfuse import Langfuse

langfuse = Langfuse(public_key="...", secret_key="...")

trace = langfuse.trace(name="agent_turn", user_id="me", session_id=sid)
generation = trace.generation(
    name="llm_call",
    model="claude-opus-4-6",
    input=prompt,
    output=response,
    usage={"input": 1200, "output": 350, "unit": "tokens"},
)
span = trace.span(name="tool_call:Read", input={"file_path": "..."})
```

---

## 三、评估（Evaluation）

### 3.1 离线评估（CI/夜间跑）

**回归集**：

```yaml
# evals/datasets/daily_regression.yaml
name: daily_regression
version: "2026-06-19"
items:
  - input: "总结我上周的笔记"
    expected_keywords: ["上周", "笔记", "总结"]
    category: "memory_recall"
  - input: "把 todo.md 里的 open 项复制到 review.md"
    expected_tools: ["Read", "Write"]
    category: "task_execution"
  - input: "这段代码有什么问题？"（附代码 snippet）
    expected_contains_any: ["bug", "issue", "wrong"]
    category: "code_review"
```

**评估指标**：
- **Exact match** / **Fuzzy match**
- **LLM as judge**（用 GPT-5.2 评估 Claude 的回答，1-5 分）
- **Tool accuracy**（expected_tools vs actual_tools）
- **Latency**（P50/P95）
- **Cost**（per call）

**工具**：
- **RAGAS**（github.com/explodinggradients/ragas）—— RAG 评估
- **DeepEval**（github.com/confident-ai/deepeval）—— pytest 风格
- **promptfoo**（github.com/promptfoo/promptfoo）—— prompt A/B
- **Langfuse Datasets** —— 内置数据集 + 评估 <sup>[已验证·官方](https://raw.githubusercontent.com/langfuse/langfuse/main/README.md)</sup>

### 3.2 在线评估（生产 trace 上）

每 1000 次 turn 抽样 10 次，用 judge LLM 评估：
- 答案相关性
- 工具调用合理性
- 是否提前结束（不该结束就结束了）

评估结果回写到 Langfuse，可看趋势。

### 3.3 漂移检测

| 漂移类型 | 检测方法 | 触发 |
|---------|---------|------|
| **数据漂移** | 用户 query 分布 PSI（与上 7 天对比） | PSI > 0.2 |
| **性能漂移** | P95 latency 7 天滚动均值 | 上升 > 20% |
| **质量漂移** | 在线 judge score 7 天均值 | 下降 > 0.1 |
| **成本漂移** | 日均成本 7 天滚动均值 | 上升 > 30% |
| **Embedding 漂移** | chunk 检索的 embedding 分布 PSI | PSI > 0.2 |

**实现**（用 `evidently` 库，github.com/evidentlyai/evidently <sup>[已验证·子代理报告]</sup>）：

```python
from evidently import Report
from evidently.metrics import DataDriftTable

report = Report(metrics=[DataDriftTable()])
report.run(reference_data=last_week, current_data=this_week)
result = report.json()
if any(col["drift_score"] > 0.2 for col in result["metrics"][0]["result"]["columns"].values()):
    alert("Data drift detected")
```

---

## 四、用户面 Dashboard

### 4.1 Langfuse Dashboard

个人助手看到的视图：
- **Sessions**（按时间线看所有 turn）
- **Traces**（每 turn 完整 trace，含每次 LLM/tool/检索）
- **Costs**（按 model/task 归因）
- **Latency**（P50/P95/P99 趋势）
- **Evaluations**（judge 分数趋势）

### 4.2 CLI Dashboard

```bash
# 终端实时面板
$ ai-assistant dashboard
┌────────────────────────────────────────────────────┐
│  Last 24h Stats                                    │
│  Turns: 47   Tokens: 124k   Cost: $0.83            │
│  Avg Latency: 2.3s   P95: 5.1s                     │
│  Cache Hit Rate: 68%                               │
│  Top Tools: Read (32), WebFetch (11), Bash (8)     │
└────────────────────────────────────────────────────┘
```

用 `rich` 或 `textual` 库实现。

---

## 五、告警

### 5.1 告警通道

- macOS Notification Center
- TUI 内嵌横幅
- 邮件（可选，配置）
- Slack/Discord webhook（可选）

### 5.2 告警规则

```yaml
# alerts.yaml
alerts:
  - name: high_cost_today
    condition: cost_today_usd > 5.0
    severity: warning
    action: notify_user
  
  - name: high_latency_p95
    condition: latency_p95_ms_1h > 10000
    severity: warning
    action: notify_user
  
  - name: degradation_storm
    condition: degradation_events_5m > 10
    severity: critical
    action: notify_user + freeze_new_turns
  
  - name: cache_hit_rate_low
    condition: cache_hit_rate_24h < 0.3
    severity: info
    action: log_only
```

### 5.3 告警降噪

- 同类告警 5 分钟内只发一次
- 自动恢复后发"resolved"通知
- 严重告警（critical）不降噪

---

## 六、用户反馈循环

每个 turn 结束时，可选记录 thumbs up/down：

```python
# TUI 中
> 这次回答有用吗？[y/n/skip]  y
✓ 记录 positive feedback
```

正反馈 → 加权保留类似模式
负反馈 → 触发反思（为什么不对）+ 可能写入"避免再犯"清单

---

## 七、OTel 实战配置（v3 完整版）

完全对齐 Claude Code 官方 OTel 配置 <sup>[已验证·官方](https://code.claude.com/docs/en/monitoring-usage.md)</sup>：

```bash
# ~/.config/ai-assistant/otel.env
# 1. 启用
export AI_ASSISTANT_TELEMETRY=1

# 2. 选择 exporter
export OTEL_METRICS_EXPORTER=otlp       # otlp | prometheus | console | none
export OTEL_LOGS_EXPORTER=otlp          # otlp | console | none
export OTEL_TRACES_EXPORTER=otlp        # 我们的实现默认全开；Claude Code 仅 beta

# 3. OTLP endpoint（指向本地 Langfuse）
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317

# 4. mTLS（可选，按 Langfuse 配置）
# export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Bearer xxx"
# export OTEL_EXPORTER_OTLP_CERTIFICATE=/path/to/ca.pem

# 5. 导出间隔（生产：60s metrics / 5s logs；调试：5s / 1s）
export OTEL_METRIC_EXPORT_INTERVAL=60000
export OTEL_LOGS_EXPORT_INTERVAL=5000
```

### 7.1 内容记录开关（**重要，隐私敏感**）

**默认全部关闭**（与 Claude Code 一致）。需要时**显式 opt-in** <sup>[已验证·官方](https://code.claude.com/docs/en/monitoring-usage.md)</sup>：

| 环境变量 | 默认 | 作用 | 隐私影响 |
|---------|------|------|---------|
| `OTEL_LOG_USER_PROMPTS` | off | 记录用户 prompt 文本 | 包含 PII |
| `OTEL_LOG_TOOL_DETAILS` | off | 记录 tool 参数（命令、MCP 名、skill 名） | 中 |
| `OTEL_LOG_TOOL_CONTENT` | off | 记录 tool input/output 文本（截断 60KB） | 高 |
| `OTEL_LOG_RAW_API_BODIES` | off | 完整 Anthropic Messages API 请求/响应 JSON | **含全部对话历史** |

**v3 决策**：
- 个人场景下**永远不开启** `OTEL_LOG_RAW_API_BODIES`（PII 风险太高）
- `OTEL_LOG_TOOL_CONTENT` 仅在调试时临时开启
- `OTEL_LOG_USER_PROMPTS` 可选择性开启（观测用户 query 分布，不影响隐私）
- 警告 Claude Code 文档原文："Enabling this implies consent to everything `OTEL_LOG_USER_PROMPTS`, `OTEL_LOG_TOOL_DETAILS`, and `OTEL_LOG_TOOL_CONTENT` would reveal"

### 7.2 基数（Cardinality）控制

避免 metric 维度爆炸 <sup>[已验证·官方]</sup>：

```bash
export OTEL_METRICS_INCLUDE_SESSION_ID=true
export OTEL_METRICS_INCLUDE_VERSION=true
export OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false   # 单用户系统：关
export OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES=true
```

### 7.3 Subprocess 隔离（**关键**）

**Claude Code 不把 `OTEL_*` 环境变量传给子进程**（Bash tool / hooks / MCP / language server）<sup>[已验证·官方]</sup>。v3 同样遵守：
- 我们的 subprocess（如 LiteLLM subprocess、Ollama call、sandboxed docker）默认不继承 OTel 配置
- 若 subprocess 需要 OTel 导出，在 command 里显式 `export` 或用 systemd-level 配置

---

## 八、Replay 工具

```bash
# 重放某次会话
$ ai-assistant replay --session-id abc123
[INFO] Replaying 47 turns...
[INFO] Token 12/124k used, $0.83 cost
[OK]  Replay complete. 45/47 turns identical (95.7%)

# Dry run（不实际调用）
$ ai-assistant replay --session-id abc123 --dry-run
[INFO] Would call: claude-opus-4-6 (1200 + 350 tokens)
```

用途：
- 调试不一致
- 模型升级后验证
- 安全审计（某 turn 是否做了危险操作）

---

## 八、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 12 章节 + 多 SDK 并列 | OTel + Langfuse 一对 | OTel 标准已收敛 |
| 数据/模型/性能三种漂移独立设计 | 统一用 Evidently 一类 | 实现一致 |
| 复杂告警编排 | 简单规则 + 降噪 | 个人不需要 oncall |

---

> 下一篇：[08_safety.md](./08_safety.md) — 安全
