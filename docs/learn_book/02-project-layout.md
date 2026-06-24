# 02 · 项目布局

> 这一章回答一个问题:**我要改的东西放在哪个目录下?**

---

## 总览

```
v7/
├── packages/                  # 10 个 uv workspace 成员,核心代码
│   ├── v7-shared/            # L0+ 横切:ids / errors / config / logging / time / validation
│   ├── v7-core/              # L1 内核:8 原语 + KernelLoop + Runtime + Supervisor + 12 不变量
│   ├── v7-cognition/         # L3 认知:memory(6 层) / context / constraint / belief / intent / kg / learning
│   ├── v7-services/          # L4 服务:orchestration / multiagent / hooks / safety / security / quality / pmp / resilience / cost
│   ├── v7-agents/            # L2 Agent:profile / workflow / subagent / prompt
│   ├── v7-infra/             # L0 基础设施:persistence / sandbox / vector / graph / secrets / observability
│   ├── v7-channels/          # L5 通道:cli / http / ws / slack / discord / telegram / ...
│   ├── v7-cli/               # L5 CLI 入口:Typer
│   ├── v7-testing/           # 独立测试工具:MockLLM / factories / assertions
│   └── v7-benchmarks/        # 性能基准
│
├── ops/                       # 运维:Helm 之外的 raw manifests
│   ├── kustomize/             # 多区域基线 + overlays
│   ├── argocd/                # (本仓库未使用,改用 kustomize 直接 apply)
│   ├── prometheus/            # PrometheusRule + ServiceMonitor
│   ├── grafana/               # 仪表盘 JSON + datasource provisioning
│   ├── otel-collector/        # OTel Collector ConfigMap + Deployment
│   ├── jaeger/                # Jaeger all-in-one
│   ├── istio/                 # mTLS / Gateway / VirtualService / DestinationRule / Telemetry
│   ├── cert-manager/          # ClusterIssuer + Certificate + Ingress
│   ├── chaos/                 # Chaos Mesh 实验
│   ├── k6/                    # 4 个负载脚本 + runner
│   ├── argo-workflows/        # WorkflowTemplate / CronWorkflow / Sensor
│   ├── nginx-ingress/         # nginx values
│   └── external-dns/          # ExternalDNS
│
├── helm/                      # Helm chart(主部署方式)
│   └── v7/                    # v7 工业级 chart
│       ├── Chart.yaml
│       ├── values.yaml
│       └── templates/         # 12 个模板
│
├── scripts/                   # 一键脚本
│   ├── test.sh                # lint + type-check + test + coverage
│   ├── chaos_test.sh          # 4 类混沌场景
│   ├── deploy_multiregion.sh  # 多区域 kustomize 部署
│   └── validate_helm.py       # Helm values 校验
│
├── tests/
│   └── formal/                # 7 个形式化定理的属性测试(T-1~T-7)
│
├── docs/
│   └── operations/            # 运维 runbook
│
├── docker/
│   └── Dockerfile             # 单一镜像入口
│
├── .pre-commit-config.yaml    # 提交前 hook:ruff + mypy
├── pyproject.toml             # uv workspace 配置
├── uv.lock                    # 锁文件,**禁止手动编辑**
├── Makefile                   # 5 个 target
└── README.md
```

## 找东西的决策树

| 我要改… | 落在哪里 |
|---|---|
| 一个跨包通用的工具(时间、ID、错误码) | `packages/v7-shared/src/v7_shared/` |
| 一个内核原语(Goal/Plan/Action 等) | `packages/v7-core/src/v7_core/primitives/` |
| 一条不变量(I-1 ~ I-12) | `packages/v7-core/src/v7_core/kernel/invariants.py` |
| Supervisor 的某个 Check | `packages/v7-core/src/v7_core/supervisor/checks/` |
| 6 层记忆的某一层 | `packages/v7-cognition/src/v7_cognition/memory/` |
| Constraint Graph 的边类型 | `packages/v7-cognition/src/v7_cognition/constraint/` |
| 一个多 Agent 协议(CNP/Raft/...) | `packages/v7-services/src/v7_services/multiagent/` |
| 一个 Hook 事件(38 个之一) | `packages/v7-services/src/v7_services/hooks/` |
| 一条 LLM 调用 | `packages/v7-infra/src/v7_infra/llm/client.py` |
| 一个新的 Channel(Slack/Discord/...) | `packages/v7-channels/src/v7_channels/` |
| 一条 CLI 子命令 | `packages/v7-cli/src/v7_cli/commands/extra.py` |
| 一个新的 Prometheus 告警 | `ops/prometheus/` (slo-rules.yaml 或 prometheusrule.yaml) |
| 一个新的 Grafana 面板 | `ops/grafana/dashboards/` |
| 一个新区域的差异化配置 | `ops/kustomize/overlays/<region>/kustomization.yaml` |
| 一个 Helm value | `helm/v7/values.yaml` |
| 一个工作流(Argo) | `ops/argo-workflows/workflowtemplates/` |
| 一个混沌实验 | `ops/chaos/` |
| 一个 k6 压测场景 | `ops/k6/` |

