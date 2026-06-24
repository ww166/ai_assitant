# 13 · 可观测性

> 涉及目录:`ops/prometheus/` / `ops/grafana/` / `ops/otel-collector/` / `ops/jaeger/` / `ops/k6/`
> 应用层:`packages/v7-channels/src/v7_channels/metrics.py` + `http_server.py`
> 一个统一的视角:**指标从应用 → OTel Collector → Prometheus → Grafana;Trace 从应用 → OTLP → Jaeger**。

---

## 1. 应用层指标

`metrics.py` 用 `prometheus_client` 定义 20+ 个指标,核心:

| 指标 | 类型 | Labels | 用途 |
|---|---|---|---|
| `v7_http_requests_total` | Counter | status, endpoint, method | 通用 HTTP QPS / 错误率 |
| `v7_http_request_duration_seconds` | Histogram | endpoint, method, status | 延迟直方图,bucket 覆盖 0~60s |
| `v7_llm_tokens_total` | Counter | model | LLM token 消耗 |
| `v7_llm_cost_usd_total` | Counter | model | LLM 成本(USD) |
| `v7_deadlock_detections_total` | Counter | agent_id | 死锁检测次数 |
| `v7_cache_hit_rate` | Gauge | — | 缓存命中率 ∈ [0,1] |
| `v7_cost_today_usd` | Gauge | — | 今日成本,午夜 UTC 重置 |
| `v7_active_sessions` | Gauge | — | 活跃会话数 |
| `v7_start_time_seconds` | Gauge | — | 进程启动时间(Unix epoch) |
| `v7_tool_invocations_total` | Counter | tool, outcome | 工具调用 |
| `v7_supervisor_interventions_total` | Counter | reason | Supervisor 干预次数 |
| `v7_invariant_violations_total` | Counter | invariant_id | I-1~I-12 违反次数 |
| `v7_channel_messages_total` | Counter | channel, direction | 通道消息流量 |
| `v7_goal_status_total` | Counter | from_status, to_status | Goal 状态机迁移 |
| `v7_cpu_usage_percent` / `v7_memory_usage_percent` | Gauge | — | 资源占用 |
| `v7_kernel_loop_duration_seconds` | Histogram | loop_state | KernelLoop 各阶段耗时 |

所有指标在 `/metrics` 暴露(Prometheus 格式),`http_server.py` 的 FastAPI 路由。

## 2. Prometheus 规则

`ops/prometheus/` 下两个文件:

| 文件 | 角色 | 条数 |
|---|---|---|
| `prometheusrule.yaml` | 运营告警(V7HighErrorRate / V7Down / V7HighLatency / V7CostOverLimit / V7DeadlockDetected / V7LowCacheHitRate / V7PodCrashLooping / ...) | 11 警报 |
| `slo-rules.yaml` | SLO 告警 + 录制规则(burn rate, error budget, latency P99, cache hit, deadlock-free) | 6 组,9 警报 + 12 录制 |

两者 label 都要 `prometheus: kube-prometheus` 才能被 Prometheus CR 选中(详见 `12-kustomize-overlays.md` 里 kustomize 的全局 label)。

### SLO 录制规则

`v7:slo:*` 是 Grafana 仪表盘和告警共享的"单一真相":

```
v7:slo:availability_30d:ratio                 # 30 天成功率
v7:slo:availability_30d:error_budget_consumed_percent   # 预算消耗%
v7:slo:burn_rate:1h / 6h / 24h / 3d          # 多窗口 burn rate
v7:slo:latency_p99:5m / 30m / 30m:global     # P99
v7:slo:cost:daily_budget_consumed_percent    # 成本%
v7:slo:cache_hit_rate:5m                     # 缓存命中率
v7:slo:deadlock_free:1h                      # 1 (无死锁) / 0 (有)
```

### SLO 告警

按 Google SRE Workbook 多窗口多 burn rate:

| Alert | 条件 | 严重度 |
|---|---|---|
| `V7AvailabilityBurnRateHighFast` | 1h > 14.4 AND 6h > 14.4 (2m) | critical |
| `V7AvailabilityBurnRateHighSlow` | 6h > 6 (5m) | warning |
| `V7AvailabilityBurnRateOnTrack` | 3d > 1.1 (6h) | info |
| `V7CacheHitRateBelowSLO` | cache_hit_rate < 0.85 (15m) | warning |
| `V7DeadlockDetectedSLOViolation` | deadlock_free:1h == 0 (1m) | critical |

## 3. Grafana 仪表盘

`ops/grafana/dashboards/v7-slo-sli.json` —— 13 面板的 SLO/SLI 看板,UID = `v7-slo-sli`。

主要面板:

