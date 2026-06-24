# v7 实战手册 · 章节索引

> 这是一个**章节级别的反向索引**——按"主题词"反查"看哪一章",比 README 的速查表更细。
> 排版按章节顺序,每个主题下列出涉及的章节号。

---

## A

| 主题 | 章节 |
|---|---|
| Agent 协议(CNP/Auction/Raft/Byzantine) | [08](08-multi-agent-protocols.md) |
| AgentSpawn / AgentDie 事件 | [08](08-multi-agent-protocols.md#38-个-hook-事件) |
| A2A 集成 | [05](05-package-architecture.md) |
| API Key 管理 | [17](17-secrets-management.md) |
| appVersion(Chart) | [10](10-build-and-release.md) + [11](11-helm-deployment.md) |
| Argo Workflows | [14](14-argo-workflows.md) |
| Argo Events(Sensor) | [14](14-argo-workflows.md#sensor响应外部事件) |
| audit log | [06](06-runtime-internals.md) + [17](17-secrets-management.md) |
| auth(认证管理 CLI) | [04](04-cli-reference.md#v7-auth--认证管理) |
| autoscaling / HPA | [11](11-helm-deployment.md) |

## B

| 主题 | 章节 |
|---|---|
| Banker's Algorithm | [08](08-multi-agent-protocols.md) |
| Bayesian Belief Store | [07](07-cognition-memory.md#bayesian-belief-store) |
| Blueprint 管理 | [04](04-cli-reference.md#v7-blueprints--blueprint-模板) |
| Burn rate 告警 | [13](13-observability.md#slo-告警) |
| Byzantine 协议(未来) | [08](08-multi-agent-protocols.md#加一个新协议) |

## C

| 主题 | 章节 |
|---|---|
| Cache hit rate SLO | [13](13-observability.md) + [03](03-daily-workflow.md) |
| Chainguard / Chaos Mesh | [15](15-chaos-engineering.md) |
| CHANGELOG | [10](10-build-and-release.md) |
| chat(交互式 CLI) | [04](04-cli-reference.md#v7-chat--交互式会话) |
| CI 流水线 | [09](09-testing-strategy.md) |
| Clone + sync | [01](01-quickstart.md#1-克隆与同步) |
| CLI 完整手册 | [04](04-cli-reference.md) |
| ClusterIssuer | [02](02-project-layout.md) |
| CommandNetProtocol / CNP | [08](08-multi-agent-protocols.md#4-contract-net-protocol-cnpsmith-1980) |
| config(配置管理) | [04](04-cli-reference.md#v7-config--配置管理) |
| ConfigMap(v7.config → settings.json) | [11](11-helm-deployment.md#configmap) |
| Consensus(Raft-inspired) | [08](08-multi-agent-protocols.md#6-consensusraft-inspired) |
| Constraint Graph + I-12 | [07](07-cognition-memory.md#constraint-graph--i-12) |
| Container 资源 requests/limits | [11](11-helm-deployment.md) |
| Coverage 80% 门槛 | [09](09-testing-strategy.md) |
| CPU 压测(chaos) | [15](15-chaos-engineering.md#3-cpu-stress-cpu-压测) |
| CronWorkflow(夜间跑基线) | [14](14-argo-workflows.md#cronworkflow夜间跑基线) |
| cypress / e2e | (本仓库无,见 `v7/60_TESTING_STRATEGY.md`) |

## D

| 主题 | 章节 |
|---|---|
| Dashboard 模板(Grafana) | [13](13-observability.md#3-grafana-仪表盘) |
| Deadlock 检测(WFG + Banker) | [08](08-multi-agent-protocols.md#死锁检测-t-3) |
| Deadlock-free SLO | [13](13-observability.md#3-grafana-仪表盘) |
| Delegate 协议 | [08](08-multi-agent-protocols.md#1-delegate单点委派) |
| Devil's Advocate | [07](07-cognition-memory.md#devils-advocate) |
| Docker / Dockerfile | [10](10-build-and-release.md) |
| docs(目录) | [02](02-project-layout.md) |

## E

| 主题 | 章节 |
|---|---|
| Embedding 索引 | [07](07-cognition-memory.md#6-层记忆-l0--l5) |
| error_budget_consumed 录制规则 | [13](13-observability.md#2-prometheus-规则) |
| exec_(执行代码片段) | [04](04-cli-reference.md#v7-exec--执行代码片段) |
| ExternalSecret(Vault) | [17](17-secrets-management.md) |

## F

| 主题 | 章节 |
|---|---|
| fail-closed / fail-open 策略 | [06](06-runtime-internals.md) |
| failureThreshold | [11](11-helm-deployment.md#探针) |
| FastAPI app | [04](04-cli-reference.md#v7-serve--启动-http-服务) |
| Formal 属性测试 | [09](09-testing-strategy.md#2-形式化属性测试-formal) |
| for:` 持续时间 | [19](19-best-practices.md#7-for-持续时间-不要瞬时告警) |

## G

| 主题 | 章节 |
|---|---|
| Gauge 指标 | [13](13-observability.md#1-应用层指标) |
| GitOps(ArgoCD / Flux) | [12](12-kustomize-overlays.md) |
| glob 模式 in matcher | [08](08-multi-agent-protocols.md#38-个-hook-事件) |
| Goal / Plan / Action / Observation / Belief / Value / Request / Constraint | [06](06-runtime-internals.md#8-个原语) |
| GRAFANA 大盘 | [13](13-observability.md#3-grafana-仪表盘) |

## H

| 主题 | 章节 |
|---|---|
| health-check 探针 | [04](04-cli-reference.md#v7-serve--启动-http-服务) + [11](11-helm-deployment.md#探针) |
| healthCheck(Liveness / Readiness) | [11](11-helm-deployment.md#探针) |
| Helm chart 模板 | [11](11-helm-deployment.md) |
| Hexagonal / Ports & Adapters | [05](05-package-architecture.md) |
| Histogram bucket 显式定义 | [13](13-observability.md#1-应用层指标) + [19](19-best-practices.md#5-histogram-bucket-显式定义覆盖-slo-范围) |
| Hook 事件(38 个) | [08](08-multi-agent-protocols.md#38-个-hook-事件) |
| HPA | [11](11-helm-deployment.md) |

## I

| 主题 | 章节 |
|---|---|
| I-1 ~ I-12 不变量 | [06](06-runtime-internals.md#12-条不变量-i-1--i-12) |
| IAM + RBAC + Audit | [05](05-package-architecture.md) |
| import-cc(导入 Claude Code) | [04](04-cli-reference.md#v7-import-cc--导入-claude-code-配置) |
| init(初始化 .v7) | [04](04-cli-reference.md#v7-init--初始化工作目录) |
| Intent Recognition | [07](07-cognition-memory.md#intent-recognition) |
| invariant 失败告警 | [06](06-runtime-internals.md) + [13](13-observability.md) |
| Istio mTLS / Gateway | [02](02-project-layout.md) |

## J

| 主题 | 章节 |
|---|---|
| Jaeger(Trace 后端) | [13](13-observability.md) |
| JSON 仪表盘数据(`/v1/metrics`) | [04](04-cli-reference.md#v7-serve--启动-http-服务) |

## K

| 主题 | 章节 |
|---|---|
| k6 压测 | [16](16-load-testing.md) |
| Kanban 协议 | [08](08-multi-agent-protocols.md#2-kanban看板) |
| KernelLoop(11 阶段) | [06](06-runtime-internals.md#11-阶段主循环) |
| Knowledge Graph | [07](07-cognition-memory.md#knowledge-graph) |
| kube-prometheus-stack | [13](13-observability.md#2-prometheus-规则) |
| Kustomize overlay | [12](12-kustomize-overlays.md) |

## L

| 主题 | 章节 |
|---|---|
| L0~L5 记忆层 | [07](07-cognition-memory.md#6-层记忆-l0--l5) |
| labels(必带 prometheus: kube-prometheus) | [13](13-observability.md#2-prometheus-规则) |
| LLM Client(LiteLLM) | [05](05-package-architecture.md) + [17](17-secrets-management.md) |
| LLM tokens / cost 监控 | [13](13-observability.md#1-应用层指标) |
| logs(查看日志) | [04](04-cli-reference.md#v7-logs--看日志) |
| LTS / 滚动升级 | [11](11-helm-deployment.md#升级) |

## M

| 主题 | 章节 |
|---|---|
| Maintenance mode | [18](18-troubleshooting.md) |
| Makefile target | [02](02-project-layout.md) + [03](03-daily-workflow.md) |
| MCP server | [04](04-cli-reference.md#v7-mcp--mcp-server-管理) |
| Memory 6 层 | [07](07-cognition-memory.md#6-层记忆-l0--l5) |
| multi-region 部署 | [12](12-kustomize-overlays.md) + [10](10-build-and-release.md) |
| mypy strict(3 包) | [03](03-daily-workflow.md) + [06](06-runtime-internals.md) |

## N

| 主题 | 章节 |
|---|---|
| NetworkChaos(分区) | [15](15-chaos-engineering.md#1-network-partition网络分区) |
| NetworkPolicy | [11](11-helm-deployment.md#networkpolicy) |
| New Relic / Datadog / Tempo | [13](13-observability.md) |

## O

| 主题 | 章节 |
|---|---|
| OTLP exporter | [13](13-observability.md#4-otel--jaeger-trace) |
| Observability(Otel) | [05](05-package-architecture.md) + [13](13-observability.md) |
| ops/ 目录组织 | [02](02-project-layout.md#ops-的组织原则) |
| Overlay 模式 | [12](12-kustomize-overlays.md#常见-overlay-模式) |

## P

| 主题 | 章节 |
|---|---|
| Package 架构(L0~L5) | [05](05-package-architecture.md) |
| PDB(PodDisruptionBudget) | [11](11-helm-deployment.md) |
| PII Filter | [08](08-multi-agent-protocols.md) |
| Plan / PlanStep | [06](06-runtime-internals.md#8-个原语) |
| Pod Kill(chaos) | [15](15-chaos-engineering.md#2-pod-kill-pod-杀) |
| Pod Security Standard | [11](11-helm-deployment.md) + [19](19-best-practices.md) |
| Policy / Quality | [05](05-package-architecture.md) |
| pre-commit hook | [03](03-daily-workflow.md) |
| Priority Inheritance | [08](08-multi-agent-protocols.md) |
| PrometheusRule | [13](13-observability.md#2-prometheus-规则) |
| Pyproject 升级 | [10](10-build-and-release.md) |

## Q

| 主题 | 章节 |
|---|---|
| Qdrant(vector) | [05](05-package-architecture.md) |
| queries(PromQL cheat sheet) | [13](13-observability.md#8-关键查询-cheat-sheet) |

## R

| 主题 | 章节 |
|---|---|
| Raft-inspired Consensus | [08](08-multi-agent-protocols.md#6-consensusraft-inspired) |
| RBAC | [05](05-package-architecture.md) |
| RTO / RPO | [15](15-chaos-engineering.md) |
| Reflection Engine | [07](07-cognition-memory.md#reflection-engine) |
| Region env 注入 | [11](11-helm-deployment.md) + [12](12-kustomize-overlays.md) |
| Release / Tag | [10](10-build-and-release.md) |
| Resource requests/limits | [11](11-helm-deployment.md) |
| Retry / Circuit Breaker | [05](05-package-architecture.md) |
| Risk Register / WBS / RACI | [05](05-package-architecture.md) |
| rollback(回滚) | [11](11-helm-deployment.md#升级) + [18](18-troubleshooting.md) |
| ruff check / format | [03](03-daily-workflow.md) |
| runAsNonRoot | [11](11-helm-deployment.md) + [19](19-best-practices.md) |
| Runtime 阶段 | [06](06-runtime-internals.md#11-阶段主循环) |

## S

| 主题 | 章节 |
|---|---|
| SLO 录制规则 | [13](13-observability.md#2-prometheus-规则) + [19](19-best-practices.md) |
| SLO 告警 | [13](13-observability.md#slo-告警) |
| Sealed Secrets | [17](17-secrets-management.md) |
| Secret 管理 | [17](17-secrets-management.md) |
| Sensor(Argo Events) | [14](14-argo-workflows.md#sensor响应外部事件) |
| serve(启动 HTTP) | [04](04-cli-reference.md#v7-serve--启动-http-服务) |
| Service(3 named port) | [11](11-helm-deployment.md#3-个端口) |
| ServiceMonitor | [11](11-helm-deployment.md#servicemonitor) + [13](13-observability.md#5-servicemonitor) |
| settings.json | [04](04-cli-reference.md#v7-init--初始化工作目录) + [11](11-helm-deployment.md) |
| Skill 管理 | [04](04-cli-reference.md#v7-skills--skill-管理) + [07](07-cognition-memory.md) |
| SLO / SLI Dashboard | [13](13-observability.md#3-grafana-仪表盘) |
| SlowPod 排查 | [18](18-troubleshooting.md#8-slow-pod启动慢) |
| spike test | [16](16-load-testing.md) |
| sqlite | [05](05-package-architecture.md) + [11](11-helm-deployment.md) |
| status(状态查询) | [04](04-cli-reference.md#v7-status) |
| Stress test | [15](15-chaos-engineering.md#3-cpu-stresscpu-压测) |
| Supervisor(5 类 Check) | [06](06-runtime-internals.md#supervisor哲学-11-的-monitor-actor-模式) |
| SymPy / Hypothesis | [09](09-testing-strategy.md#2-形式化属性测试-formal) |

## T

| 主题 | 章节 |
|---|---|
| T-1~T-7 形式化定理 | [09](09-testing-strategy.md#2-形式化属性测试-formal) + [06](06-runtime-internals.md) |
| Tag / Release | [10](10-build-and-release.md) |
| Task Scheduler(5 种 Task) | [05](05-package-architecture.md) |
| template(dashboard) | [13](13-observability.md#3-grafana-仪表盘) |
| Testcontainers | [09](09-testing-strategy.md) |
| tests/ 目录 | [09](09-testing-strategy.md) |
| thresholds(severity) | [19](19-best-practices.md#6-告警分级--行动) |
| Time-based testing | [19](19-best-practices.md#17-异步路径不要-sleep用-fake_clock--asynciosleep0) |
| Tool invocation | [05](05-package-architecture.md) |
| Trace / Span | [13](13-observability.md#4-otel--jaeger-trace) |
| TROUBLESHOOTING | [18](18-troubleshooting.md) |

## U

| 主题 | 章节 |
|---|---|
| UpDownCounter | [13](13-observability.md#1-应用层指标) |
| Upgrade / Rollback | [11](11-helm-deployment.md#升级) |
| uv workspace | [02](02-project-layout.md) + [05](05-package-architecture.md) |

## V

| 主题 | 章节 |
|---|---|
| V7Error 子类 | [19](19-best-practices.md#16-错误用-v7error-子类不用裸-exception) |
| Vault(secret 后端) | [17](17-secrets-management.md) |
| values.yaml | [11](11-helm-deployment.md) |
| version 同步 | [10](10-build-and-release.md) |
| View(显式 Histogram bucket) | (改用 prometheus_client 直定义,见 [13](13-observability.md#1-应用层指标)) |
| ViolationAction | [06](06-runtime-internals.md#supervisor哲学-11-的-monitor-actor-模式) |
| v7 CLI | [04](04-cli-reference.md) |

## W

| 主题 | 章节 |
|---|---|
| Wait-For Graph(WFG) | [08](08-multi-agent-protocols.md#死锁检测-t-3) |
| WBS / RACI | [05](05-package-architecture.md) |
| Webhook(type=command/webhook/function) | [08](08-multi-agent-protocols.md#38-个-hook-事件) |
| WorkflowTemplate | [14](14-argo-workflows.md#workflowtemplate跑一个-goal) |
| Worktree | [03](03-daily-workflow.md) |

## X

| 主题 | 章节 |
|---|---|
| (空) | |

## Y

| 主题 | 章节 |
|---|---|
| yaml 模板 | [11](11-helm-deployment.md) |

## Z

| 主题 | 章节 |
|---|---|
| zero-downtime upgrade | [11](11-helm-deployment.md#升级) |

---

## 按"读者角色"找入口

### 第一次接触 v7(新人 on-boarding)

1. [01](01-quickstart.md) 5 分钟跑通
2. [02](02-project-layout.md) 知道每个目录干嘛
3. [05](05-package-architecture.md) 理解 10 个包的关系
4. [04](04-cli-reference.md) 学会 CLI
5. [03](03-daily-workflow.md) 学会日常循环

### SRE / 运维

1. [11](11-helm-deployment.md) + [12](12-kustomize-overlays.md) 部署
2. [17](17-secrets-management.md) Secret 流程
3. [13](13-observability.md) 监控
4. [14](14-argo-workflows.md) 短任务
5. [15](15-chaos-engineering.md) 故障演练
6. [16](16-load-testing.md) 容量
7. [18](18-troubleshooting.md) 出事查这里

### 后端开发(改内核)

1. [05](05-package-architecture.md) 分层
2. [06](06-runtime-internals.md) KernelLoop + 不变量
3. [09](09-testing-strategy.md) 测试
4. [19](19-best-practices.md) 18 条铁律

### AI Agent 应用层(改 services / cognition)

1. [07](07-cognition-memory.md) 记忆
2. [08](08-multi-agent-protocols.md) 协议
3. [06](06-runtime-internals.md) 内核接口
4. [13](13-observability.md) 监控接入

### 发版 / 维护

1. [10](10-build-and-release.md) 流程
2. [11](11-helm-deployment.md) chart 升级
3. [12](12-kustomize-overlays.md) overlay 同步
4. [18](18-troubleshooting.md) 出事兜底

---

## 一句话总结每章

| 章节 | 一句话 |
|---|---|
| 01 | 5 分钟跑通 v7 |
| 02 | 找东西的地图 |
| 03 | 每天的 4 个命令 |
| 04 | CLI 13 个子命令全解 |
| 05 | 10 个包,6 层,5 个 adapter |
| 06 | 8 原语 + 11 阶段 + 12 不变量 |
| 07 | 6 层记忆 + Constraint Graph + Devil's Advocate |
| 08 | 6 协议 + 38 事件 + WFG + Raft |
| 09 | 单测 412 + 形式化 7 + 混沌 + 压测 |
| 10 | 镜像 / 版本 / CHANGELOG / Tag |
| 11 | Helm 12 模板 + 3 端口 + Secret 引用 |
| 12 | Kustomize base + 3 overlay |
| 13 | Prometheus + Grafana + OTel + Jaeger + k6 |
| 14 | WorkflowTemplate + Cron + Sensor |
| 15 | chaos_test.sh 4 场景 |
| 16 | k6 4 脚本 + runner |
| 17 | Secret 3 套(Vault / K8s / Sealed) |
| 18 | 10 类故障 + 排查路径 |
| 19 | 18 条铁律(从代码里抽的) |
