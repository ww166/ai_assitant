# 10 · 可观察性(Observability)

> 不变量 **I-6** 的实施章节。OpenTelemetry first-class + LiveLog + SSE + Cost tracking + Audit + Metric。
> 综合 Flue `@flue/opentelemetry` + Hermes 多 log + Harness OSS livelog/sse/audit/metric/profiler。

---

## 一、为什么 Observability 是 first-class

### 1.1 横向对比

| 对比对象 | Observability |
|---------|---------------|
| **v5** | message bus log(设计) |
| **Hermes** | agent.log / errors.log / gateway.log + observability plugin |
| **Flue** | **OpenTelemetry first-class**(独立 package) + Braintrust + Sentry |
| **Harness OSS** | livelog / SSE / audit / metric / profiler / langstats |

### 1.2 v6 决策

**OpenTelemetry first-class**(借 Flue F-TOOLING-1)+ **LiveLog**(借 Harness)+ **Cost-aware**(借 Harness AIUsageMetric + Hermes usage)+ **Audit**(借 Harness)。

---

## 二、OpenTelemetry 集成

### 2.1 必要 spans

每个层级自动产生 span:

```
v6.session
  └─ v6.operation                    (4 type: prompt/skill/task/shell)
       ├─ v6.context.build
       ├─ v6.turn                    (LLM 一轮)
       │    ├─ v6.compaction         (如触发)
       │    ├─ v6.llm.call           (Anthropic / OpenAI / Gemini)
       │    └─ v6.tool               (每个工具调用一个 span)
       │         └─ v6.sandbox.exec  (如调 sandbox)
       └─ v6.belief.update
```

### 2.2 Span 属性约定

```python
# v6/observability/otel.py
SPAN_ATTRS = {
    # 基础
    'v6.version': '6.0.0',
    'v6.deployment': os.environ.get('V6_DEPLOYMENT', 'local'),
    
    # Identifier
    'v6.agent.name': str,
    'v6.instance.id': str,
    'v6.session.name': str,
    'v6.operation.id': str,
    'v6.operation.type': str,         # prompt|skill|task|shell
    'v6.turn.id': str,
    'v6.run.id': str | None,          # workflow
    'v6.dispatch.id': str | None,
    
    # Cost / token
    'v6.cost.usd': float,
    'v6.tokens.in': int,
    'v6.tokens.out': int,
    'v6.cache.hit': bool,             # I-4 验证
    
    # LLM call
    'v6.llm.model': str,
    'v6.llm.provider': str,
    'v6.llm.api_mode': str,           # chat_completions|codex_responses|...
    
    # Tool
    'v6.tool.name': str,
    'v6.tool.exit_code': int,
    
    # Sandbox
    'v6.sandbox.adapter': str,
    'v6.sandbox.instance_id': str,
    
    # Belief / Memory
    'v6.belief.id': str,
    'v6.belief.confidence': float,
    'v6.belief.source': str,
}
```

### 2.3 标准 exporter

```yaml
# config.yaml
observability:
  otel:
    enabled: true
    endpoint: "http://localhost:4318"      # OTLP collector
    service_name: "v6-agent"
    sampling:
      mode: "always_on"                     # always_on | ratio | parent
      ratio: 0.1
```

可接 Honeycomb / Jaeger / Tempo / Datadog / Sentry / Braintrust(标准 OTLP)。

### 2.4 OTel 是不变量 I-6 的"必须"部分

```python
# 内核循环每步:
async def kernel_loop_step(state):
    with tracer.start_as_current_span('v6.kernel.step') as span:
        span.set_attribute('v6.goal.id', state.goal.id)
        span.set_attribute('v6.beliefs.count', len(state.beliefs))
        # ... 执行 ...
```

**禁止**:任何 Operation / Turn / Tool call 不产生 span(违反 I-6)。

---

## 三、Cost Tracking(I-6 关键)

### 3.1 数据模型(借 Harness AIUsageMetric)

```python
@dataclass(frozen=True)
class UsageMetric:
    """每个 LLM call / tool call 的 usage 记录。"""
    operation_id: OperationId
    turn_id: TurnId | None
    
    total_cost_usd: float
    duration_ms: int
    total_input_tokens: int
    total_output_tokens: int
    cache_creation_tokens: int          # Anthropic prompt cache 写
    cache_read_tokens: int              # 命中(关键 I-4 验证)
    llm_models: list[str]               # 一次 op 可能多次模型
    provider: str
    timestamp: datetime

# 累加器
class CostTracker:
    session_cost: float = 0.0
    goal_cost: float = 0.0
    operation_cost: float = 0.0
    
    cache_hit_ratio: float = 0.0        # 关键 I-4 验证指标
    
    def add(self, metric: UsageMetric) -> None:
        self.session_cost += metric.total_cost_usd
        self.goal_cost += metric.total_cost_usd
        self.operation_cost += metric.total_cost_usd
        # 计算 cache hit ratio
        total = metric.total_input_tokens + metric.cache_read_tokens
        if total > 0:
            self.cache_hit_ratio = metric.cache_read_tokens / total
```