| 面板 ID | 标题 | 查询 |
|---|---|---|
| 1 | SLO: Availability (30d) | `v7:slo:availability_30d:ratio` |
| 2 | SLO: P99 Latency | `v7:slo:latency_p99:30m:global` |
| 3 | SLO: Daily Cost | `v7_cost_today_usd` |
| 4 | SLO: Deadlock-free | `v7:slo:deadlock_free:1h` |
| 5 | SLI: Success vs Error Rate | `rate(v7_http_requests_total{status=~"2.."}) / rate(...)` |
| 6 | SLI: P50/P95/P99 by Endpoint | `histogram_quantile(...)` |
| 7 | SLI: Throughput by Endpoint | `sum by (endpoint, status) (rate(...))` |
| 8 | Service Uptime | `time() - v7_start_time_seconds` |
| 9 | Active Sessions | `v7_active_sessions` |
| 10 | LLM Usage by Model | `sum by (model) (rate(v7_llm_tokens_total))` |
| 11 | Error Budget Burn Rate (multi-window) | 4 条 burn rate 曲线 |
| 12 | Error Budget Remaining (30d) | `clamp_min(100 - v7:slo:availability_30d:error_budget_consumed_percent, 0)` |
| 13 | Budget Burn Rate (1h fast-burn) | `v7:slo:burn_rate:1h` |

面板里有 4 个 templating 变量:
- `${datasource}` —— Prometheus UID(默认 `prometheus`)
- `${service_name}` —— 默认 `v7`
- `${jaeger_base_url}` —— 隐藏,默认 `https://jaeger.v7.example.com`
- `${prometheus_base_url}` —— 隐藏

## 4. OTel + Jaeger Trace

`ops/otel-collector/` 部署 OTel Collector,ConfigMap 接收 OTLP gRPC(4317) + OTLP HTTP(4318),导出到:

- Jaeger(OTLP,14250/14268)
- Prometheus(exporter on 8889)—— Prometheus 抓这一端口转成原生 Prom 格式
- 后端 APM(Tempo / Datadog / New Relic)

应用通过 `v7-infra.observability.tracer.setup_telemetry(otlp_endpoint=...)` 接 OTLP。

`ops/jaeger/all-in-one.yaml` 部署单实例 Jaeger(开发用,生产用分布式后端)。

## 5. ServiceMonitor

`ops/prometheus/servicemonitor.yaml` 让 kube-prometheus-stack 自动发现 v7 Pod 并抓 `/metrics`:

```yaml
spec:
  endpoints:
    - port: http-metrics   # 9090
      path: /metrics
      interval: 30s
```

label `release: prometheus` 让默认 Prometheus operator 选中。

## 6. 加自定义指标

例:加一个 `v7_my_feature_invoked_total`。

1. **`packages/v7-channels/src/v7_channels/metrics.py`**:
   ```python
   "my_feature_invoked_total": Counter(
       "v7_my_feature_invoked_total",
       "Number of times my feature was invoked",
       ["outcome"],
       registry=registry,
   ),
   ```
2. **使用处**:
   ```python
   from v7_channels.metrics import get_metrics
   get_metrics()["my_feature_invoked_total"].labels(outcome="ok").inc()
   ```
3. **Prometheus 验证**:
   ```bash
   curl -s http://v7-pod:9090/metrics | grep v7_my_feature
   ```
4. **Grafana 面板**:在 `v7-slo-sli.json` 加一个 panel,query 写 `rate(v7_my_feature_invoked_total[5m])`
5. **告警**(可选):在 `prometheusrule.yaml` 加 `V7MyFeatureDown`,expr `rate(v7_my_feature_invoked_total[5m]) == 0 for 10m`

## 7. SLO 告警

加一条 SLO 监控"我的新功能的失败率 < 1%":

1. **`slo-rules.yaml`** 加:
   ```yaml
   - record: v7:slo:my_feature:error_budget_30d
     expr: |
       1 - (sum(rate(v7_my_feature_invoked_total{outcome="ok"}[30d])) /
            sum(rate(v7_my_feature_invoked_total[30d])))
   - alert: V7MyFeatureBurnRateHigh
     expr: v7:slo:my_feature:error_budget_30d > 0.01
     for: 5m
     labels: {severity: warning, service: v7, slo: my_feature}
     annotations:
       summary: "v7 my_feature SLO burn rate elevated"
   ```
2. **Grafana 面板**:query 写 `v7:slo:my_feature:error_budget_30d`
3. **跑 `make test`**

## 8. 关键查询 cheat sheet

```promql
# 错误率(5m)
sum(rate(v7_http_requests_total{status=~"5.."}[5m])) / sum(rate(v7_http_requests_total[5m]))

# P99 延迟(5m, by endpoint)
histogram_quantile(0.99, sum by (le, endpoint) (rate(v7_http_request_duration_seconds_bucket[5m])))

# LLM 成本(过去 1h)
increase(v7_llm_cost_usd_total[1h])

# Burn rate 接近 1x(3d window)
v7:slo:burn_rate:3d

# 当前活跃会话
v7_active_sessions

# 上次死锁距今多久
time() - (timestamp(v7_deadlock_detections_total))  # 需要先 max() 处理
```

## 9. 一图全览

```
┌─────────────┐    /metrics    ┌──────────────────┐
│  v7 Pod     │───────────────►│ kube-prometheus  │
│  (9090)     │                │ stack            │
└──────┬──────┘                └────────┬─────────┘
       │ OTLP gRPC                       │ PromQL
       ▼                                  ▼
┌─────────────┐                ┌──────────────────┐
│ OTel        │                │ Grafana          │
│ Collector   │                │ (v7-slo-sli)     │
│ (4317)      │                └──────────────────┘
└──────┬──────┘                       ▲
       │ OTLP                         │ queries
       ▼                              │
┌─────────────┐                       │
│ Jaeger      │───────────────────────┘
│ (14250)     │  (link from dashboard)
└─────────────┘
```
