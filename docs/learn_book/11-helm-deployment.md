# 11 · Helm 部署

> Chart 路径:`helm/v7/`
> 默认 values:`helm/v7/values.yaml`
> Chart 元数据:`helm/v7/Chart.yaml`

---

## Chart 结构

```
helm/v7/
├── Chart.yaml           # apiVersion: v2, name: v7, version: 7.0.0
├── values.yaml          # 默认值(本仓库 checkin,所有可选项)
├── templates/
│   ├── _helpers.tpl     # 通用 label / selector / fullname
│   ├── configmap.yaml   # 从 v7.config 渲染成 settings.json
│   ├── deployment.yaml  # 主 Deployment
│   ├── hpa.yaml         # 自动伸缩
│   ├── service.yaml     # 3 个 named port
│   ├── serviceaccount.yaml
│   ├── secret.yaml      # 外部 Secret 引用占位
│   ├── pvc.yaml         # SQLite / data 卷
│   ├── pdb.yaml         # PodDisruptionBudget
│   ├── networkpolicy.yaml
│   ├── servicemonitor.yaml
│   └── ...              # 12 个模板
└── charts/              # 子 chart 占位
```

## 3 个端口

`values.yaml` 第 39-43 行:

```yaml
service:
  type: ClusterIP
  port: 8080      # HTTP API
  metricsPort: 9090   # Prometheus 抓取
  healthPort: 8081    # 健康探针
```

`templates/service.yaml` 把它们暴露成 3 个 named port,`templates/deployment.yaml` 第 49-57 行对应 3 个 containerPort,Prometheus 注解在第 22-26 行:

```yaml
prometheus.io/scrape: "true"
prometheus.io/port: "9090"
prometheus.io/path: "/metrics"
```

## Secret 引用(无硬编码)

`templates/deployment.yaml` 第 66-94 行,所有敏感值都从 `secretKeyRef` 拿:

```yaml
env:
  - name: ANTHROPIC_API_KEY
    valueFrom:
      secretKeyRef:
        name: {{ .Values.llmSecrets.anthropicApiKey }}   # 默认 "anthropic-api-key"
        key: api-key
```

生产 values 应该覆盖:

```yaml
llmSecrets:
  anthropicApiKey: "v7-prod-anthropic"   # 你的真实 Secret 名
```

## 探针

`values.yaml` 第 63-79 行:

```yaml
livenessProbe:
  httpGet: { path: /health/live, port: http-health }
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  httpGet: { path: /health/ready, port: http-health }
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 2
```

外加一个 `startupProbe`(deployment.yaml 第 112-115 行):

```yaml
startupProbe:
  httpGet: { path: /health/live, port: http-health }
  failureThreshold: 30
  periodSeconds: 5
```

最长容忍 150s 启动,适合冷启动 + 模型下载。

## 资源 & HPA

```yaml
resources:
  limits:    { cpu: "2", memory: "4Gi" }
  requests:  { cpu: "500m", memory: "1Gi" }

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80
```

## PVC & 持久化

`values.yaml` 第 82-87 行:

```yaml
persistence:
  enabled: true
  size: 10Gi
  storageClass: ""     # 留空用集群默认
  accessModes: [ReadWriteOnce]
```

挂载到 `/home/v7/.local/share/v7`(deployment.yaml 第 103-104 行),用于 SQLite + L3/L4 记忆缓存。

## NetworkPolicy

`values.yaml` 第 172-173 行 `networkPolicy.enabled: true`,模板只允许:
- 同一 namespace 内的 pod
- Prometheus namespace 的 scraper
- Ingress controller 的 80/443

## ServiceMonitor

`values.yaml` 第 156-160 行:

```yaml
serviceMonitor:
  enabled: true
  interval: 30s
  scrapeTimeout: 10s
  labels: {}
```

生成的 `ServiceMonitor` 默认 labels,可在生产加 `release: prometheus` 等。

## ConfigMap

`templates/configmap.yaml` 把 `v7.config` 块渲染成 `settings.json`,挂到 `/etc/v7/settings.json`(deployment.yaml 第 95-102 行),应用通过 `V7_CONFIG_PATH` 读。

## 部署命令

```bash
# Lint chart
helm lint helm/v7

# 干跑(看渲染结果)
helm template v7 helm/v7 \
  --namespace v7-prod-us \
  --set image.tag=7.0.0 \
  --set replicaCount=5

# 真实部署
helm upgrade --install v7 helm/v7 \
  --namespace v7-prod-us \
  --create-namespace \
  -f helm/v7/values.yaml \
  -f my-prod-overrides.yaml

# 验证
scripts/validate_helm.py   # 仓库自带 values 校验脚本
```

## 多环境 values

约定:

| 环境 | 文件 |
|---|---|
| dev | `helm/v7/values-dev.yaml` |
| staging | `helm/v7/values-staging.yaml` |
| prod | `helm/v7/values-prod.yaml` |

只放"差量",例如:

```yaml
# values-prod.yaml
replicaCount: 5
autoscaling:
  minReplicas: 5
  maxReplicas: 50

ingress:
  enabled: true
  hosts:
    - host: v7.example.com
```

## 升级

```bash
# 1. 更新镜像 tag
helm upgrade v7 helm/v7 -n v7-prod-us --reuse-values --set image.tag=7.0.1

# 2. 看 rollout
kubectl rollout status deployment/v7 -n v7-prod-us

# 3. 回滚
helm history v7 -n v7-prod-us
helm rollback v7 1 -n v7-prod-us
```

## 卸载

```bash
helm uninstall v7 -n v7-prod-us
# PVC 默认保留,如要清数据:kubectl delete pvc -n v7-prod-us -l app.kubernetes.io/name=v7
```
