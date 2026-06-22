# v7 部署与运维

> v7 部署架构、Kubernetes 清单、运维 Runbook。

---

## 一、部署架构

```
                     ┌──────────────────┐
                     │    Cloudflare     │  CDN + WAF + DDoS
                     └────────┬─────────┘
                              │
                     ┌────────▼─────────┐
                     │   Nginx Ingress   │  TLS termination
                     └────────┬─────────┘
                              │
            ┌─────────────────┼─────────────────┐
            │                 │                 │
   ┌────────▼──────┐  ┌───────▼──────┐  ┌───────▼──────┐
   │ v7 Instance 1 │  │ v7 Instance 2 │  │ v7 Instance 3 │
   └────────┬──────┘  └───────┬──────┘  └───────┬──────┘
            │                 │                 │
            └─────────────────┼─────────────────┘
                              │
        ┌────────────┬────────┼────────┬────────────┐
        │            │        │        │            │
   ┌────▼────┐  ┌────▼────┐  ┌▼──────┐  ┌─▼─────┐  ┌──▼────┐
   │PostgreSQL│  │  Redis  │  │Qdrant│  │Neo4j │  │S3/MinIO│
   └─────────┘  └─────────┘  └──────┘  └──────┘  └───────┘
   (state)     (cache)      (vectors) (graph) (artifacts)
```

---

## 二、Docker 镜像

### 2.1 主 Dockerfile

```dockerfile
# docker/Dockerfile
FROM python:3.11-slim-bookworm AS builder

# 安装构建依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# 安装 uv
RUN pip install uv

WORKDIR /build
COPY . .

# 同步依赖到虚拟环境
RUN uv sync --frozen --no-dev

# ===== Runtime Stage =====
FROM python:3.11-slim-bookworm AS runtime

# 安装运行时依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    docker.io \
    && rm -rf /var/lib/apt/lists/*

# 创建非 root 用户
RUN useradd -m -u 1000 -s /bin/bash v7

# 从 builder 复制虚拟环境
COPY --from=builder --chown=v7:v7 /build/.venv /home/v7/.venv

# 复制应用代码
COPY --chown=v7:v7 ./packages /home/v7/packages
COPY --chown=v7:v7 ./scripts /home/v7/scripts
COPY --chown=v7:v7 ./pyproject.toml /home/v7/
COPY --chown=v7:v7 ./uv.lock /home/v7/

USER v7
WORKDIR /home/v7

ENV PATH="/home/v7/.venv/bin:$PATH"
ENV PYTHONPATH="/home/v7/packages"

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8080/health/live || exit 1

ENTRYPOINT ["uv", "run", "v7"]
CMD ["serve"]
```

### 2.2 docker-compose.yml

```yaml
# docker/docker-compose.yml
version: '3.9'

services:
  v7:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    image: v7:7.0.0
    container_name: v7
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      V7_MODEL_PRIMARY: anthropic/claude-sonnet-4-6
      V7_DATABASE_URL: postgresql://v7:v7@postgres:5432/v7
      V7_REDIS_URL: redis://redis:6379
      V7_QDRANT_URL: http://qdrant:6333
      V7_OTEL_ENDPOINT: http://otel-collector:4317
    depends_on:
      postgres: { condition: service_healthy }
      redis: { condition: service_healthy }
      qdrant: { condition: service_healthy }
    volumes:
      - v7-data:/home/v7/.local/share/v7
    networks: [v7-net]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health/live"]
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 30s

  postgres:
    image: postgres:16-alpine
    container_name: v7-postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: v7
      POSTGRES_USER: v7
      POSTGRES_PASSWORD: v7
      PGDATA: /var/lib/postgresql/data/pgdata
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks: [v7-net]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U v7"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: v7-redis
    restart: unless-stopped
    command: redis-server --appendonly yes
    volumes:
      - redis-data:/data
    networks: [v7-net]
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  qdrant:
    image: qdrant/qdrant:v1.12.0
    container_name: v7-qdrant
    restart: unless-stopped
    volumes:
      - qdrant-data:/qdrant/storage
    networks: [v7-net]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/healthz"]
      interval: 10s
      timeout: 5s
      retries: 5

  otel-collector:
    image: otel/opentelemetry-collector-contrib:0.114.0
    container_name: v7-otel
    restart: unless-stopped
    command: ["--config=/etc/otelcol/config.yaml"]
    volumes:
      - ./otel-collector.yaml:/etc/otelcol/config.yaml
    networks: [v7-net]

  prometheus:
    image: prom/prometheus:v2.55.0
    container_name: v7-prometheus
    restart: unless-stopped
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
    ports:
      - "9090:9090"
    networks: [v7-net]

  grafana:
    image: grafana/grafana:11.3.0
    container_name: v7-grafana
    restart: unless-stopped
    volumes:
      - grafana-data:/var/lib/grafana
    ports:
      - "3000:3000"
    networks: [v7-net]

volumes:
  v7-data:
  postgres-data:
  redis-data:
  qdrant-data:
  prometheus-data:
  grafana-data:

networks:
  v7-net:
    driver: bridge
```

