# 14 · Argo Workflows

> 路径:`ops/argo-workflows/`
> 3 类资源:WorkflowTemplate / CronWorkflow / Sensor

---

## 目录

```
ops/argo-workflows/
├── workflowtemplates/
│   └── v7-run-goal.yaml       # 通用模板:跑一个 Goal
├── cronworkflows/
│   └── v7-nightly-benchmark.yaml   # 每天凌晨跑性能基线
└── sensor/
    └── v7-events.yaml         # 响应外部事件触发 workflow
```

## WorkflowTemplate:跑一个 Goal

`v7-run-goal.yaml` 是一个 Argo WorkflowTemplate,接受参数:

| 参数 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `goal` | string | 必填 | Goal 描述 |
| `model` | string | `anthropic/claude-sonnet-4-6` | LLM 模型 |
| `budget` | number | `1.0` | USD 成本上限 |
| `timeout` | string | `30m` | Workflow 整体超时 |

执行流程:

1. 起一个 v7 Pod(用 Helm chart 同样的镜像 + 资源)
2. `python -m v7_cli run --goal "$goal" --model "$model" --budget $budget`
3. 退出码 0 → 成功
4. 收集日志 + Prometheus 指标(通过 sidecar 或 artifact)

## CronWorkflow:夜间跑基线

`v7-nightly-benchmark.yaml`:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: CronWorkflow
metadata:
  name: v7-nightly-benchmark
  namespace: argo
spec:
  schedule: "0 2 * * *"     # 每天 UTC 02:00
  timezone: "UTC"
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 600
  workflowSpec:
    workflowTemplateRef:
      name: v7-benchmark
    arguments:
      parameters:
        - name: suite
          value: "full"
```

跑什么:从 `v7-benchmarks` 包跑 50 个 Goal 任务,记录 throughput / P99 / cost,推到 Prometheus + 写 S3 artifact。

**为什么 nightly?** 跑全量会消耗几十美元 LLM 成本,不能白天用户高峰时跑。

## Sensor:响应外部事件

`v7-events.yaml` 用 Argo Events 监听:

- Webhook(GitHub PR 合并 → 跑回归测试)
- Kafka 消息(用户上传新文档 → 跑 Goal 处理)
- Cron(已经在 CronWorkflow 里)
- NATS / SQS(异步)

例:监听 GitHub push event,触发回归:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Sensor
metadata:
  name: v7-on-push
spec:
  dependencies:
    - name: github-push
      eventSourceName: github
      filters:
        data:
          - type: prefix
            value: '{"ref":"refs/heads/main"}'
  triggers:
    - template:
        name: run-regression
        k8s:
          group: argoproj.io
          version: v1alpha1
          resource: workflow
          operation: submit
          parameters:
            - src:
                dependencyName: github-push
                dataKey: body.repository.full_name
              dest: spec.arguments.parameters.0.value
```

## 部署

Argo Workflows + Events 不在 `ops/kustomize/overlays/` 里(它们通常由集群管理员单独装),走自己的 namespace `argo`:

```bash
# 1. 装 argo(集群管理员做)
kubectl create namespace argo
kubectl apply -n argo -f https://raw.githubusercontent.com/argoproj/argo-workflows/v3.5/manifests/install.yaml

# 2. 应用 v7 的资源
kubectl apply -n argo -f ops/argo-workflows/workflowtemplates/
kubectl apply -n argo -f ops/argo-workflows/cronworkflows/
kubectl apply -n argo -f ops/argo-workflows/sensor/

# 3. 装 argo-cli
brew install argo

# 4. 触发一次
argo submit -n argo --from workflowtemplate/v7-run-goal \
  -p goal="写一个 README" -p budget=1.0

# 5. 看历史
argo list -n argo
argo logs -n argo @latest
```

## 加一个新 WorkflowTemplate

1. `ops/argo-workflows/workflowtemplates/<name>.yaml`
2. 起一个 Pod 跑 v7(用 helm chart 的镜像)
3. 写 Argo YAML 串多个 step
4. 提交 PR,运维 apply

例:加一个"批量跑 Goal 数组"的模板:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: WorkflowTemplate
metadata:
  name: v7-batch-goals
spec:
  entrypoint: run-batch
  arguments:
    parameters:
      - name: goals-json
        value: '["goal1","goal2","goal3"]'
  templates:
    - name: run-batch
      steps:
        - - name: each-goal
            template: run-goal
            arguments:
              parameters:
                - name: goal
                  value: "{{item}}"
            withParam: "{{workflow.parameters.goals-json}}"
    - name: run-goal
      inputs:
        parameters:
          - name: goal
      container:
        image: ghcr.io/v7-org/v7:7.0.0
        command: [python, -m, v7_cli]
        args: ["run", "--goal", "{{inputs.parameters.goal}}"]
        resources:
          requests: { cpu: 500m, memory: 1Gi }
```

## 与 Helm/Kustomize 的边界

- Helm / Kustomize 管**主服务的 Deployment**(长期运行)
- Argo 管**短任务**(运行后退出,适合 LLM 调用、批处理、定时跑)

不要把 Argo 当 Kubernetes CronJob 用,Argo 的优势是 DAG、参数化、artifacts、可视化。
