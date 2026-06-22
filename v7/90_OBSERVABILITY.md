# 90 · 可观测性(Observability)

> v7 可观测性 = OpenTelemetry first-class + Metrics + Logs + Traces + Cost + Audit。

---

## 一、OpenTelemetry first-class(I-6)

### 1.1 Span 命名约定

| Span 名 | 来源 |
|---------|------|
| `v7.operation.{type}` | Operation |
| `v7.turn.{n}` | Turn |
| `v7.llm.call` | LLM call |
| `v7.tool.{tool_name}` | Tool call |
| `v7.mcp.{server}.{tool}` | MCP call |
| `v7.a2a.{method}` | A2A call |
| `v7.compaction` | Compaction |
| `v7.constraint.propagate` | Constraint propagation |
| `v7.supervisor.check.{name}` | Supervisor check |
| `v7.deadlock.detect` | Deadlock detection |
| `v7.consensus.{op}` | Consensus op |

### 1.2 自动 Span 注入

```python
class AutoSpanInstrumentation:
    """v7 自动 span 注入。"""
    
    def __init__(self):
        self.tracer = trace.get_tracer('v7')
    
    def instrument_kernel(self, kernel: Kernel) -> None:
        """注入到 Kernel。"""
        
        # Operation
        self._wrap(kernel, 'execute_operation', 'v7.operation')
        # Turn
        self._wrap(kernel, 'execute_turn', 'v7.turn')
        # LLM
        self._wrap(kernel, 'call_llm', 'v7.llm.call')
        # Tool
        self._wrap(kernel, 'execute_tool', 'v7.tool')
```

### 1.3 Span Attributes

```python
# 标准 span attributes
SPAN_ATTRS = {
    'v7.session.id': str,
    'v7.session.name': str,
    'v7.agent.id': str,
    'v7.agent.name': str,
    'v7.goal.id': str,
    'v7.goal.priority': float,
    'v7.operation.id': str,
    'v7.operation.type': str,
    'v7.turn.id': str,
    'v7.turn.tokens_in': int,
    'v7.turn.tokens_out': int,
    'v7.turn.cost_usd': float,
    'v7.turn.cache_hit': bool,
    'v7.turn.model': str,
    'v7.constraint.violated_count': int,
    'v7.supervisor.intervention_count': int,
}
```

---

## 二、Metrics(Metrics)

### 2.1 v7 Metrics 类型

| Metric | 类型 | 标签 |
|--------|------|------|
| `v7.llm.cost_usd` | Counter | model, agent |
| `v7.llm.tokens_in` | Counter | model, agent |
| `v7.llm.tokens_out` | Counter | model, agent |
| `v7.llm.duration_seconds` | Histogram | model, agent |
| `v7.cache.hit_rate` | Gauge | - |
| `v7.tool.invocations` | Counter | tool, status |
| `v7.constraint.violations` | Counter | constraint_type, severity |
| `v7.task.success_rate` | Gauge | task_type |
| `v7.task.duration_seconds` | Histogram | task_type, status |
| `v7.supervisor.interventions` | Counter | check_name, action |
| `v7.deadlock.detections` | Counter | - |
| `v7.race.detections` | Counter | - |
| `v7.consensus.duration_seconds` | Histogram | operation |
| `v7.cost.budget_remaining` | Gauge | session, goal |
| `v7.skill.uses` | Counter | skill_id |
| `v7.skill.failure_rate` | Gauge | skill_id |
| `v7.reflection.count` | Counter | trigger |

### 2.2 Prometheus Export

```python
class PrometheusExporter:
    """v7 Prometheus 导出器。"""
    
    def __init__(self, port: int = 9090):
        self.port = port
        self.registry = CollectorRegistry()
    
    def start(self) -> None:
        from prometheus_client import start_http_server
        start_http_server(self.port, registry=self.registry)
```

---

## 三、Logs(日志)

### 3.1 结构化日志

