# v7 可观测性

> v7 OTel + Metrics + Logs + Traces + Health Checks 完整体系。

---

## 一、可观测性三大支柱

| 支柱 | 工具 | 协议 |
|------|------|------|
| **Metrics** | Prometheus | OpenMetrics |
| **Logs** | Loki / ELK | JSON |
| **Traces** | Jaeger / Tempo | OTLP |

---

## 二、OpenTelemetry 配置

### 2.1 初始化

```python
# v7_shared/observability/tracer.py
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider, Counter, Histogram
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.resources import Resource


def setup_telemetry(service_name: str, version: str) -> None:
    """初始化 OTel。"""
    
    resource = Resource.create({
        "service.name": service_name,
        "service.version": version,
    })
    
    # Tracer
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint="http://otel-collector:4317"))
    )
    trace.set_tracer_provider(tracer_provider)
    
    # Meter
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[OTLPMetricExporter(endpoint="http://otel-collector:4317")],
    )
    metrics.set_meter_provider(meter_provider)


# 全局 tracer / meter
tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)
```

### 2.2 自动 Instrumentation

```python
# v7_kernel/__init__.py
from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor
from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

def auto_instrument() -> None:
    """自动注入常见库。"""
    AsyncioInstrumentor().instrument()
    AsyncPGInstrumentor().instrument()
    RedisInstrumentor().instrument()
    HTTPXClientInstrumentor().instrument()
```

---

## 三、核心 Metrics

### 3.1 Counter(单调递增)

```python
# v7_infra/observability/metrics.py

# LLM
llm_tokens_total = meter.create_counter(
    name="v7_llm_tokens_total",
    description="Total LLM tokens consumed",
    unit="tokens",
)

llm_cost_usd_total = meter.create_counter(
    name="v7_llm_cost_usd_total",
    description="Total LLM cost in USD",
    unit="usd",
)

# Tool
tool_invocations_total = meter.create_counter(
    name="v7_tool_invocations_total",
    description="Total tool invocations",
)

# Hook
hooks_triggered_total = meter.create_counter(
    name="v7_hooks_triggered_total",
    description="Total hook triggers",
)

# Multi-Agent
multiagent_decisions_total = meter.create_counter(
    name="v7_multiagent_decisions_total",
    description="Total multi-agent decisions",
)

# Tasks
tasks_executed_total = meter.create_counter(
    name="v7_tasks_executed_total",
    description="Total tasks executed",
)
```

### 3.2 Histogram(分布)

```python
# 延迟
operation_duration_seconds = meter.create_histogram(
    name="v7_operation_duration_seconds",
    description="Operation duration in seconds",
    unit="s",
)

llm_latency_seconds = meter.create_histogram(
    name="v7_llm_latency_seconds",
    description="LLM call latency",
    unit="s",
)

compaction_duration_seconds = meter.create_histogram(
    name="v7_compaction_duration_seconds",
    description="Context compaction duration",
    unit="s",
)
```

### 3.3 Gauge(当前值)

```python
# 状态
active_sessions = meter.create_up_down_counter(
    name="v7_active_sessions",
    description="Number of active sessions",
)

active_operations = meter.create_up_down_counter(
    name="v7_active_operations",
    description="Number of active operations",
)

# 资源
memory_pressure_ratio = meter.create_gauge(
    name="v7_memory_pressure_ratio",
    description="Memory pressure (0.0 - 1.0)",
)

cache_size_bytes = meter.create_gauge(
    name="v7_cache_size_bytes",
    description="Cache size in bytes",
)

# 目标(用于 SLO)
cost_today_usd = meter.create_up_down_counter(
    name="v7_cost_today_usd",
    description="Today's cost in USD",
)
```

### 3.4 业务指标(自定义)

```python
# 学习闭环
learning_curve_improvement = meter.create_gauge(
    name="v7_learning_curve_improvement",
    description="Learning curve improvement ratio",
)

belief_accuracy = meter.create_gauge(
    name="v7_belief_accuracy",
    description="Belief accuracy (verified against ground truth)",
)

cache_hit_rate = meter.create_gauge(
    name="v7_cache_hit_rate",
    description="Cache hit rate (0.0 - 1.0)",
)
```

---

## 四、自动 Span(每个 Operation)

