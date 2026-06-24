# 19 · 最佳实践

> 这 18 条是从 v7 仓库的代码、Chart、Prometheus 规则、Helm values 抽出来的"反复出现的模式"。**它们不是规则,是经验**——但每一条都有具体出处。

---

## 1. 依赖方向单向(从下到上)

L5 → L4 → L3 → L2 → L1 → L0,**绝不反向**。`v7-core` 不能 `import v7_channels`,`v7-infra` 不能 `import v7-services`。

**怎么验证**:
```bash
# 找反向 import
for pkg in v7-shared v7-infra v7-core v7-agents v7-cognition; do
  echo "=== $pkg ==="
  grep -r "from v7_" packages/$pkg/src | grep -E "v7_(services|channels|cli)" && echo "  ❌ 反向 import" || echo "  ✅ clean"
done
```

**为什么**:反向依赖会让共享基础包被上层重业务逻辑污染,无法独立演化。

## 2. 不变量(I-N)必跑、必测、必形式化

- 每条不变量必须有单元测试
- 性能敏感的(如 I-12 Constraint Propagation)必须有 Hypothesis 属性测试
- 在 `tests/formal/test_T*.py` 落盘
- 改不变量要更新 `v7/15_INVARIANTS.md`

**为什么**:不变量是 v7 的根,一旦某条失效,下游所有"建立在它之上"的设计都会崩。

## 3. Secret 永远走 `valueFrom: secretKeyRef`

**绝不**把 API Key / Token 写进 `values.yaml`、ConfigMap、image、`.env`(后者只允许本地 dev)。

仓库里 `helm/v7/values.yaml` 116-126 行只写 Secret **名**,真实值在 K8s Secret / Vault / Sealed Secrets。

**为什么**:Git 一旦 push,公开仓库里的 Secret 立即被扫描器抓走。`valueFrom` 是 K8s 的标准隔离层。

## 4. SLO 录制规则是"单一真相"

dashboard 面板、Prometheus alert、k6 阈值,**三者必须读同一个录制规则**(如 `v7:slo:burn_rate:1h`),不要各自重算。

**反模式**:
```promql
# 在 dashboard 里
sum(rate(v7_http_requests_total{status!~"5.."}[1h])) / ...

# 在 alert 里
sum(rate(v7_http_requests_total{status!~"5.."}[1h])) / ...  # 又一遍
```

**正模式**:
```promql
# slo-rules.yaml
- record: v7:slo:burn_rate:1h
  expr: ...

# alert
expr: v7:slo:burn_rate:1h > 14.4

# dashboard
expr: v7:slo:burn_rate:1h
```

**为什么**:三处算 SLO,三处会漂。改 SLO 目标时漏改一处,告警和面板互相撒谎。

## 5. Histogram bucket 显式定义,覆盖 SLO 范围

`v7_http_request_duration_seconds` 的 bucket 显式覆盖 0~60s(`metrics.py:65-71`),不是用 `prometheus_client` 默认(默认只到 10s)。

**为什么**:P99 SLO 30s,默认 bucket 让所有 >10s 的请求全进 +Inf,P99 被 clamp 到 10s,SLO 名存实亡。

## 6. 告警分级 = 行动

| 严重度 | 行动 | 例子 |
|---|---|---|
| critical | 立刻 page on-call,5min 响应 | 死锁、API 全挂 |
| warning | 创 ticket,4h 响应 | SLO burn rate 升高 |
| info | 邮件,1 工作日 | 慢漂移、3d burn 1.1x |

`severity: info` 的告警**不应该 page**,`severity: critical` 的**必须 page**。混了就是"狼来了"。

## 7. 用 `for:` duration,不要瞬时告警

```yaml
expr: v7_cpu_usage_percent > 80
for: 10m      # 必须持续 10 分钟才触发
```

**为什么**:瞬时告警会被 deploy / batch job 期间的尖刺误触发,运维 24h 内被叫醒 50 次就麻木了。

## 8. 命名空间 + region 用 env,不用代码

Helm chart 不写死 region,deployment.yaml 通过 env `V7_REGION` / `V7_CLUSTER_NAME` 注入,代码读环境变量。

**为什么**:同一份 chart 能在 3 个 region 用,Kustomize patch 只改 namespace + replicas,代码零差异。

## 9. `runAsNonRoot: true` + `readOnlyRootFilesystem: true`

`helm/v7/values.yaml` 第 24-37 行:

```yaml
podSecurityContext:
  runAsNonRoot: true
  runAsUser: 1000
  fsGroup: 1000
securityContext:
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: [ALL]
```

**为什么**:满足 Pod Security Standard `restricted` profile,审计、合规、避免供应链攻击一票搞定。

## 10. 镜像 tag 带版本,不用 `latest`