---

## 三、Kubernetes 部署

### 3.1 Namespace

```yaml
# k8s/base/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: v7-prod
  labels:
    app: v7
    environment: prod
```

### 3.2 Deployment

```yaml
# k8s/base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: v7
  namespace: v7-prod
  labels:
    app: v7
spec:
  replicas: 3
  selector:
    matchLabels:
      app: v7
  template:
    metadata:
      labels:
        app: v7
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "9090"
    spec:
      serviceAccountName: v7
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
        - name: v7
          image: ghcr.io/v7-org/v7:7.0.0
          imagePullPolicy: IfNotPresent
          
          ports:
            - name: http
              containerPort: 8080
            - name: metrics
              containerPort: 9090
              
          env:
            - name: V7_LOG_LEVEL
              value: INFO
            - name: V7_MODEL_PRIMARY
              valueFrom:
                secretKeyRef:
                  name: v7-secrets
                  key: model-primary
            - name: ANTHROPIC_API_KEY
              valueFrom:
                secretKeyRef:
                  name: v7-secrets
                  key: anthropic-api-key
            - name: V7_DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: v7-secrets
                  key: database-url
            - name: V7_REDIS_URL
              valueFrom:
                secretKeyRef:
                  name: v7-secrets
                  key: redis-url
            - name: V7_OTEL_ENDPOINT
              value: http://otel-collector:4317
              
          resources:
            requests:
              cpu: "1"
              memory: "2Gi"
            limits:
              cpu: "4"
              memory: "8Gi"
              
          livenessProbe:
            httpGet:
              path: /health/live
              port: 8080
            initialDelaySeconds: 30
            periodSeconds: 10
            timeoutSeconds: 5
            failureThreshold: 3
            
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8080
            initialDelaySeconds: 10
            periodSeconds: 5
            timeoutSeconds: 3
            failureThreshold: 2
            
          volumeMounts:
            - name: data
              mountPath: /home/v7/.local/share/v7
              
      volumes:
        - name: data
          emptyDir: {}
          
      imagePullSecrets:
        - name: ghcr-pull
```

### 3.3 Service

```yaml
# k8s/base/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: v7
  namespace: v7-prod
  labels:
    app: v7
spec:
  type: ClusterIP
  ports:
    - name: http
      port: 8080
      targetPort: 8080
    - name: metrics
      port: 9090
      targetPort: 9090
  selector:
    app: v7
```

### 3.4 HPA

```yaml
# k8s/base/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: v7
  namespace: v7-prod
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: v7
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
        - type: Percent
          value: 100
          periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Percent
          value: 50
          periodSeconds: 60
```

### 3.5 Ingress

```yaml
# k8s/base/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: v7
  namespace: v7-prod
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - api.v7.example.com
      secretName: v7-tls
  rules:
    - host: api.v7.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: v7
                port:
                  number: 8080
```

### 3.6 ConfigMap

```yaml
# k8s/base/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: v7-config
  namespace: v7-prod
data:
  V7_LOG_LEVEL: "INFO"
  V7_MODEL_FALLBACK: "anthropic/claude-haiku-4-5"
  V7_COST_BUDGET_PER_SESSION_USD: "10.0"
  V7_CACHE_HIT_RATE_TARGET: "0.9"
  V7_OTEL_ENABLED: "true"
  V7_OTEL_EXPORTER: "otlp"
  V7_OTEL_ENDPOINT: "http://otel-collector:4317"
```

### 3.7 Secret

```yaml
# k8s/base/secret.yaml (示例,实际应使用 sealed-secrets 或 external-secrets)
apiVersion: v1
kind: Secret
metadata:
  name: v7-secrets
  namespace: v7-prod
type: Opaque
stringData:
  anthropic-api-key: "REPLACE_ME"
  openai-api-key: "REPLACE_ME"
  database-url: "postgresql://v7:PASSWORD@postgres:5432/v7"
  redis-url: "redis://redis:6379"
  voyage-api-key: "REPLACE_ME"
```

