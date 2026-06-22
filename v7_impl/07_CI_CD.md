# v7 CI/CD 流水线

> v7 持续集成、持续部署完整流水线。

---

## 一、CI/CD 工具链

| 阶段 | 工具 |
|------|------|
| **代码托管** | GitHub |
| **CI** | GitHub Actions |
| **CD** | GitHub Actions + ArgoCD |
| **包管理** | uv(Astral) |
| **Linting** | Ruff(Astral) |
| **Type Check** | Mypy strict |
| **测试** | pytest + pytest-asyncio + hypothesis |
| **覆盖率** | coverage.py + Codecov |
| **安全扫描** | pip-audit + bandit + Trivy |
| **SBOM** | Syft |
| **构建** | Docker Buildx |
| **镜像注册** | GitHub Container Registry |
| **部署** | Kubernetes + Helm |
| **Release** | semantic-release |
| **文档** | MkDocs + mkdocstrings |
| **变更日志** | git-cliff |

---

## 二、GitHub Actions Workflows

### 2.1 主 CI (ci.yml)

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

env:
  PYTHON_VERSION: "3.11"

jobs:
  lint:
    name: Lint & Type Check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - uses: astral-sh/setup-uv@v1
        with:
          version: "latest"
      
      - name: Install dependencies
        run: uv sync --all-extras --dev
      
      - name: Ruff check
        run: uv run ruff check .
      
      - name: Ruff format check
        run: uv run ruff format --check .
      
      - name: Mypy strict
        run: uv run mypy packages/ --strict --ignore-missing-imports
      
      - name: Bandit security scan
        run: uv run bandit -r packages/ -f json -o bandit-report.json
  
  unit-tests:
    name: Unit Tests (95% coverage)
    runs-on: ubuntu-latest
    needs: lint
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      
      - uses: astral-sh/setup-uv@v1
      
      - name: Install
        run: uv sync --all-extras --dev
      
      - name: Run unit tests with coverage
        run: |
          uv run pytest tests/unit \
            -m unit \
            --cov=packages \
            --cov-report=xml \
            --cov-fail-under=95 \
            --junitxml=junit-unit.xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: coverage.xml
          flags: unit
          fail_ci_if_error: true
      
      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-results-unit
          path: junit-unit.xml
  
  functional-tests:
    name: Functional Tests (85% coverage)
    runs-on: ubuntu-latest
    needs: unit-tests
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: v7_test
          POSTGRES_PASSWORD: test
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
      qdrant:
        image: qdrant/qdrant:v1.12.0
        ports: ["6333:6333"]
    
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v1
      
      - run: uv sync --all-extras --dev
      
      - name: Wait for services
        run: |
          until pg_isready -h localhost -p 5432
          do sleep 2; done
      
      - name: Run functional tests
        run: |
          uv run pytest tests/functional \
            -m functional \
            --cov=packages \
            --cov-append \
            --cov-report=xml \
            --cov-fail-under=85 \
            --junitxml=junit-functional.xml
      
      - uses: codecov/codecov-action@v4
        with:
          file: coverage.xml
          flags: functional
  
  e2e-tests:
    name: E2E Tests
    runs-on: ubuntu-latest
    needs: functional-tests
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v1
      - run: uv sync --all-extras --dev
      
      - name: Build test image
        run: docker build -t v7:test -f docker/Dockerfile .
      
      - name: Run E2E tests
        run: |
          docker run -d --name v7-test -p 8765:8765 v7:test
          sleep 10
          uv run pytest tests/e2e -m e2e
  
  security:
    name: Security Scan
    runs-on: ubuntu-latest
    needs: unit-tests
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v1
      - run: uv sync --all-extras --dev
      
      - name: pip-audit
        run: uv run pip-audit
      
      - name: Trivy scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'
      
      - name: Upload Trivy results
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: trivy-results.sarif
```

### 2.2 Release (release.yml)

```yaml
# .github/workflows/release.yml
name: Release

on:
  push:
    branches: [main]

jobs:
  release:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      id-token: write
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Semantic Release
        uses: cycjimmy/semantic-release-action@v4
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        with:
          semantic_version: 22.0.12
          
      - name: Build and push Docker image
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: |
            ghcr.io/v7-org/v7:${{ steps.semantic-release.outputs.new_version }}
            ghcr.io/v7-org/v7:latest
      
      - name: Generate SBOM
        uses: anchore/sbom-action@v0
        with:
          artifact-name: v7-sbom
        
      - name: Sign image
        uses: sigstore/cosign-installer@v3
      
      - name: Sign with cosign
        run: |
          cosign sign --yes ghcr.io/v7-org/v7@${{ steps.build-and-push.outputs.digest }}
```

### 2.3 Docs (docs.yml)

```yaml
# .github/workflows/docs.yml
name: Docs

on:
  push:
    branches: [main]
    paths:
      - "docs/**"
      - "packages/**/README.md"

jobs:
  build-docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v1
      - run: uv sync --all-extras --dev
      
      - name: Build docs
        run: uv run mkdocs build --strict
      
      - name: Deploy to GitHub Pages
        uses: peaceiris/actions-gh-pages@v3
        with:
          github_token: ${{ secrets.GITHUB_TOKEN }}
          publish_dir: ./site
