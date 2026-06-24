# 18 · 故障排查

> 10 类常见问题 + 排查路径。按"出现频率 × 严重度"排序。

---

## 1. `uv sync` 失败

```
error: No solution found when resolving dependencies
```

**排查**:
```bash
# 1. 看具体冲突
uv sync --verbose 2>&1 | head -50

# 2. 大概率是 uv.lock 与 pyproject.toml 不一致
uv lock

# 3. 如果是单个包版本冲突,看是哪个包
grep -A 5 "^name = " uv.lock | head -30
```

**根因**:`pyproject.toml` 改了但没跑 `uv lock`,或有人在另一个分支 lock 了新版本。

## 2. `make test` 失败但单测过

**症状**:`uv run pytest packages/X/tests/unit/test_y.py` 100% 过,但 `make test` 报失败。

**排查**:
```bash
# 1. 先看是哪一步失败
make test 2>&1 | grep -E "==>|FAIL|ERROR"

# 2. 多半是 lint(ruff check)或 format(ruff format --check)
uv run ruff check .
uv run ruff format --check .

# 3. 修
make format
```

## 3. mypy 报"Cannot find implementation" 或 "missing type stubs"

**症状**:`mypy packages/v7-cognition` 报某个 import 找不到。

**排查**:
```bash
# 1. 看是哪个包
mypy packages/v7-cognition 2>&1 | grep "Cannot find"

# 2. 检查是否漏了依赖(typer/rich/Pydantic 等)
grep "typer" packages/v7-cognition/pyproject.toml

# 3. 加
#  packages/v7-cognition/pyproject.toml
#  dependencies = [..., "types-requests"]
```

## 4. 服务起不来:CrashLoopBackOff

```bash
# 1. 看 pod 当前状态
kubectl get pods -n v7-prod-us
# NAME                  READY   STATUS             RESTARTS
# v7-7d4f5b6c8d-abcde   0/1     CrashLoopBackOff   3

# 2. 看最近一次启动日志
kubectl logs -n v7-prod-us v7-7d4f5b6c8d-abcde --previous

# 3. 看 event
kubectl describe pod -n v7-prod-us v7-7d4f5b6c8d-abcde | tail -30
```

**常见原因**:

| Event | 原因 | 修 |
|---|---|---|
| `FailedMount` | Secret/PVC 不存在 | `kubectl get secret,pvc -n v7-prod-us` |
| `ImagePullBackOff` | 镜像 tag 错 / 私有仓库鉴权 | `kubectl get secret -n v7-prod-us` + 检查 `imagePullSecrets` |
| `CreateContainerConfigError` | envFrom 引用的 ConfigMap/Secret 不存在 | 同上 |
| `Liveness probe failed` | 启动慢或 hang | 调 startupProbe.failureThreshold |
| 真实 app 错误 | 看 application log | 见下 |

## 5. Application 启动失败

```bash
# 1. 看完整 log
kubectl logs -n v7-prod-us <pod> --previous --tail=200

# 2. 常见错误模式
```

| 错误 | 原因 | 修 |
|---|---|---|
| `ModuleNotFoundError: v7_channels` | 镜像构建时没装 v7-cli workspace | 检查 Dockerfile / uv install |
| `KeyError: 'ANTHROPIC_API_KEY'` | env var 没注入 | 检查 Secret + 部署 |
| `sqlite3.OperationalError: unable to open database file` | PVC 没挂载 | 检查 `persistence.enabled: true` |
| `RuntimeError: No meter provider` | OTel 没 setup | 调 `v7_infra.observability.setup_telemetry(...)` |
| `pydantic.ValidationError` | settings.json 字段错 | 跟 helm values 字段对齐 |

## 6. 告警响了但服务正常

```bash
# 1. 看告警详情
kubectl get prometheusrules -n monitoring
kubectl describe prometheusrules -n monitoring <name>

# 2. 直接查 Prometheus
kubectl port-forward -n monitoring svc/prometheus-operated 9090
# 浏览器打开 http://localhost:9090/alerts
# 输入告警名,看 active vs silenced
```