```python
# v7_kernel/loop.py
from v7_shared.observability.tracer import tracer

async def run(self, state: KernelState) -> KernelState:
    """主循环(每个循环一个 span)。"""
    
    with tracer.start_as_current_span(
        "v7.kernel_loop",
        attributes={
            "v7.goal.id": state.goal.id,
            "v7.goal.priority": state.goal.priority,
        },
    ) as span:
        while not self._goal_achieved(state):
            with tracer.start_as_current_span("v7.iteration") as iter_span:
                iter_span.set_attribute("v7.iteration.count", state.iterations_used)
                
                # Planner
                with tracer.start_as_current_span("v7.planner") as p_span:
                    action = await self._planner.next_action(state)
                    p_span.set_attribute("v7.action.id", action.id)
                
                # Executor
                with tracer.start_as_current_span("v7.executor") as e_span:
                    observation = await self._executor.execute(action)
                    e_span.set_attribute("v7.observation.id", observation.id)
                
                # Memory updates
                with tracer.start_as_current_span("v7.memory_update"):
                    state.beliefs = await self._update_beliefs(state.beliefs, observation)
                
                # Checkpoint
                with tracer.start_as_current_span("v7.checkpoint"):
                    await self._checkpoint_store.save(state)
```

---

## 五、Structured Logging

### 5.1 标准格式

```python
# v7_shared/observability/logger.py
import structlog

def configure_logging(level: str = "INFO") -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(level)
        ),
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)


# 使用
log = get_logger(__name__)

log.info(
    "operation_completed",
    operation_id=op.id,
    duration_seconds=duration,
    cost_usd=cost,
)

log.error(
    "operation_failed",
    operation_id=op.id,
    error_code=e.code,
    retry_count=op.retry_count,
)
```

### 5.2 标准字段

每个 log 包含:

```python
{
    "timestamp": "2026-06-23T10:30:00Z",
    "level": "info",
    "service": "v7-kernel",
    "version": "7.0.0",
    "trace_id": "abc123...",
    "span_id": "def456...",
    "session_id": "...",
    "operation_id": "...",
    "user_id": "...",
    "event": "operation_completed",
    # 事件特定字段
    "duration_seconds": 5.2,
    "cost_usd": 0.05,
}
```

---

## 六、Health Checks

### 6.1 Liveness vs Readiness

```python
# v7_app/http/health.py
from fastapi import FastAPI, status

app = FastAPI()


@app.get("/health/live")
async def liveness():
    """Liveness: 进程是否存活?"""
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness():
    """Readiness: 是否可接收请求?"""
    checks = {
        "persistence": await self._check_persistence(),
        "model": await self._check_model(),
        "memory": await self._check_memory(),
        "sandbox": await self._check_sandbox(),
    }
    
    ready = all(c["healthy"] for c in checks.values())
    
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )
```

### 6.2 K8s 配置

```yaml
# k8s/base/deployment.yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 8080
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8080
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 2
```

---

## 七、Dashboard(Grafana)

### 7.1 关键 Dashboard

```
1. Overview Dashboard
   - Active sessions / operations
   - Cost today / hour
   - Cache hit rate
   - P99 latency
   - Error rate

2. LLM Dashboard
   - Tokens by model
   - Cost by model
   - Latency by model
   - Cache effectiveness

3. Memory Dashboard
   - Layer size (L0-L5)
   - Extraction rate
   - Promotion rate
   - Conflict rate
   - Decay events

4. Multi-Agent Dashboard
   - CNP bids
   - Consensus rounds
   - Deadlock detections
   - Race conditions
   - Supervisor interventions

5. Tasks Dashboard
   - Running / queued / failed
   - By type
   - Duration distribution
   - Retry rate

6. Safety Dashboard
   - Policy violations
   - PII redactions
   - Prompt injection blocks
   - Risk level distribution
```

### 7.2 SLO 仪表板

```yaml
# Grafana SLO
v7_availability_slo:
  objective: 99.9%
  window: 30d
  indicator:
    metrics:
      - v7_http_requests_total
    success_rate:
      errors:
        - 5xx
    
v7_latency_slo:
  objective: p99 < 30s
  window: 30d
  indicator:
    metrics:
      - v7_operation_duration_seconds
    success_criteria:
      latency:
        threshold: 30s
        percentile: 99
```

---

## 八、告警规则

