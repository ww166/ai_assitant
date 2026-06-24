# 12 · Kustomize 多区域

> 路径:`ops/kustomize/`
> Base + 3 个 region overlay:`us-east-1` / `eu-west-1` / `ap-southeast-1`

---

## 目录

```
ops/kustomize/
├── base/
│   └── kustomization.yaml       # 引 Helm chart 渲染后的 manifest
└── overlays/
    ├── us-east-1/kustomization.yaml
    ├── eu-west-1/kustomization.yaml
    └── ap-southeast-1/kustomization.yaml
```

## Base 是什么

`base/kustomization.yaml` 的作用是"聚合"——它引用 `../../helm/v7/templates/` 渲染出来的 manifest,加上 raw 资源(目前主要是 Prometheus / Grafana / ServiceMonitor / 等 ops/ 下的所有 YAML)。

简化结构(实际 base/kustomization.yaml):

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: v7

resources:
  # 来自 helm template 渲染
  - ../../helm/v7/rendered/deployment.yaml
  - ../../helm/v7/rendered/service.yaml
  # 来自 ops/
  - ../../prometheus/servicemonitor.yaml
  - ../../grafana/dashboards
  - ../../otel-collector
  # ...
```

> 如果你不想走 base,可以直接 `kustomize build overlays/us-east-1`。

## 一个 overlay 的完整例子

`ops/kustomize/overlays/us-east-1/kustomization.yaml`:

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: v7-prod-us

resources:
  - ../../base

patches:
  - patch: |
      - op: replace
        path: /spec/template/spec/containers/0/env/-
        value:
          name: V7_REGION
          value: us-east-1
      - op: replace
        path: /spec/template/spec/containers/0/env/-
        value:
          name: V7_CLUSTER_NAME
          value: v7-prod-us-east-1
    target:
      kind: Deployment
      name: v7
  - patch: |
      - op: replace
        path: /spec/replicas
        value: 5
    target:
      kind: Deployment
      name: v7

images:
  - name: ghcr.io/v7-org/v7
    newName: ghcr.io/v7-org/v7
    newTag: "7.0.0-us-east-1"
```

## 3 个 region 怎么差异化

| 维度 | us-east-1 | eu-west-1 | ap-southeast-1 |
|---|---|---|---|
| namespace | v7-prod-us | v7-prod-eu | v7-prod-ap |
| replicas | 5 | 3 | 3 |
| V7_REGION | us-east-1 | eu-west-1 | ap-southeast-1 |
| 镜像 tag | 7.0.0-us-east-1 | 7.0.0-eu-west-1 | 7.0.0-ap-southeast-1 |
| StorageClass | gp3 | gp3 | premium-rwo |

> 实际生产里,镜像 tag 通常统一,差异化用 `imagePullPolicy` + 区域镜像缓存。`us-east-1-*` 这种带后缀的 tag 是为了**金丝雀**或**区域独占构建**。

## 部署命令

```bash
# 1. 干跑
kustomize build ops/kustomize/overlays/us-east-1 | less

# 2. 应用
kustomize build ops/kustomize/overlays/us-east-1 | kubectl apply -f -

# 3. 一键多区域(用 scripts/deploy_multiregion.sh)
bash scripts/deploy_multiregion.sh us-east-1
bash scripts/deploy_multiregion.sh all
```

`scripts/deploy_multiregion.sh` 第 51-92 行 `deploy_region()` 函数:
- 切换 kubectl context
- build overlay
- `kubectl apply`
- 等 rollout
- 健康检查 `curl $ENDPOINT/health/live`

## 验证

```bash
# 资源是不是真的在目标 region
kubectl -n v7-prod-us get deploy,svc,cm,hpa,pdb,networkpolicy

# Pod 状态
kubectl -n v7-prod-us get pods -l app.kubernetes.io/name=v7

# 镜像版本对不对
kubectl -n v7-prod-us get deploy v7 -o jsonpath='{.spec.template.spec.containers[0].image}'

# 滚回去
kustomize build ops/kustomize/overlays/us-east-1 | kubectl delete -f -
```

## 跨区域一致性的 3 个保障

1. **同一份 Chart + 同一份 values**——region 差异只在 overlay
2. **同一份 base**——所有共享资源(Servicemonitor / dashboards / secrets)只声明一次
3. **同一份 image**(默认情况)——区域差异不会带来代码 bug

## 常见 overlay 模式

### 加一个 region

```bash
cp -r ops/kustomize/overlays/us-east-1 ops/kustomize/overlays/me-west-1
# 改 namespace / V7_REGION / V7_CLUSTER_NAME / replicas
# 改 scripts/deploy_multiregion.sh 第 8 行的 REGIONS 数组
```

### 加一个 Secret(每个 region 不同)

放在 overlay 的 `kustomization.yaml`:

```yaml
secretGenerator:
  - name: v7-region-secret
    literals:
      - key=region-code
        value=us-east-1
```

### 临时调试:加一个 nodeSelector

```yaml
patches:
  - patch: |
      - op: add
        path: /spec/template/spec/nodeSelector
        value:
          workload: v7-canary
    target:
      kind: Deployment
      name: v7
```

### 临时回滚到上一个版本

```bash
kustomize build ops/kustomize/overlays/us-east-1 > current.yaml
# 编辑 current.yaml 把 image tag 改回去
kubectl apply -f current.yaml
```

## "我该用 Helm 还是 Kustomize?"

| 场景 | 推荐 |
|---|---|
| 单 region 单环境 | Helm 一把梭 |
| 多 region | Helm + Kustomize overlay(本仓库的模式) |
| 复杂 canary / blue-green | Kustomize patch 更细 |
| 频繁调 values | Helm `helm upgrade --reuse-values` |
| GitOps(ArgoCD / Flux) | Kustomize 渲染后入仓,更可控 |

本仓库的方案是 **Helm 管 templates + Kustomize 管 region 差异化**,两者职责清晰。