**常见误报**:
- 阈值太严:把 `> 0.5` 调成 `> 0.8`
- 窗口太短:把 `for: 1m` 调成 `for: 5m`
- 漏掉正常行为:比如 batch job 期间 CPU 高
- 维护窗口没设:Alertmanager 的 `mute_time_intervals`

## 7. Grafana 面板"No data"

**排查**:
1. 选对 datasource(左上角下拉)
2. 改 time range(右上角)
3. 直接用 Prometheus 验证 metric 在不在:
   ```
   curl "http://prometheus-operated:9090/api/v1/query?query=v7_http_requests_total"
   ```
4. 常见原因:
   - ServiceMonitor 没标对 labels
   - NetworkPolicy 拦了 Prometheus → v7 的连接
   - 用了 `sum by (label)` 但 label 不存在(见 [13](13-observability.md) §指标说明)

## 8. Slow Pod(启动慢)

```bash
# 1. 看 startupProbe
kubectl get pod -n v7-prod-us <pod> -o jsonpath='{.spec.startupProbe}'

# 2. 启动时间分布
kubectl get pod -n v7-prod-us <pod> -o jsonpath='{.status.containerStatuses[0].state}'

# 3. 拉镜像慢? 用 distroless / 预热镜像
# 4. 模型加载慢? 用 sidecar 缓存
# 5. SQLite 初始化慢? 看 PVC IOPS
```

## 9. 内存泄漏 / OOMKilled

```bash
# 1. 看 pod 退出码
kubectl get pod -n v7-prod-us <pod> -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
# OOMKilled

# 2. 看曲线
# Grafana: container_memory_working_set_bytes
# 看是不是单调上升

# 3. 临时缓解
kubectl set resources deployment v7 -n v7-prod-us --limits=memory=8Gi

# 4. 找根因
# - py-spy dump: py-spy dump --pid <pid>
# - memray: memray run -m v7_cli,然后 memray flamegraph
```

## 10. 多区域不一致

**症状**:us-east-1 正常,eu-west-1 报警。

```bash
# 1. 对比配置
kustomize build ops/kustomize/overlays/us-east-1 > /tmp/us.yaml
kustomize build ops/kustomize/overlays/eu-west-1 > /tmp/eu.yaml
diff /tmp/us.yaml /tmp/eu.yaml

# 2. 看 Secret
kubectl get secret -n v7-prod-us
kubectl get secret -n v7-prod-eu

# 3. 看镜像版本
kubectl get deploy -n v7-prod-us v7 -o jsonpath='{.spec.template.spec.containers[0].image}'
kubectl get deploy -n v7-prod-eu v7 -o jsonpath='{.spec.template.spec.containers[0].image}'
```

**常见原因**:
- overlay 漏同步
- Vault IAM 权限不一致
- region image 缓存过期(私有仓库必备)

## 紧急止血 SOP

```bash
# 1. 把流量从问题 region 切走(DNS 改 TTL 到 60s)
# 在 DNS 服务商把 v7-prod-us.example.com 改到 v7-prod-eu

# 2. scale 0
kubectl scale deployment v7 -n v7-prod-us --replicas=0

# 3. 排查(可以开 maintenance 模式)
# helm install v7 helm/v7 -n v7-prod-us --set v7.config.maintenanceMode=true

# 4. 修复后恢复
kubectl scale deployment v7 -n v7-prod-us --replicas=5
```

## 联系 / 升级

| 严重度 | 联系人 | 响应时间 |
|---|---|---|
| P0 服务全挂 | on-call SRE | 5min |
| P1 区域挂 | 区域 owner | 15min |
| P2 性能降级 | v7 平台组 | 4h |
| P3 体验问题 | 产品组 | 下个工作日 |