```

---

## 三、Pre-commit Hooks(本地)

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format
        
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.14.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, types-all]
        args: [--strict, --ignore-missing-imports]
        
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-toml
      - id: check-added-large-files
        args: [--maxkb=1000]
      - id: detect-private-key
      
  - repo: local
    hooks:
      - id: pytest-fast
        name: pytest-fast
        entry: uv run pytest tests/unit -m unit --no-cov -x
        language: system
        pass_filenames: false
        types: [python]
```

---

## 四、容器化 CI

### 4.1 Dockerfile.test

```dockerfile
# docker/Dockerfile.test
FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

WORKDIR /app

COPY . .

RUN uv sync --all-extras --dev

CMD ["uv", "run", "pytest", "tests/", "-v"]
```

### 4.2 docker-compose.test.yml

```yaml
# docker/docker-compose.test.yml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: v7_test
      POSTGRES_PASSWORD: test
    ports: ["5432:5432"]
    
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    
  qdrant:
    image: qdrant/qdrant:v1.12.0
    ports: ["6333:6333"]
    
  neo4j:
    image: neo4j:5.27
    environment:
      NEO4J_AUTH: neo4j/test
    ports: ["7474:7474", "7687:7687"]
    
  v7-test:
    build:
      context: ..
      dockerfile: docker/Dockerfile.test
    depends_on: [postgres, redis, qdrant, neo4j]
    environment:
      DATABASE_URL: postgresql://postgres:test@postgres:5432/v7_test
      REDIS_URL: redis://redis:6379
      QDRANT_URL: http://qdrant:6333
      NEO4J_URL: bolt://neo4j:7687
    command: uv run pytest tests/ -v
```

---

## 五、CD 流水线

### 5.1 环境层级

| 环境 | 触发 | 验证 | 部署到 |
|------|------|------|--------|
| **dev** | push to develop | Unit + Functional | K8s dev namespace |
| **staging** | PR labeled `staging` | Unit + Functional + E2E | K8s staging |
| **prod** | tag `v*.*.*` | 全套 + 手动审批 | K8s prod |

### 5.2 GitOps(ArgoCD)

```yaml
# argocd/v7-app.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: v7
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/v7-org/v7
    targetRevision: HEAD
    path: k8s/overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: v7-prod
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

### 5.3 Helm Chart

```yaml
# helm/v7/values.yaml
image:
  repository: ghcr.io/v7-org/v7
  tag: "7.0.0"
  pullPolicy: IfNotPresent

replicaCount: 3

resources:
  requests:
    cpu: 1
    memory: 2Gi
  limits:
    cpu: 4
    memory: 8Gi

env:
  V7_MODEL_PRIMARY: anthropic/claude-sonnet-4-6
  V7_PERSISTENCE_BACKEND: postgres
  V7_DATABASE_URL: postgresql://...
  V7_OTEL_ENDPOINT: http://otel-collector:4317

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: api.v7.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: v7-tls
      hosts:
        - api.v7.example.com

resources:
  limits:
    cpu: 4
    memory: 8Gi
```

---

## 六、发布流程

### 6.1 semantic-release 配置

```json
// .releaserc.json
{
  "branches": ["main"],
  "plugins": [
    "@semantic-release/commit-analyzer",
    "@semantic-release/release-notes-generator",
    "@semantic-release/changelog",
    "@semantic-release/git"
  ]
}
```

### 6.2 Conventional Commits 触发版本

```
fix: → PATCH (0.0.x)
feat: → MINOR (0.x.0)
BREAKING CHANGE: → MAJOR (x.0.0)
```

### 6.3 发布步骤

```
1. 合并 PR to main
2. CI 跑完整测试
3. semantic-release 分析 commits
4. 自动 bump version
5. 生成 CHANGELOG
6. Build Docker image
7. Push to GHCR
8. Create GitHub Release
9. Update docs site
10. Notify Slack
```

---

## 七、监控告警集成

详见 [08_OBSERVABILITY.md](./08_OBSERVABILITY.md)。

CI/CD 触发:
- 部署后 5 分钟 → 检查 health check
- 部署后 30 分钟 → 检查 metrics
- 失败 → 自动 rollback

---

## 八、Database Migration

### 8.1 Alembic

```python
# alembic/env.py
import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

from v7_core import Base  # v7 全部 ORM models

config = context.config

# 异步 migration
async def run_migrations_online():
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
```

### 8.2 Migration 生成

```bash
# 生成 migration
uv run alembic revision --autogenerate -m "add belief table"

# 应用 migration
uv run alembic upgrade head

# 回滚
uv run alembic downgrade -1
```

### 8.3 CI/CD 集成

```yaml
# 在部署前自动应用 migration
- name: Apply migrations
  run: |
    uv run alembic upgrade head
    # 然后部署新版本
```

---

## 九、回滚策略

### 9.1 触发条件

- Health check 失败
- 错误率 > 5%
- 关键 metric 异常

### 9.2 自动回滚

```yaml
# k8s/overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
patchesStrategicMerge:
  - rollback-patch.yaml
```

### 9.3 手动回滚

```bash
# 回滚到上一个版本
git tag
# 选择上一个 tag
helm upgrade v7 helm/v7 --set image.tag=v6.9.0
```

---

## 十、Slack 通知

```yaml
# .github/workflows/notify.yml
- name: Notify Slack on failure
  if: failure()
  uses: slackapi/slack-github-action@v1
  with:
    payload: |
      {
        "text": "❌ v7 CI failed on ${{ github.ref }}: ${{ github.run_id }}"
      }
  env:
    SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK }}
```

---

> **下一步**: [08_OBSERVABILITY.md](./08_OBSERVABILITY.md)