```python
class StructuredLogger:
    """v7 结构化日志。"""
    
    def log(
        self,
        level: Literal['debug', 'info', 'warn', 'error'],
        message: str,
        **context,
    ) -> None:
        """记录日志(JSON 格式)。"""
        
        log_entry = {
            'timestamp': utcnow().isoformat(),
            'level': level,
            'message': message,
            'context': context,
        }
        
        # 输出 JSON
        print(json.dumps(log_entry))
```

### 3.2 Log Levels

| Level | 用途 |
|-------|------|
| DEBUG | 调试信息(LLM request/response) |
| INFO | 关键事件(operation start/end, task transition) |
| WARN | 警告(supervisor intervention, constraint violation) |
| ERROR | 错误(retry, fallback) |
| CRITICAL | 严重(system failure, security breach) |

---

## 四、Traces(Distributed Tracing)

### 4.1 Trace Propagation

```python
class TraceContextPropagator:
    """v7 Trace 上下文传播。"""
    
    def inject_into_message(self, message: Message) -> Message:
        """注入 trace context 到消息。"""
        
        carrier = {}
        propagate.inject(carrier)
        
        message.traceparent = carrier.get('traceparent')
        message.tracestate = carrier.get('tracestate')
        
        return message
    
    def extract_from_message(self, message: Message) -> Context:
        """从消息提取 trace context。"""
        
        carrier = {
            'traceparent': message.traceparent,
            'tracestate': message.tracestate,
        }
        
        return propagate.extract(carrier)
```

### 4.2 Cross-Process Trace

```python
# MCP call
async def call_mcp_with_trace(
    client: MCPClient,
    tool_name: str,
    args: dict,
) -> Any:
    """MCP call 自动 propagate trace。"""
    
    with tracer.start_as_current_span(
        f'v7.mcp.{client.server_name}.{tool_name}',
        attributes={'mcp.server': client.server_name, 'mcp.tool': tool_name},
    ) as span:
        # 注入 traceparent 到 MCP request
        headers = {}
        propagate.inject(headers)
        
        result = await client.call_tool_with_headers(tool_name, args, headers)
        
        return result
```

---

## 五、Cost Tracking(继承 v6)

### 5.1 Cost Aggregation

```python
class CostAggregator:
    """v7 成本聚合。"""
    
    def __init__(self):
        self.by_session: dict[SessionId, float] = {}
        self.by_goal: dict[GoalId, float] = {}
        self.by_model: dict[str, float] = {}
        self.by_agent: dict[AgentId, float] = {}
    
    def record_turn(self, turn: Turn, session: Session, goal: Goal | None) -> None:
        self.by_session[session.id] = self.by_session.get(session.id, 0) + turn.cost_usd
        if goal:
            self.by_goal[goal.id] = self.by_goal.get(goal.id, 0) + turn.cost_usd
        self.by_model[turn.model] = self.by_model.get(turn.model, 0) + turn.cost_usd
        self.by_agent[turn.agent_id] = self.by_agent.get(turn.agent_id, 0) + turn.cost_usd
    
    def report(self) -> CostReport:
        return CostReport(
            total=sum(self.by_session.values()),
            by_session=self.by_session,
            by_goal=self.by_goal,
            by_model=self.by_model,
            by_agent=self.by_agent,
        )
```

---

## 六、Audit Log

### 6.1 审计事件

```python
class AuditEvent(BaseModel):
    """v7 审计事件。"""
    
    id: AuditEventId
    timestamp: datetime
    actor: ComponentId
    action: str
    
    # 目标
    target_type: str
    target_id: str
    
    # 详情
    details: dict
    
    # 结果
    result: Literal['success', 'failure', 'denied']
    
    # 上下文
    session_id: SessionId
    goal_id: GoalId | None
    
    # 不可变性
    immutable: bool = True

class AuditLog:
    """v7 审计日志(append-only)。"""
    
    async def log(self, event: AuditEvent) -> None:
        """记录审计事件。"""
        
        # 1. 签名(防篡改)
        event.signature = sign(event.model_dump_json())
        
        # 2. Append-only
        await self.append(event)
        
        # 3. 不可变存储
        if self.immutable_storage:
            await self.immutable_storage.append(event)
```