## packages/ 内部的"标准"结构

每个 workspace 包都遵循这个布局(`hatchling` 构建后端,见各包 `pyproject.toml`):

```
packages/<pkg>/
├── pyproject.toml            # name / version / deps / [tool.hatch.build]
├── README.md                 # 包级 README(可选)
├── src/
│   └── v7_<pkg>/
│       ├── __init__.py
│       ├── <module>.py
│       ├── <submodule>/
│       │   └── __init__.py
│       └── py.typed          # PEP 561 标记
└── tests/
    ├── __init__.py
    └── unit/
        ├── __init__.py
        ├── conftest.py
        └── test_<module>.py
```

**注意 `src/` 布局**(`pyproject.toml` 里 `packages = ["src/v7_*"]`):不要把 Python 文件直接放在 `v7_<pkg>/` 顶层,要走 `src/v7_<pkg>/`。否则 `hatchling` 不会把它打进 wheel,`uv sync` 后 import 会失败。

## ops/ 的组织原则

`ops/` 是**逐个工具**划分子目录,**不要在 `ops/` 下按"dev/staging/prod"划**——环境的差异化全部走 `ops/kustomize/overlays/<region>/` 与 `helm/v7/values-<env>.yaml`(如果你创建的话)。

每个 ops 子目录都是一个独立的 GitOps 单元,可以独立被 Flux / ArgoCD / 手动 `kubectl apply` 拉取。

## Makefile 的 5 个核心 target

| target | 命令 | 作用 |
|---|---|---|
| `make install` | `uv sync --all-extras --dev` | 完整装(包含 dev 依赖) |
| `make sync` | `uv sync` | 最小装 |
| `make lint` | `ruff check .` + `ruff format --check .` | 风格 + 格式 |
| `make format` | `ruff check --fix .` + `ruff format .` | 自动修复 |
| `make type-check` | `mypy` strict(目前 3 个包) | 静态类型 |
| `make test-unit` | `pytest -m unit -v` | 单测 |
| `make test-all` | `pytest` | 所有 marker |
| `make coverage` | `pytest --cov --cov-fail-under=80` | 覆盖率,门槛 80% |
| `make benchmark` | `pytest -m benchmark --benchmark-only` | 性能基线 |
| `make run` | `python -m v7_cli` | 起 CLI |
| `make docs` | `mkdocs build --strict` | 文档 |
| `make docker-build` | `docker build -f docker/Dockerfile` | 镜像 |
| `make docker-run` | `docker run -p 8080:8080 v7:dev` | 本地容器跑 |
| `make clean` | 删除 `.pytest_cache` / `.mypy_cache` / `.ruff_cache` / `__pycache__` | |

## 一些"反直觉"但正确的设计

1. **`tests/formal/` 在仓库根,不在 `packages/*/tests/`** —— 因为这些是跨包的形式化验证(用 Hypothesis 属性测试),不属于任何单个包。
2. **`ops/kustomize/overlays/<region>/` 没有 `base.yaml`,只有 `kustomization.yaml`** —— `base` 走 `../../base` 引用(参见 `ops/kustomize/overlays/us-east-1/kustomization.yaml` 第 8 行)。
3. **`v7/` 目录(80+ 设计文档)和 `v7_impl/` 目录(13 篇实现规范)是文档,不是代码** —— 在本手册不展开,见 `README.md` 引用。
4. **`harness-main` / `hermes-agent-main` / `flue-main` / `quant_fund` / `v1~v7_impl` 等目录是历史快照或子项目**,不是当前 v7 的一部分;**不要改它们**。
5. **`docs/operations/` 是空的,目前的运维文档就在本 learn_book**。
