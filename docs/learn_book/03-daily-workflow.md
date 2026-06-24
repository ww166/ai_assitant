# 03 · 日常开发循环

> 本章描述你每天要做的事:**改代码 → 改测试 → 跑四件套 → 提 commit**。

---

## 一个典型的开发循环

```bash
# 1. 切到工作分支
git checkout -b feat/v7-new-skill

# 2. 改代码(以加一个新 Skill 为例)
$EDITOR packages/v7-services/src/v7_services/skills/my_new_skill.py

# 3. 改测试
$EDITOR packages/v7-services/tests/unit/test_my_new_skill.py

# 4. 跑测试,只看受影响的包
uv run pytest packages/v7-services/tests/unit -m unit -v

# 5. 跑全套(四件套)确认没影响别的
make test
# 等价于:ruff check + ruff format --check + mypy + pytest + coverage

# 6. 提交
git add -A
git commit -m "feat(services): add my_new_skill with deterministic tests"
# 提交时 pre-commit hook 会自动跑 ruff(见 .pre-commit-config.yaml)
git push origin feat/v7-new-skill
```

## 4 个核心命令的"做完什么就什么"

| 我做完了… | 我跑… | 期望结果 |
|---|---|---|
| 改了一个 Python 文件 | `uv run ruff check .` | 0 error |
| 改了一个 Python 文件 | `uv run ruff format .` | 无 diff |
| 加了一个新类型注解 | `make type-check` | Success: no issues found |
| 改了一个 src 文件 | `uv run pytest packages/<pkg>/tests/unit -k <keyword> -v` | 0 failed |
| 改了一处跨包的接口 | `make test` | "All checks passed ✓" |
| 想看覆盖率 | `make coverage` 然后打开 `htmlcov/index.html` | >= 80% |

## 只跑一个文件 / 一个测试

pytest 的 `-k` 支持表达式:

```bash
# 只跑某个测试文件
uv run pytest packages/v7-shared/tests/unit/test_ids.py -v

# 只跑某个测试函数
uv run pytest packages/v7-shared/tests/unit/test_ids.py::test_id_uniqueness -v

# 只跑名字含 "cache" 的测试
uv run pytest packages/v7-core/tests/unit -k cache -v

# 跳过慢测试
uv run pytest packages/v7-core/tests/unit -m "not slow" -v
```

## 只看失败的细节

默认 `make test` 用的 `--tb=short`,只显示一行 traceback。如果要完整 stack:

```bash
uv run pytest packages/v7-core/tests/unit/test_invariants.py -v --tb=long
```

## 性能基准

`v7-benchmarks` 包用 `pytest-benchmark`,性能基线写在 `packages/v7-benchmarks/` 下,跑法:

```bash
make benchmark
# 等价于 uv run pytest packages/v7-benchmarks -m benchmark --benchmark-only
```

跟历史基线比较:

```bash
uv run pytest packages/v7-benchmarks -m benchmark --benchmark-compare=0001
```

## 提交前的"安全网"

`.pre-commit-config.yaml` 在仓库根目录,注册了 ruff hooks。安装后,每次 `git commit` 时:

```bash
# 一次性安装
uv run pre-commit install

# 手动对所有文件跑一次
uv run pre-commit run --all-files
```

如果 commit 时 hook 失败,改完后重新 `git add` 再 commit,不要用 `--no-verify` 绕过。

## 看日志

CLI 模式下:

```bash
uv run v7 logs --lines 100
uv run v7 logs --follow   # tail
```

`v7 logs` 读的是 `.v7/v7.log`(`commands/extra.py::logs` 第 54 行),由 `v7-shared/src/v7_shared/logging.py` 配置。日志格式是结构化 JSON,适合直接 `jq`。

容器里看:

```bash
kubectl logs -n v7-prod-us -l app.kubernetes.io/name=v7 --tail=200 -f
```

## 状态查询

```bash
uv run v7 status
#  Version: 7.0.0
#  Packages: 10/10
#  Tests: 394+
#  Status: healthy
```

生产环境的实时状态通过 Grafana 看(见 [13 · 可观测性](13-observability.md))。

## 改完代码后,顺便检查"忘记改的地方"

下面这些文件,在改完代码后,经常要一起更新:

| 改了… | 别忘了… |
|---|---|
| 加新公共 API | 改对应包的 `__init__.py` 暴露 |
| 加新 metric | 在 [13](13-observability.md) 加示例查询 |
| 加新 CLI 子命令 | 改 `README.md` 的命令列表 |
| 加新 Helm value | 改 `helm/v7/values.yaml` 注释 + `11-helm-deployment.md` |
| 加新 Kustomize patch | 改 `12-kustomize-overlays.md` |
| 改不变量 I-N | 改 `v7/15_INVARIANTS.md` + `tests/formal/test_T*.py` |
| 改 Kafka/Redis/PG 配置 | 改 `helm/v7/values.yaml` 对应 external.* 段 |

## "我改坏了,回滚"的最快路径

```bash
# 看最近 5 个 commit
git log --oneline -5

# 软回滚(保留工作区,撤销 commit)
git reset --soft HEAD~1

# 硬回滚(丢弃所有改动,慎用)
git reset --hard HEAD~1

# 暂存未提交的改动
git stash
git stash pop     # 恢复
```

如果 `make test` 在你的分支上失败但在 main 上通过,先 `git rebase main` 同步上游,90% 的冲突是 `uv.lock` 改了,直接 `uv lock` 重新生成。