### 3.2 Budget enforcement(I-6)

```python
async def check_budget(state: KernelState) -> None:
    if state.goal.cost_budget_usd is not None:
        if state.cost_tracker.goal_cost >= state.goal.cost_budget_usd * 0.8:
            await bus.publish(MessageType.BUDGET_THRESHOLD, {
                'percent': 80, 'goal_id': state.goal.id,
            })
        if state.cost_tracker.goal_cost >= state.goal.cost_budget_usd:
            raise CostBudgetExhaustedError(...)
```

### 3.3 Cost 查询 CLI

```bash
v6 cost summary                       # 本月 cost 总览
v6 cost --session <name>              # 单 session
v6 cost --goal <id>                   # 单 goal
v6 cost --model claude-sonnet-4-6     # 单模型
v6 cost --by-channel                  # 按 channel 分组
v6 cost forecast --based-on 7d        # 基于近 7 天预估
```

### 3.4 Cost-aware reporting(借 Hermes credits_tracker / billing_view)

```python
class CostReport:
    """月度 / 周度 cost 报告。可发到 channel。"""
    
    async def generate(self, period: timedelta) -> dict:
        return {
            'total_usd': ...,
            'by_session_top10': ...,
            'by_model': ...,
            'by_channel': ...,
            'cache_hit_ratio_avg': ...,    # I-4 健康度
            'forecast_next_period': ...,
        }
```

---

## 四、LiveLog(借 Harness)

### 4.1 设计

```python
# v6/observability/livelog.py
class LiveLog:
    """实时日志流。
    
    AI Task / Pipeline / Cron job / Operation 都写 livelog。
    前端通过 SSE 订阅。
    """
    
    async def append(self, scope: LogScope, line: LogLine) -> None: ...
    async def stream(self, scope: LogScope) -> AsyncIterator[LogLine]: ...
    async def history(self, scope: LogScope, limit: int = 1000) -> list[LogLine]: ...

@dataclass(frozen=True)
class LogScope:
    type: Literal['session', 'operation', 'run', 'dispatch', 'cron_job', 'kanban_task']
    id: str

@dataclass(frozen=True)
class LogLine:
    timestamp: datetime
    level: Literal['debug', 'info', 'warning', 'error']
    source: str                           # planner | executor | tool | sandbox | ...
    message: str
    structured: dict                      # 结构化 fields
```

### 4.2 多分类 log file(借 Hermes)

```
~/.v6/logs/
  agent.log       # INFO+
  errors.log      # WARNING+
  gateway.log     # gateway 运行时
  cron.log        # cron jobs
  kanban.log      # kanban worker
```

```bash
v6 log                            # 默认 agent.log tail
v6 log --follow                   # tail -f
v6 log --level warning
v6 log --session <name>
v6 log --since 1h
v6 log --grep "compaction"
```

### 4.3 Profile-aware

```python
def get_log_path(name: str) -> Path:
    return get_v6_home() / "logs" / name
```

---

## 五、SSE(Server-Sent Events)

### 5.1 设计(借 Harness `app/sse/`)

前端订阅实体状态变化:

```python
@app.get("/sessions/{session_id}/events")
async def sse_session_events(session_id: str):
    async def stream():
        async for evt in event_store.subscribe(session_id=session_id):
            yield f"event: {evt.type}\ndata: {evt.json()}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream")
```

### 5.2 事件类型

- `session.opened` / `session.closed`
- `operation.started` / `operation.completed` / `operation.failed`
- `turn.started` / `turn.completed`
- `belief.updated` / `belief.added` / `belief.retracted`
- `plan.created` / `plan.updated`
- `cost.usage` / `budget.threshold`(80/90/100%)
- `compaction.triggered`
- `escalation.requested`

---

## 六、Audit(借 Harness)

### 6.1 数据模型

```python
@dataclass(frozen=True)
class AuditEntry:
    id: str
    timestamp: datetime
    actor: Literal['human', 'agent', 'system']
    actor_id: str
    action: str                           # e.g. "belief.retract" / "plan.edit" / "tool.bash"
    target_type: str                      # belief | plan | goal | tool_call | ...
    target_id: str
    before: dict | None                   # 状态前
    after: dict | None                    # 状态后
    reason: str | None
    ip: str | None
    span_id: str                          # OTel 关联
```

### 6.2 必审计的操作

- 所有 human 修改 state(belief edit / plan edit / goal create / etc)
- 所有 irreversible action
- 所有 secret 访问
- 所有 model API call(简化版,不重复 cost tracking)
- 所有 Plugin lifecycle hook 触发

