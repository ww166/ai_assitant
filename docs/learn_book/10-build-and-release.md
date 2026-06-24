# 10 · 构建与发布

> 镜像入口:`docker/Dockerfile`
> 镜像仓库:`ghcr.io/v7-org/v7`
> 版本号:统一 `7.0.0`,Helm `appVersion` 与 git tag 同步

---

## Dockerfile

仓库根的 `docker/Dockerfile` 是单一入口,所有 region / overlay 复用同一个镜像。

```bash
# 构建
make docker-build   # 等价于 docker build -f docker/Dockerfile -t v7:dev .
# 或
docker build -f docker/Dockerfile -t v7:7.0.0 .

# 本地跑
make docker-run     # 等价于 docker run --rm -it -p 8080:8080 v7:dev
```

镜像基于 `python:3.11-slim`,装 uv,以非 root 用户跑,符合 `helm/v7/values.yaml` 的 `podSecurityContext.runAsNonRoot: true` / `runAsUser: 1000`。

## 版本号

所有 10 个包的 `pyproject.toml` 都用 `version = "7.0.0"`,通过 `uv.lock` 锁住。**升级版本 = 改 10 个 pyproject.toml + 1 个 helm/values.yaml + 1 个 helm/Chart.yaml + 1 个 README 徽章**:

```bash
# 1. 改版本号
for p in packages/*/pyproject.toml; do
  sed -i '' 's/version = "7.0.0"/version = "7.0.1"/' "$p"
done

# 2. 改 Helm
sed -i '' 's/tag: "7.0.0"/tag: "7.0.1"/' helm/v7/values.yaml
sed -i '' 's/version: 7.0.0/version: 7.0.1/' helm/v7/Chart.yaml
sed -i '' 's/appVersion: "7.0.0"/appVersion: "7.0.1"/' helm/v7/Chart.yaml

# 3. 同步 lock
uv lock
```

## CHANGELOG

`CHANGELOG.md` 用 [Keep a Changelog](https://keepachangelog.com/) 格式,每版本一段。当前是 7.0.0 GA。

加新版本:

```markdown
## [7.0.1] - 2026-XX-XX

### Fixed
- 修复 v7-services/hooks/executor 的内存泄漏

### Changed
- 升级 fastapi 到 0.116

### Security
- 升级 cryptography 到 44.0.1 (CVE-XXX)
```

## Tag 与发布

```bash
# 打 tag
git tag -a v7.0.1 -m "v7.0.1: fix memory leak + upgrade fastapi"
git push origin v7.0.1

# GitHub Actions 自动:
# 1. 跑 make test
# 2. build & push ghcr.io/v7-org/v7:7.0.1
# 3. helm package helm/v7 → 发布到 GH Pages
```

(本仓库 `.github/` 目录存在但 workflows 暂未列出;实际 CI 由仓库 owner 维护。)

## 多区域镜像 tag 策略

`ops/kustomize/overlays/<region>/kustomization.yaml` 第 26-28 行:

```yaml
images:
  - name: ghcr.io/v7-org/v7
    newName: ghcr.io/v7-org/v7
    newTag: "7.0.0-us-east-1"
```

每个 region 可以用不同的 tag(如 canary 时),正常 release 时与主版本一致即可。

## 发布前 checklist

- [ ] `make test` 全过
- [ ] `make coverage` ≥ 80%
- [ ] `CHANGELOG.md` 更新
- [ ] 10 个 `pyproject.toml` 版本号一致
- [ ] `helm/v7/Chart.yaml` `version` + `appVersion` 一致
- [ ] `helm/v7/values.yaml` `image.tag` 一致
- [ ] `uv lock` 重新生成,无 conflict
- [ ] docker build 通过
- [ ] 至少 1 个 region 干跑(staging)回归
- [ ] git tag 已打
- [ ] GitHub Release notes 已写

## 镜像大小优化

当前 Dockerfile 用 `python:3.11-slim`,基础镜像约 150MB,v7 自身依赖 + 模型 SDK 约 200MB,总镜像 ~350MB。

进一步压缩:

```dockerfile
# 多阶段构建
FROM python:3.11-slim AS builder
RUN pip wheel --no-cache-dir ...

FROM python:3.11-slim
COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/*
```

可以把镜像压到 ~250MB,生产滚动升级时省时间。
