# v7 实战手册 (learn_book)

> **目标读者**:v7 项目的开发者、运维、SRE、贡献者。
> **目的**:把"读源码"变成"看这本手册就能干活",并保证手册里的每一条命令、路径、配置都能在当前仓库里直接跑通。

---

## 本手册不是什么

- **不是 API 文档**。Python API 字段定义看 `v7-shared/v7_core/v7_cognition/...` 各包的源码或 `v7/80+` 设计文档。
- **不是学术讲义**。T-1~T-7 定理的证明在 `tests/formal/` 与 `v7/21_FORMAL_THEOREMS.md`。
- **不是市场材料**。v7 的设计动机与对比写在 `v7/00_*` 系列。

## 本手册是什么

把当前仓库**真实存在**的工具链、命令、路径、配置、监控面板、告警、混沌场景、负载测试串成一条"用户视角"的工作流。每条命令都可以直接复制运行——给出的 `make` target、shell 脚本路径、Helm value key、Grafana dashboard UID 都来自本仓库的 `Makefile`、`scripts/`、`helm/v7/values.yaml`、`ops/grafana/dashboards/`、`ops/prometheus/`。

## 章节地图

| 编号 | 标题 | 解决的问题 |
|---|---|---|
| 01 | [快速开始](01-quickstart.md) | 从 clone 到第一个 Goal,5 分钟内 |
| 02 | [项目布局](02-project-layout.md) | 每个目录是干嘛的、什么时候改哪里 |
| 03 | [日常开发循环](03-daily-workflow.md) | 写代码 → lint → test → type-check → commit |
| 04 | [CLI 完全手册](04-cli-reference.md) | `v7 run / serve / status / init / logs / config / skills / mcp / auth / blueprints / import-cc / exec` |
| 05 | [10 个包的分层架构](05-package-architecture.md) | L0~L5 + 横切层的职责边界 |
| 06 | [运行时内核](06-runtime-internals.md) | KernelLoop、8 原语、12 不变量、Supervisor |
| 07 | [认知与记忆](07-cognition-memory.md) | 6 层记忆、Belief、Constraint Graph、Intent |
| 08 | [多 Agent 协议](08-multi-agent-protocols.md) | CNP、Raft-inspired、Hook 系统 |
| 09 | [测试策略](09-testing-strategy.md) | 单测、属性测试、形式化、混沌 |
| 10 | [构建与发布](10-build-and-release.md) | Docker、版本号、CHANGELOG、Tag |
| 11 | [Helm 部署](11-helm-deployment.md) | Chart 结构、values、Secret 引用、探针、HPA |
| 12 | [Kustomize 多区域](12-kustomize-overlays.md) | us-east-1 / eu-west-1 / ap-southeast-1 差异化 |
| 13 | [可观测性](13-observability.md) | Prometheus 规则、Grafana 仪表盘、SLO/SLI、OTel、Jaeger、k6 |
| 14 | [Argo Workflows](14-argo-workflows.md) | WorkflowTemplate、CronWorkflow、Sensor |
| 15 | [混沌工程](15-chaos-engineering.md) | `chaos_test.sh` 4 类场景 |
| 16 | [负载测试](16-load-testing.md) | k6 4 个脚本 + runner |
| 17 | [Secret 管理](17-secrets-management.md) | API Key、Token、PII |
| 18 | [故障排查](18-troubleshooting.md) | 常见 10 类问题 + 排查路径 |
| 19 | [最佳实践](19-best-practices.md) | 从代码里抽出的 18 条规则 |

## 速查索引(按角色)

| 我想做的事 | 跳到 |
|---|---|
| 第一次跑起来 | [01](01-quickstart.md) |
| 改一个 endpoint / 加个 metric | [04 §HTTP 服务](04-cli-reference.md#serve) + [13 §加自定义指标](13-observability.md#加自定义指标) |
| 写一个新 Skill | [04 §skills](04-cli-reference.md#skills) |
| 加一个新 Helm value | [11](11-helm-deployment.md) |
| 在新区域上线 | [12](12-kustomize-overlays.md) |
| 写一个告警 | [13 §SLO 告警](13-observability.md#slo-告警) |
| 跑一次混沌实验 | [15](15-chaos-engineering.md) |
| 看 P99 是不是在涨 | [13 §Grafana](13-observability.md#grafana-仪表盘) |
| 找 Key 在哪 | [17](17-secrets-management.md) |
| 报警响了先看哪 | [18](18-troubleshooting.md) |

## 约定

- 所有命令假定 `pwd` 在仓库根目录。
- 所有 `make` target 来自 `Makefile`。
- 所有 `v7` CLI 子命令对应 `packages/v7-cli/src/v7_cli/main.py` 与 `commands/extra.py`。
- 监控相关的文件:Prometheus 规则 `ops/prometheus/`,Grafana `ops/grafana/`,OTel `ops/otel-collector/`,k6 `ops/k6/`。
- 部署相关的文件:Helm chart `helm/v7/`,Kustomize `ops/kustomize/`,脚本 `scripts/`。

## 版本基线

本手册对应 **`v7 7.0.0` GA**(参见 `CHANGELOG.md` 7.0.0 条目与 `helm/v7/Chart.yaml`)。仓库实际结构以 `git log` 与 `PROGRESS.md` 为准,手册在每个章节开头会标明涉及的源码路径,便于交叉验证。
