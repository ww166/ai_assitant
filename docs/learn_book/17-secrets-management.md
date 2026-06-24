# 17 · Secret 管理

> 原则:**任何 Secret 都不进 Git、不进 image、不进 ConfigMap**。所有敏感值走 K8s Secret + 外部 Secret Manager。
> 涉及:`helm/v7/values.yaml` llmSecrets 段 + `helm/v7/templates/deployment.yaml` env 段 + `v7-infra/src/v7_infra/secrets/`

---

## 仓库里"指向 Secret 名,不存值"的设计

`helm/v7/values.yaml` 第 116-126 行:

```yaml
llmSecrets:
  anthropicApiKey: "anthropic-api-key"   # Secret 名,key 在 Secret 中
  openaiApiKey: "openai-api-key"
  googleApiKey: "google-api-key"
channelSecrets:
  slackBotToken: "slack-bot-token"
  slackChannelId: "slack-channel-id"
  discordBotToken: "discord-bot-token"
  discordChannelId: "discord-channel-id"
  telegramBotToken: "telegram-bot-token"
```

`deployment.yaml` 第 66-94 行引用:

```yaml
env:
  - name: ANTHROPIC_API_KEY
    valueFrom:
      secretKeyRef:
        name: {{ .Values.llmSecrets.anthropicApiKey }}
        key: api-key
        optional: false
  - name: V7_SLACK_BOT_TOKEN
    valueFrom:
      secretKeyRef:
        name: {{ .Values.channelSecrets.slackBotToken }}
        key: token
        optional: true
```

所以 values 里只有 Secret 的**名字**,真实的 token 存在 K8s Secret 里(由 Vault / AWS Secrets Manager / Sealed Secrets 创建)。

## 创建 Secret

### 方式 A:kubectl 直创建(最简单,适合 dev)

```bash
kubectl create secret generic anthropic-api-key \
  --from-literal=api-key=$ANTHROPIC_API_KEY \
  -n v7-prod-us
```

### 方式 B:Vault + External Secrets Operator(推荐生产)

```bash
# 1. 装 External Secrets Operator
helm install external-secrets external-secrets/external-secrets \
  -n external-secrets --create-namespace

# 2. 配 SecretStore
cat <<EOF | kubectl apply -f -
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: vault-backend
  namespace: v7-prod-us
spec:
  provider:
    vault:
      server: "https://vault.example.com"
      path: "secret"
      version: "v2"
      auth:
        kubernetes:
          mountPath: "kubernetes"
          role: "v7-prod"
EOF

# 3. 配 ExternalSecret
cat <<EOF | kubectl apply -f -
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: anthropic-api-key
  namespace: v7-prod-us
spec:
  refreshInterval: 5m
  secretStoreRef:
    name: vault-backend
    kind: SecretStore
  target:
    name: anthropic-api-key
  data:
    - secretKey: api-key
      remoteRef:
        key: kv/prod/v7/anthropic
        property: api-key
EOF
```

External Secrets Operator 自动从 Vault 拉取并创建 K8s Secret。

### 方式 C:Sealed Secrets(适合 GitOps)

```bash
# 1. 装 controller
helm install sealed-secrets sealed-secrets/sealed-secrets -n kube-system

# 2. 加密
kubeseal --format yaml < secret.yaml > sealed-secret.yaml

# 3. 入仓
git add ops/secrets/sealed-anthropic.yaml
git commit -m "chore(secrets): add sealed anthropic key"
```

`sealed-secret.yaml` 是**加密的**,可以公开入仓,只有集群里的 controller 能解。

## 应用层读 Secret

`v7-infra/src/v7_infra/secrets/manager.py` 提供统一接口:

```python
from v7_infra.secrets import get_secret

api_key = get_secret("anthropic-api-key/api-key")
# 实际取值顺序:
# 1. 环境变量(本地 dev)
# 2. K8s Secret(在 pod 内,挂载到 /var/run/secrets/...)
# 3. Vault(通过 Secret Store CSI Driver)
# 4. 报错
```

3 个后端:

| 后端 | 适用 | 文件 |
|---|---|---|
| EnvVar | 本地 dev / CI | `manager.py::EnvBackend` |
| K8s Secret | 标准 K8s 部署 | `manager.py::K8sBackend` |
| Vault | 企业生产 | `manager.py::VaultBackend` |

## 轮转 Key

```bash
# 1. 在 Vault / Secret Manager 创建新 key
# 2. ExternalSecret 5 分钟内自动同步
# 3. 应用 pod 仍然持有旧 key(直到重启或 envFrom refresh)
# 4. 触发滚动重启
kubectl rollout restart deployment v7 -n v7-prod-us

# 5. 验证新 key 生效
kubectl exec -n v7-prod-us <pod> -- env | grep ANTHROPIC_API_KEY
```

## 紧急撤销

```bash
# 1. 在 Vault 立即吊销旧 key
vault token revoke <old-token-id>

# 2. 创建新 key,触发 ExternalSecret 同步
# 3. 滚动重启
# 4. 旧 key 的"宽限期"由 Vault policy 决定,通常 1h
```

## 常见错误

| 现象 | 排查 |
|---|---|
| pod 起不来,event: `MountVolume.SetUp failed for volume "secret" | 检查 Secret 是否在该 namespace |
| pod 起来了,API 401 | Secret 里的 key 名拼错 |
| ExternalSecret 一直 `SecretSynced=False` | Vault token 过期 / IAM 权限 |
| Sealed Secret 改不了 | 用错 cluster 的 key(每个 cluster 独立) |
| 应用读不到环境变量 | `secretKeyRef.key` 拼错,或 `optional: false` 而 Secret 不存在 |

## 审计

```bash
# 谁在什么时候看了 Secret
kubectl get events -n v7-prod-us --field-selector reason=SecretAccess
# 或在 Vault 启用 audit log
```

## 一个完整的"加新 Secret"流程

1. **dev**:本地 `.env` 加 `MY_NEW_KEY=xxx`(gitignore)
2. **staging**:`kubectl create secret generic my-new-secret --from-literal=key=xxx -n v7-staging`
3. **prod**:Vault + ExternalSecret(见上)
4. **values.yaml** 加 `llmSecrets.myNewKey: "my-new-secret"`
5. **deployment.yaml** 加 `env: - name: MY_NEW_KEY valueFrom: secretKeyRef: ...`
6. **chart 升级** + 滚动重启
7. **验证**:`kubectl exec ... -- env | grep MY_NEW_KEY`