```yaml
# prometheus-alerts.yml
groups:
  - name: v7_alerts
    rules:
      # 高错误率
      - alert: V7HighErrorRate
        expr: |
          rate(v7_errors_total[5m]) / rate(v7_operations_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "V7 error rate > 5%"
          
      # 高延迟
      - alert: V7HighLatency
        expr: |
          histogram_quantile(0.99, v7_operation_duration_seconds_bucket[5m]) > 30
        for: 5m
        labels:
          severity: warning
          
      # Cache 命中率低
      - alert: V7LowCacheHitRate
        expr: v7_cache_hit_rate < 0.85
        for: 10m
        labels:
          severity: warning
          
      # 预算接近上限
      - alert: V7BudgetNearLimit
        expr: v7_cost_today_usd > 0.8 * 50
        for: 1m
        labels:
          severity: critical
          
      # 死锁检测
      - alert: V7DeadlockDetected
        expr: increase(v7_deadlock_detections_total[1m]) > 0
        labels:
          severity: critical
          
      # Supervisor 干预频繁
      - alert: V7FrequentSupervisorIntervention
        expr: rate(v7_supervisor_interventions_total[5m]) > 1
        for: 10m
        labels:
          severity: warning
```

---

## 九、Distributed Tracing

### 9.1 Trace Propagation

```python
# 所有 HTTP / async 调用自动注入 trace context
# v7_kernel/loop.py
from opentelemetry.propagate import inject, extract

async def execute(self, request: Request) -> Response:
    # 接收 context(从 HTTP header)
    ctx = extract(request.headers)
    
    with tracer.start_as_current_span("v7.execute", context=ctx):
        # 子 span 自动继承
        result = await self._do_work()
        
        # 响应注入(供调用方关联)
        headers = {}
        inject(headers)
        
        return Response(result=result, headers=headers)
```

### 9.2 MCP / A2A Trace

```python
# MCP call 也注入 trace
async def mcp_call(self, server: str, tool: str, args: dict):
    headers = {}
    inject(headers)  # 注入 traceparent
    
    response = await self.mcp_client.call(server, tool, args, headers=headers)
    return response


# A2A message
async def a2a_send(self, message: A2AMessage):
    headers = {}
    inject(headers)
    
    message.headers = headers
    await self.a2a_client.send(message)
```

---

## 十、审计日志(独立)

```python
# v7_services/security/audit.py
class AuditLog(BaseModel):
    """v7 审计日志(独立,不可变,append-only)。"""
    
    id: ULID
    timestamp: datetime
    actor: str
    action: str
    target_type: str
    target_id: str
    details: dict
    result: Literal["success", "failure", "denied"]
    ip_address: str | None = None
    user_agent: str | None = None
    
    
class AuditLogger:
    """v7 审计日志(append-only + 签名)。"""
    
    async def log(
        self,
        actor: str,
        action: str,
        target_type: str,
        target_id: str,
        result: str,
        details: dict | None = None,
    ) -> None:
        entry = AuditLog(
            id=str(ULID()),
            timestamp=datetime.utcnow(),
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details or {},
            result=result,
        )
        
        # 签名
        entry.signature = self._sign(entry)
        
        # 写入 append-only 存储
        await self.append_only_store.add(entry)
        
        # 实时流式
        await self.stream.emit(entry)
        
        # critical 告警
        if result == "failure" and self._is_critical(action):
            await self.alert_admin(entry)
```

---

## 十一、性能监控

```python
# 自动 profile(可启用)
import cProfile
import pstats

class PerformanceProfiler:
    """v7 性能 profiler。"""
    
    def __init__(self):
        self.profiler = cProfile.Profile()
    
    async def profile_operation(self, operation: Callable):
        """profile 单个操作。"""
        
        self.profiler.enable()
        try:
            result = await operation()
        finally:
            self.profiler.disable()
        
        # 保存 stats
        stats = pstats.Stats(self.profiler)
        stats.dump_stats(f"/tmp/profile-{operation.__name__}.prof")
        
        return result
```

---

## 十二、Logs 查询示例

```bash
# Loki 查询语法
{job="v7"} |= "error" | json | duration_seconds > 10

# 慢 query
{job="v7"} | json | operation="planner" | duration_seconds > 5

# 用户反馈问题
{job="v7"} | json | user_id="user_123" | level="error"
```

---

> **下一步**: [09_DEPLOYMENT.md](./09_DEPLOYMENT.md)