---

## 四、环境配置(Overlay)

### 4.1 Kustomize

```yaml
# k8s/overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: v7-prod

resources:
  - ../../base

images:
  - name: v7
    newName: ghcr.io/v7-org/v7
    newTag: "7.0.0"

replicas:
  - name: v7
    count: 5

patches:
  - target:
      group: apps
      version: v1
      kind: Deployment
      name: v7
    patch: |-
      - op: replace
        path: /spec/template/spec/containers/0/resources/limits
        value:
          memory: 16Gi
          cpu: "8"
```

---

## 五、依赖服务部署

### 5.1 PostgreSQL (Helm Chart)

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install v7-postgres bitnami/postgresql \
  --namespace v7-prod \
  --set auth.username=v7 \
  --set auth.password=$POSTGRES_PASSWORD \
  --set auth.database=v7 \
  --set primary.persistence.size=100Gi \
  --set primary.resources.requests.cpu=2 \
  --set primary.resources.limits.cpu=4 \
  --set primary.resources.requests.memory=8Gi \
  --set primary.resources.limits.memory=16Gi
```

### 5.2 Redis

```bash
helm install v7-redis bitnami/redis \
  --namespace v7-prod \
  --set auth.password=$REDIS_PASSWORD \
  --set master.persistence.size=20Gi
```

### 5.3 Qdrant

```bash
helm install v7-qdrant qdrant/qdrant \
  --namespace v7-prod \
  --set resources.requests.cpu=2 \
  --set resources.limits.cpu=4 \
  --set resources.requests.memory=4Gi \
  --set persistence.size=100Gi
```

---

## 六、部署命令

### 6.1 完整流程

```bash
# 1. 构建镜像
docker build -t v7:7.0.0 -f docker/Dockerfile .

# 2. 推送到 GHCR
docker push ghcr.io/v7-org/v7:7.0.0

# 3. 部署依赖
helm install v7-postgres bitnami/postgresql -n v7-prod
helm install v7-redis bitnami/redis -n v7-prod
helm install v7-qdrant qdrant/qdrant -n v7-prod

# 4. 应用 migration
kubectl exec -n v7-prod deploy/v7 -- uv run alembic upgrade head

# 5. 部署 v7
kubectl apply -k k8s/overlays/prod

# 6. 验证
kubectl get pods -n v7-prod
kubectl logs -n v7-prod -l app=v7 --tail=100
```

### 6.2 单机开发部署

```bash
# 仅用于开发
docker compose -f docker/docker-compose.yml up -d

# 验证
curl http://localhost:8080/health/ready
```

---

## 七、运维 Runbook

### 7.1 故障场景

#### 场景 1: 高错误率

```bash
# 1. 检查 pod 状态
kubectl get pods -n v7-prod

# 2. 查看日志
kubectl logs -n v7-prod -l app=v7 --tail=200

# 3. 检查 metrics
curl http://v7-prometheus:9090/api/v1/query?query=rate(v7_errors_total[5m])

# 4. 如需回滚
kubectl rollout undo deployment/v7 -n v7-prod
```

#### 场景 2: 数据库连接失败

```bash
# 1. 检查 Postgres
kubectl exec -n v7-prod deploy/v7-postgres -- pg_isready

# 2. 检查连接池
kubectl exec -n v7-prod deploy/v7 -- uv run python -c "
from v7_infra import PostgresPersistence
import asyncio
async def main():
    p = PostgresPersistence('postgresql://...')
    print(await p.health_check())
asyncio.run(main())
"

# 3. 重启 v7 pods
kubectl rollout restart deployment/v7 -n v7-prod
```

#### 场景 3: 内存泄漏

```bash
# 1. 查看内存
kubectl top pods -n v7-prod

# 2. 获取 heap dump
kubectl exec -n v7-prod deploy/v7 -- uv run python -c "
import tracemalloc
tracemalloc.start()
# ... operation
current, peak = tracemalloc.get_traced_memory()
print(f'Current: {current / 1024 / 1024:.2f} MB')
print(f'Peak: {peak / 1024 / 1024:.2f} MB')
"