---

## 七、LiveLog(实时日志,借 Harness)

```python
class LiveLogStream:
    """v7 实时日志流(用户可见)。"""
    
    def __init__(self, session: Session):
        self.session = session
        self.subscribers: list[Callable] = []
    
    async def emit(self, event: LiveEvent) -> None:
        """emit 实时事件。"""
        
        # 1. 本地
        self._local_emit(event)
        
        # 2. 通知订阅者
        for sub in self.subscribers:
            try:
                await sub(event)
            except Exception as e:
                log.error(f'subscriber error: {e}')
    
    def subscribe(self, callback: Callable) -> None:
        """订阅实时事件。"""
        self.subscribers.append(callback)
```

---

## 八、Health Check

```python
class HealthChecker:
    """v7 健康检查。"""
    
    async def check(self) -> HealthReport:
        """检查所有组件。"""
        
        checks = {
            'kernel': await self._check_kernel(),
            'persistence': await self._check_persistence(),
            'sandbox': await self._check_sandbox(),
            'memory': await self._check_memory(),
            'llm': await self._check_llm(),
            'mcp_servers': await self._check_mcp_servers(),
        }
        
        healthy = all(c.healthy for c in checks.values())
        
        return HealthReport(
            healthy=healthy,
            checks=checks,
            timestamp=utcnow(),
        )
```

---

## 九、Dashboard

```python
class Dashboard:
    """v7 实时仪表板。"""
    
    METRICS = [
        'active_sessions',
        'active_operations',
        'cost_last_hour',
        'cache_hit_rate',
        'task_success_rate',
        'p99_latency',
        'constraint_violations_24h',
        'deadlock_detections_24h',
        'supervisor_interventions_24h',
    ]
    
    async def render(self) -> DashboardData:
        """渲染 dashboard 数据。"""
        
        data = {}
        for metric in self.METRICS:
            data[metric] = await self._get_metric(metric)
        
        return DashboardData(
            metrics=data,
            updated_at=utcnow(),
        )
```

---

## 十、与其他不变量集成

| 不变量 | Observability 关系 |
|--------|------------------|
| I-6 OTel | 主体(本文) |
| I-3 可重放 | Trace 可重放 |
| I-7 Structured Errors | Log 用 V7Error |
| I-9 Liveness | Progress metrics |

---

## 十一、案例研究

### 11.1 案例:Session 监控

```python
# 用户查看 session 状态
async def show_session_status(session_id: SessionId) -> SessionStatus:
    return SessionStatus(
        session=await sessions.get(session_id),
        operations_count=await metrics.get(f'v7.session.{session_id}.ops'),
        cost_so_far=await metrics.get(f'v7.session.{session_id}.cost'),
        current_goal=await goals.get_current(session_id),
        active_constraints=await constraints.get_active(session_id),
        recent_observations=await observations.get_recent(session_id, k=5),
        supervisor_status=await supervisor.get_status(session_id),
    )
```

### 11.2 案例:Trace 重放

```python
# 用 trace 重放历史
async def replay_trace(trace_id: str) -> ReplayResult:
    spans = await trace_store.get_spans(trace_id)
    
    # 重建消息流
    messages = reconstruct_messages(spans)
    
    # 重建 Belief
    beliefs = reconstruct_beliefs(spans)
    
    # 重建 state
    state = reconstruct_state(spans)
    
    return ReplayResult(
        messages=messages,
        beliefs=beliefs,
        state=state,
    )
```

---

## 十二、反思

**反思 1**:OTel 性能开销
- 每次 span 有开销
- v7 用 sampling 优化

**反思 2**:Log 噪音
- 太多日志 = 无用
- v7 用 level + filter

**反思 3**:Cost 准确性
- Token 计数不一定准
- v7 用实际账单对账

**反思 4**:跨进程追踪
- 多个进程追踪复杂
- v7 用 W3C Trace Context

---

> **下一篇**:[91_COST_OPTIMIZATION.md](./91_COST_OPTIMIZATION.md) — 成本优化