### 6.3 持久化与查询

```bash
v6 audit list --since 1d
v6 audit show <entry-id>
v6 audit --actor human
v6 audit --action "belief.retract"
v6 audit export --format jsonl --output ~/audit.jsonl
```

---

## 七、Metric Service(借 Harness `app/services/metric/`)

### 7.1 Prometheus exporter

```python
# v6/observability/metrics.py
from prometheus_client import Counter, Histogram, Gauge

operation_counter = Counter(
    'v6_operations_total',
    'Total operations',
    ['operation_type', 'agent_name', 'status'],
)

operation_duration = Histogram(
    'v6_operation_duration_seconds',
    'Operation duration',
    ['operation_type', 'agent_name'],
)

cost_total = Counter(
    'v6_cost_usd_total',
    'Total cost USD',
    ['model', 'channel'],
)

cache_hit_ratio = Gauge(
    'v6_cache_hit_ratio',
    'Prompt cache hit ratio (I-4 health)',
    ['session_name'],
)
```

### 7.2 Endpoint

```python
@app.get("/metrics")
async def metrics_endpoint():
    return Response(prometheus_client.generate_latest(), media_type="text/plain")
```

可被 Prometheus / Datadog Agent / Grafana Agent scrape。

---

## 八、Profiler(借 Harness)

### 8.1 设计

```python
# v6/observability/profiler.py
class V6Profiler:
    """生产可用的 profiler。
    
    pprof-compatible 格式,可用 go pprof / py-spy / pyroscope。
    """
    
    async def start(self) -> None:
        # py-spy / cProfile / pyinstrument
        ...
    
    async def stop_and_export(self, output: Path) -> None:
        ...
```

### 8.2 触发条件

- 开发期:`v6 profile start` / `stop`
- 生产期:OOM / 99p latency 超阈值 / 用户主动 trigger
- 持续监控:Pyroscope agent

---

## 九、Compaction 健康监控(I-4 关键验证)

```python
# 关键指标
class CompactionHealth:
    cache_hit_ratio: float                 # 应 ≥ 0.9
    compaction_count_per_session: float    # 应 < 2
    compaction_overflow_rate: float        # 应 < 0.05(< 5% turns 触发 overflow)
    avg_summary_quality: float             # LLM-judge 评分
    system_prompt_byte_stable: bool        # 应永真
```

每个 session 完成时上报。这是 v6 不变量 I-4 的"健康检查"。

---

## 十、Cost-aware queries / 告警

```python
# v6/observability/alerts.py
@alert(name="cost_spike")
async def detect_cost_spike(metrics: MetricsSnapshot) -> None:
    last_hour_cost = metrics.cost_total_last_hour()
    avg = await get_24h_avg_hourly_cost()
    if last_hour_cost > avg * 3:
        await notify_channel(
            channel="email",
            severity="warning",
            message=f"Cost spike: ${last_hour_cost} vs avg ${avg}/hr",
        )

@alert(name="cache_degradation")
async def detect_cache_degradation(metrics):
    if metrics.cache_hit_ratio_p50 < 0.5:
        await notify(
            severity="critical",
            message="I-4 violation: cache hit ratio < 50%",
        )
```

---

## 十一、第三方集成 adapter

### 11.1 Sentry

```yaml
observability:
  sentry:
    enabled: true
    dsn: https://...
    traces_sample_rate: 0.1
```

### 11.2 Braintrust(eval 平台)

```yaml
observability:
  braintrust:
    enabled: true
    api_key: env:BRAINTRUST_API_KEY
    project: v6-agent
```

### 11.3 Custom observer

```python
class Observer(Protocol):
    async def on_operation_end(self, op: Operation) -> None: ...
    async def on_belief_update(self, before: Belief, after: Belief) -> None: ...
    async def on_cost(self, metric: UsageMetric) -> None: ...

# 用户注册:
observer_registry.register(MyCustomObserver())
```

---

## 十二、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| OTel 是否 first-class | first / plugin / 可选 | **first-class** | I-6 + Flue 经验 |
| Cost tracking 范围 | LLM only / 全部 | **全部**(含 sandbox / api) | Harness 经验 |
| Audit 范围 | 关键 / 全部 | **全部 human + agent state change** | 信任 |
| Profiler | 内置 / 外接 | **外接**(py-spy / pyroscope) | 不重复造 |
| Metric exporter | Prometheus / 自定义 | **Prometheus**(标准 + 生态) | 生态最大 |
| 第三方 adapter | hardcode / Blueprint | **Blueprint**(§11) | 扩展性 |
| 告警内置 | 是 / 委外 | **基础内置 + 委外更复杂** | 平衡 |

---

> 下一篇:[11_blueprints_ecosystem.md](./11_blueprints_ecosystem.md) — Blueprint 模式 + 生态扩展
