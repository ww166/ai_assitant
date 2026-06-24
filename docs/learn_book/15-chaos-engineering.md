# 15 · 混沌工程

> 入口:`scripts/chaos_test.sh`(4 类场景)
> 后端:Chaos Mesh(集群需提前安装)
> 目标集群:生产副本(`v7-prod-*` namespace)

---

## 前置

```bash
# 1. 装 chaos-mesh
helm repo add chaos-mesh https://charts.chaos-mesh.org
helm install chaos-mesh chaos-mesh/chaos-mesh \
  --namespace chaos-mesh --create-namespace

# 2. 验证
kubectl get pods -n chaos-mesh
# chaos-controller-manager, chaos-daemon, chaos-dashboard 都 Running

# 3. 设置 endpoint
export V7_ENDPOINT="https://v7-prod-us.example.com"
```

## 4 类场景

### 1. Network Partition(网络分区)

```bash
bash scripts/chaos_test.sh partition
```

注入方式:Chaos Mesh `NetworkChaos`,`action: partition`,`duration: 30s`。

**验证点**:
- `/health/live` 仍然 200(分区不影响本地状态)
- 多副本之间暂时不可达时,HPA 不抖动
- 分区恢复后,数据一致性靠 I-3(可重放)兜底

### 2. Pod Kill(Pod 杀)

```bash
bash scripts/chaos_test.sh podkill
```

注入方式:`kubectl delete pod --grace-period=0 --force`。

**验证点**:
- 1 个 pod 死后,Deployment 自动重启(replicas >= 2)
- `/health/ready` 不会全挂(只要还有 1 个 ready)
- 15s 内新 pod 进入 Running

### 3. CPU Stress(CPU 压测)

```bash
bash scripts/chaos_test.sh cpu
```

注入方式:`kubectl exec` 在目标 pod 跑 `dd if=/dev/urandom`,60s。

**验证点**:
- HPA 看到 CPU > 70% 触发扩容
- Prometheus `v7_cpu_usage_percent` 在 30s 内飙到 80%+
- 60s 内 replicas 至少 +1

### 4. LLM Provider Fail(LLM 失败)

```bash
bash scripts/chaos_test.sh llm
```

注入方式:NetworkChaos `action: drop`,目标 `api.anthropic.com`。

**验证点**:
- v7 切到 fallback model(`anthropic/claude-haiku-4-5`)
- Prometheus `v7_llm_tokens_total{model="claude-haiku-4-5"}` 上升
- `v7_llm_cost_usd_total` 不爆(haiku 比 sonnet 便宜)
- 60s 内 goal 不挂,只是变慢

## 跑全部

```bash
bash scripts/chaos_test.sh all
```

依次跑 partition → podkill → cpu → llm,最后做 RTO/RPO 校验(当前是 stub,真正 RTO 检查需要业务 SLA 配合)。

## 加一个新场景

例:加"Postgres 慢查询"。

1. `scripts/chaos_test.sh` 加函数:

```bash
chaos_postgres_slow() {
    log_test "Postgres Slow Query: inject 2s latency on SELECT"

    kubectl apply -f - <<EOF
apiVersion: chaos-mesh.org/v1alpha1
kind: StressChaos
metadata:
  name: v7-pg-slow
  namespace: v7
spec:
  mode: all
  selector:
    namespaces: [v7-prod-us]
    labelSelectors:
      app.kubernetes.io/name: postgres
  stressors:
    cpu:
      workers: 2
      load: 80
  duration: "60s"
EOF

    sleep 30
    log_info "Check v7 latency via Prometheus..."
    # 调用 promtool 或 curl Prometheus 查询
    log_pass "Postgres slow test completed"
}
```

2. 在 `main()` 的 `case` 加 `"pg-slow") chaos_postgres_slow ;;`
3. 提交 PR

## 跑混沌实验的纪律

| 规则 | 为什么 |
|---|---|
| **先 staging,后 prod** | staging 完全验证再上 prod |
| **一次只注入 1 个故障** | 多故障叠加难以归因 |
| **配监控 + 告警 + 人在场** | 混沌失控要能立即回滚 |
| **实验后清理** | 删 Chaos 资源,恢复原状 |
| **结果记录到 runbook** | 长期看哪些故障是常态 |
| **每个实验一个 Jira / Issue** | 跟踪 + 复盘 |

## 验证检查清单

每个场景跑完后,看:

- [ ] 故障注入期间,服务仍然响应(不是 0%)
- [ ] 故障恢复后,5 分钟内所有指标回到基线
- [ ] 没有触发不相关的告警(eg. 数据库告警响了但其实是网络故障)
- [ ] Grafana dashboard 上没有异常突变
- [ ] 审计日志里有 Supervisor 的 intervention 记录
- [ ] Cost 没异常增加(eg. 重试风暴)

## 与 K6 压测的区别

| 维度 | Chaos | k6 |
|---|---|---|
| 目的 | 验证故障下的稳定性 | 验证容量上限 |
| 注入 | 故障(网络/CPU/进程) | 流量(并发 RPS) |
| 度量 | 可用性 / 自愈 | 吞吐量 / 延迟 |
| 工具 | Chaos Mesh | k6 |
| 跑法 | `bash scripts/chaos_test.sh` | `bash ops/k6/run-load-tests.sh` |

两者应该**正交**做,不能合到一起。