# 3. 重启 pod(短期缓解)
kubectl delete pod -n v7-prod -l app=v7
```

### 7.2 备份与恢复

```bash
# 备份 PostgreSQL
kubectl exec -n v7-prod deploy/v7-postgres -- \
    pg_dump -U v7 v7 | \
    gzip > backup-$(date +%Y%m%d).sql.gz

# 恢复
gunzip < backup-20260623.sql.gz | \
    kubectl exec -i -n v7-prod deploy/v7-postgres -- \
    psql -U v7 v7

# 备份 Qdrant
kubectl exec -n v7-prod deploy/v7-qdrant -- \
    curl -X POST http://localhost:6333/snapshots
```

### 7.3 扩容

```bash
# 手动扩容
kubectl scale deployment/v7 -n v7-prod --replicas=10

# 或修改 HPA 上限
kubectl edit hpa v7 -n v7-prod
```

---

## 八、容量规划

### 8.1 单实例容量

| 资源 | 单实例上限 | 备注 |
|------|-----------|------|
| Concurrent sessions | 100 | 受 GIL/IO 限制 |
| Operations/sec | 50 | 受 LLM API 限制 |
| Beliefs in memory | 1M | 受 RAM 限制(8GB) |
| Compaction rate | 1/minute | 避免过频 |
| Multi-agent consensus | 5 agents | 受 consensus 延迟 |

### 8.2 扩展公式

```
3 实例 = 300 concurrent sessions, 150 ops/sec
5 实例 = 500 concurrent sessions, 250 ops/sec
10 实例 = 1000 concurrent sessions, 500 ops/sec
```

### 8.3 数据库容量

| 表 | 行数/月 | 保留期 |
|----|--------|--------|
| beliefs | ~10M | 永久(归档到 cold storage) |
| observations | ~100M | 90 天 |
| actions | ~50M | 30 天 |
| tool_calls | ~100M | 30 天 |
| messages | ~200M | 7 天 |

---

## 九、灾难恢复

| 指标 | 目标 |
|------|------|
| RPO(数据丢失) | ≤ 1 小时 |
| RTO(恢复时间) | ≤ 4 小时 |

### 9.1 异地备份

```yaml
# k8s/production/cron-pg-backup.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: v7-postgres-backup
spec:
  schedule: "0 */1 * * *"  # 每小时
  jobTemplate:
    spec:
      template:
        spec:
          containers:
            - name: backup
              image: postgres:16-alpine
              command:
                - /bin/sh
                - -c
                - pg_dump -U v7 v7 | gzip | aws s3 cp - s3://v7-backups/postgres/$(date +%Y%m%d%H).sql.gz
              env:
                - name: PGPASSWORD
                  valueFrom:
                    secretKeyRef:
                      name: v7-secrets
                      key: postgres-password
                - name: AWS_ACCESS_KEY_ID
                  valueFrom:
                    secretKeyRef:
                      name: aws-credentials
                      key: access-key
                - name: AWS_SECRET_ACCESS_KEY
                  valueFrom:
                    secretKeyRef:
                      name: aws-credentials
                      key: secret-key
          restartPolicy: OnFailure
```

---

## 十、性能调优

### 10.1 LLM 调用优化

```yaml
# .v7/settings.yaml
model:
  primary: anthropic/claude-sonnet-4-6
  fallback: anthropic/claude-haiku-4-5
  cache:
    enabled: true
    ttl: 300
  batching:
    enabled: true
    max_batch_size: 10
    max_wait_ms: 100
  routing:
    simple_task: claude-haiku-4-5  # 便宜
    complex_task: claude-sonnet-4-6  # 强
```

### 10.2 Memory 优化

```yaml
memory:
  l0_conversation:
    max_messages: 1000
  l1_session:
    max_beliefs: 10000
  l2_project:
    storage: postgres
  cache:
    layer_l0: lru(1024)
    layer_l1: redis
```

### 10.3 Database 优化

```sql
-- 索引优化
CREATE INDEX CONCURRENTLY idx_beliefs_user_id ON beliefs(user_id);
CREATE INDEX CONCURRENTLY idx_beliefs_confidence ON beliefs(confidence DESC);
CREATE INDEX CONCURRENTLY idx_observations_session_id ON observations(session_id, timestamp DESC);
CREATE INDEX CONCURRENTLY idx_actions_goal_id ON actions(goal_id);

-- 分区
CREATE TABLE observations_2026_06 PARTITION OF observations
    FOR VALUES FROM ('2026-06-01') TO ('2026-07-01');
```

---

> **下一步**: [10_SECURITY.md](./10_SECURITY.md)