`helm/v7/values.yaml` 第 9 行 `tag: "7.0.0"`,**不是 `latest`**。

**为什么**:`latest` 让你在 2 周前部署的 pod 静默变成 2 周后构建的版本,bug 复现链路断裂。

## 11. Kustomize 差异化只改"差量",不复制定义

`ops/kustomize/overlays/us-east-1/kustomization.yaml` 只放:

- `namespace` 变更
- `V7_REGION` / `V7_CLUSTER_NAME` env 注入
- `replicas`
- 镜像 tag

**绝不**把 deployment 整个重写。`base` 改了一处,所有 overlay 自动同步。

## 12. 每条 SLO 都有 3 个 artifact

| Artifact | 文件 | 作用 |
|---|---|---|
| 录制规则 | `ops/prometheus/slo-rules.yaml` | 算 SLO |
| 告警 | 同上 | 触发响应 |
| 面板 | `ops/grafana/dashboards/v7-slo-sli.json` | 可视化 |

三者**必须**绑同一个 metric / recording rule。详见 #4。

## 13. `make test` 4 步全过才合并

```
ruff check + ruff format --check + mypy + pytest --cov-fail-under=80
```

任何一步不过 → 拒绝合并。**不要用 `--no-verify`**,不要单独放行。

## 14. 给每条加新代码写一个失败测试

TDD 不是教条,但**新代码** + **新测试**一起提交,reviewer 才有信心。如果 PR 只改 src 不改 tests,基本可以拒。

## 15. 看现有代码再写新代码

`grep -r "YourClassName" packages/ ops/` 看看是不是已经有人写过。v7 已经有 6 个 Agent 协议、5 类 Check、6 层记忆,大部分"新需求"实际是"复用 + 配置"。

## 16. 错误用 `V7Error` 子类,不用裸 Exception

```python
from v7_shared.errors import V7Error, CostBudgetExceeded

raise CostBudgetExceeded(
    "Budget $50 exhausted at goal goal_12345",
    current_cost=50.01,
    budget=50.0,
)
```

**为什么**:`v7-shared/errors.py` 是结构化错误体系,Supervised / Hook / Alert 全靠 error class 决定 ViolationAction。裸 Exception 会让所有错误都被当作 "Unknown" → Abort。

## 17. 异步路径不要 sleep,用 fake_clock / asyncio.sleep(0)

测试里:

```python
async def test_decay():
    clock = fake_clock(start=now)
    await clock.advance(hours=25)
    await memory.decay()
    assert memory.get(key) is None
```

**不要** `await asyncio.sleep(86400)` —— 真的等 24 小时。

## 18. 监控先于发布

新功能上线前必须:

- [ ] 加了 metric(在 `metrics.py` 注册)
- [ ] 在 `slo-rules.yaml` 或 `prometheusrule.yaml` 加告警
- [ ] 在 Grafana 仪表盘加面板(或新 dashboard)
- [ ] 在 `13-observability.md` 加示例查询
- [ ] runbook 写"如果这个 metric 红了,看 X"

**没监控就上线 = 裸奔**。

---

## 总结:18 条 cheat sheet

| # | 规则 | 一句话 |
|---|---|---|
| 1 | 单向依赖 | L0→L1→L2→L3→L4→L5,绝不反向 |
| 2 | 不变量必测 | I-N 三件套:实现 + 单测 + 形式化 |
| 3 | Secret 不入 Git | `valueFrom: secretKeyRef` |
| 4 | 单一真相 | dashboard / alert / k6 共享 recording rule |
| 5 | Histogram 显式 bucket | 覆盖 SLO 范围 |
| 6 | 告警分级 = 行动 | critical page, info 邮件 |
| 7 | `for:` 必填 | 防瞬时误报 |
| 8 | region 用 env | 一份 chart 走 3 region |
| 9 | runAsNonRoot + readOnly | PSS `restricted` |
| 10 | tag 带版本 | 不用 `latest` |
| 11 | Kustomize 只改差量 | 不复制定义 |
| 12 | SLO 三个 artifact | 录制 + 告警 + 面板 |
| 13 | `make test` 全过 | CI 卡点 |
| 14 | 改 src 改 test | 不裸 PR |
| 15 | 写前先 grep | 90% 是复用 |
| 16 | V7Error 子类 | 不用裸 Exception |
| 17 | 测试不 sleep | fake_clock |
| 18 | 监控先于发布 | 4 件套齐全 |

## 写给 v7 团队

- 这 18 条不是教条,每年 review 一次,该加加,该删删
- 一条新规则要被多数人遵守 3 次以上,才写进这章
- 任何规则有反例,先看是不是规则错了,再看是不是反例错了
- 实践 > 理论:在 `v7/00_*` 设计文档里的是"为什么",在这里的是"怎么做"
