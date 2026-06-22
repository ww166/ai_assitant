# 12 · 安全与可靠性(Security & Reliability)

> v6 综合 Harness OSS 工业级安全 + Hermes 生产 reliability + Flue structured errors + Anthropic permission 模型。
> Footprint Ladder 是首要工程纪律,防内核失控膨胀。

---

## 一、Footprint Ladder(详见 [06_tools_skills.md](./06_tools_skills.md) §1 + [00_v6_manifest.md](./00_v6_manifest.md) 哲学 6)

**v6 PR 评审硬规则**:加新能力时必须从最高级开始尝试。

```
1. Extend existing                  ← 优先
2. CLI 命令 + skill
3. Service-gated tool(check_fn)
4. Plugin
5. MCP server(catalog)
6. New core tool                    ← 最后
```

---

## 二、Permission 模型(借 Anthropic Claude Code [CMP-1/§2.3](../v5/compired_0619.md))

### 2.1 4 种模式

| 模式 | Claude 行为 |
|------|------------|
| **Default** | 编辑文件 / 跑 shell 都 ask |
| **Auto-accept edits** | 编辑文件 + 简单 fs 命令(mkdir/mv)不问;其他仍问 |
| **Plan mode** | 只探索 + 提议 plan,**不**编辑源文件 |
| **Auto mode** | 分类器评估每条 action,只 block 高风险(research preview) |

### 2.2 v6 实施

```python
# v6/security/permissions.py
class PermissionMode(str, Enum):
    DEFAULT = 'default'
    AUTO_ACCEPT_EDITS = 'auto_accept_edits'
    PLAN_MODE = 'plan_mode'
    AUTO = 'auto'                       # Phase 4+ research

class PermissionGate:
    async def check(self, action: Action, mode: PermissionMode) -> Decision:
        if action.risk_level == RiskLevel.READ:
            return Decision.ALLOW
        
        if mode == PermissionMode.DEFAULT:
            if action.risk_level >= RiskLevel.LOCAL_WRITE:
                return await self._ask_user(action)
        
        if mode == PermissionMode.AUTO_ACCEPT_EDITS:
            if action.type == 'file_edit' or action.type == 'fs_command_simple':
                return Decision.ALLOW
            return await self._ask_user(action)
        
        if mode == PermissionMode.PLAN_MODE:
            if action.type in ('file_write', 'file_edit', 'shell_modifying'):
                return Decision.DENY  # plan 模式拒绝
            return Decision.ALLOW
        
        if mode == PermissionMode.AUTO:
            classification = await self._classify_risk(action)
            if classification.is_safe:
                return Decision.ALLOW
            return await self._ask_user(action)
```

### 2.3 切换(借 Claude Code Shift+Tab)

```bash
v6                              # 启动,默认 Default 模式
# Shift+Tab 循环切换 4 种模式
```

### 2.4 Permission allowlist(借 Claude Code)

```yaml
# .v6/settings.json
permissions:
  allow:
    - "Bash(npm test)"
    - "Bash(git status)"
    - "Bash(uv run pytest)"
    - "WebFetch(github.com)"
```

---

## 三、Sandbox 安全(详见 [05_sandbox_runtime.md](./05_sandbox_runtime.md) §7)

### 3.1 Network mode 默认 RESTRICTED

```python
class NetworkMode(str, Enum):
    NONE = 'none'
    RESTRICTED = 'restricted'       # ← 默认
    PROXIED = 'proxied'
    OPEN = 'open'
```

### 3.2 白名单出站(RESTRICTED)

默认允许:
- PyPI / npm / Anthropic / OpenAI / GitHub
- 用户在 config.yaml `sandbox.allow_egress` 加自定义

### 3.3 Egress audit(详见 [10/§6](./10_observability.md))

所有 RESTRICTED / PROXIED 出站记 audit + OTel span。

---

## 四、Secret 管理(借 Harness `secret/`)

### 4.1 Secret store 抽象

```python
# v6/security/secrets.py
class SecretStore(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def set(self, key: str, value: str) -> None: ...
    async def list(self) -> list[str]: ...     # 仅 key,不 value
    async def delete(self, key: str) -> None: ...
    async def rotate(self, key: str) -> None: ...

# 默认实现
class FileSecretStore(SecretStore):
    """~/.v6/.env(profile-aware)。"""

# 可选 backend(通过 Blueprint 扩展)
class HashicorpVaultStore(SecretStore): ...
class AwsSecretsManagerStore(SecretStore): ...
class GcpSecretManagerStore(SecretStore): ...
class Sops1PasswordStore(SecretStore): ...
```

### 4.2 Secret reference(在 config.yaml)

```yaml
# config.yaml(版本控制 OK)
model:
  provider: anthropic
  api_key: env:ANTHROPIC_API_KEY      # 引用 env / secret

memory:
  honcho:
    api_key: secret:honcho/api_key    # 引用 secret store
```

### 4.3 .env 纪律(借 Hermes [CMP-3/H-CFG-1](../v5/compired_0619_3.md))

```
# ✅ 正确:.env 只放 secret
ANTHROPIC_API_KEY=sk-...
DATABASE_PASSWORD=...
GITHUB_TOKEN=ghp_...

# ❌ 错误:行为配置不能放 .env
V6_TIMEOUT_MS=60000    # 应在 config.yaml
V6_LOG_LEVEL=debug     # 应在 config.yaml
```

### 4.4 Secret 检测器(借 Hermes `secret_scope.py` / `secret_sources/`)

```python
class SecretDetector:
    """检测 message / log / commit 中的 secret 泄露。"""
    
    PATTERNS = {
        'aws_access_key': r'AKIA[0-9A-Z]{16}',
        'github_token': r'ghp_[a-zA-Z0-9]{36}',
        'openai_key': r'sk-[a-zA-Z0-9]{48}',
        'anthropic_key': r'sk-ant-[a-zA-Z0-9-]{90,}',
        # ...
    }
    
    async def scan(self, text: str) -> list[SecretFinding]: ...
    
    async def redact(self, text: str) -> str:
        """替换为 [REDACTED:type]。"""
```

### 4.5 Hook:发出前 redact

```python
@hook(HookType.PRE_LLM_CALL)
async def redact_secrets_pre_llm(messages: list[Message]) -> list[Message]:
    redacted = []
    for m in messages:
        m = m.model_copy(update={'content': await secret_detector.redact(m.content)})
        redacted.append(m)
    return redacted

@hook(HookType.PRE_TOOL_CALL)
async def redact_secrets_pre_tool(call: ToolCall) -> ToolCall:
    ...
```

---

## 五、Auth / IAM(借 Harness `app/auth/` + `app/services/publicaccess/`)

### 5.1 多用户场景

```
User → Channel(Slack/HTTP)
  → Authenticated as <user_id>
  → Mapped to Profile(可能多对一)
  → 进入 Profile 隔离环境
```

### 5.2 角色

| 角色 | 权限 |
|------|------|
| `admin` | 全部 |
| `member` | 普通用户(自己的 profile 内全权) |
| `viewer` | 只读 |
| `service` | 程序化访问 |

### 5.3 Token(借 Harness `app/services/tokengenerator/`)

```python
# v6 PAT(Personal Access Token)
class V6Token:
    id: str
    user_id: str
    scopes: list[str]                # e.g. ["session:write", "kanban:read"]
    expires_at: datetime
    last_used_at: datetime

# CLI
v6 token create --name "ci-pipeline" --expires 30d --scopes session:write
v6 token list
v6 token revoke <id>
```

---

## 六、Iteration / Cost / Time Budget(借 Hermes [CMP-3/H-RELY-4](../v5/compired_0619_3.md))

### 6.1 3 种 budget 并存

```python
@dataclass(frozen=True)
class Budgets:
    max_iterations: int = 90               # 父子共享
    cost_budget_usd: float | None = None   # USD
    wall_clock_seconds: int = 1800         # 30 分钟硬上限
```

### 6.2 触发 throttle / escalate

```python
async def enforce_budgets(state: KernelState) -> None:
    if state.iteration_count >= state.budgets.max_iterations:
        raise IterationBudgetExhaustedError(...)
    if state.cost_tracker.goal_cost >= state.budgets.cost_budget_usd:
        raise CostBudgetExhaustedError(...)
    if datetime.utcnow() - state.goal.created_at > state.budgets.wall_clock_seconds:
        raise TimeoutBudgetExhaustedError(...)
```

### 6.3 Cron 3 分钟硬中断(借 Hermes [CMP-3/H-RELY-6](../v5/compired_0619_3.md))

详见 [08_multi_agent.md](./08_multi_agent.md) §5.3。

---

## 七、Error classifier(借 Hermes [CMP-3/H-RELY-1](../v5/compired_0619_3.md))

详见 [02_protocol_io.md](./02_protocol_io.md) §6.3。

### 7.1 Retry 策略

```python
RETRY_STRATEGY = {
    ErrorCategory.TRANSIENT: RetryConfig(max_attempts=3, backoff_ms=1000, jitter=True),
    ErrorCategory.RATE_LIMIT: RetryConfig(max_attempts=5, backoff_ms=5000, jitter=True, respect_retry_after=True),
    ErrorCategory.PERMANENT: RetryConfig(max_attempts=0),
    ErrorCategory.BUDGET: RetryConfig(max_attempts=0),
    ErrorCategory.INVARIANT: RetryConfig(max_attempts=0),  # panic + log
    ErrorCategory.USER: RetryConfig(max_attempts=0),       # 返回用户
}
```

### 7.2 Rate limit tracker(借 Hermes [CMP-3/H-RELY-2](../v5/compired_0619_3.md))

```python
class RateLimitTracker:
    """每个 provider 跟踪 rate limit,主动 backoff。"""
    
    async def can_call(self, provider: str) -> bool: ...
    async def update_from_response(self, provider: str, headers: dict) -> None: ...
    async def wait_until_can_call(self, provider: str) -> None: ...
```

### 7.3 SSL guard(借 Hermes [CMP-3/H-RELY-3](../v5/compired_0619_3.md))

```python
class SSLGuard:
    """SSL 证书错误自动恢复(尤其在 OS 更新后 cert 失效场景)。"""
    
    async def on_ssl_error(self, host: str) -> SSLRecoveryAction:
        # 1. 检查系统 cert 是否过期
        # 2. 尝试 fall back to certifi bundle
        # 3. 提示用户更新 OS / 安装新 cert
        ...
```

---

## 八、Checkpoint / Undo

### 8.1 多级 checkpoint

```
Level 1: Operation-level checkpoint  (每 operation 后)
Level 2: Session checkpoint           (session 关闭 / 定时)
Level 3: Belief snapshot              (重大 belief 变化前)
```

### 8.2 Undo(借 v5 §07)

```bash
v6 undo                          # 5 分钟内最近 edit
v6 undo --list
v6 undo <edit_id>
```

### 8.3 文件级 checkpoint(借 Claude Code)

每个 file edit 前自动 snapshot(在 sandbox 内):

```python
@hook(HookType.PRE_TOOL_CALL)
async def file_checkpoint_pre(tool_call):
    if tool_call.tool_name in ('Write', 'Edit'):
        snapshot = await fs.read(tool_call.params['file_path'])
        await checkpoint_store.save(
            kind='file',
            path=tool_call.params['file_path'],
            content=snapshot,
            ttl=timedelta(hours=1),
        )
```

---

## 九、Plan Mode(借 Claude Code,详见 §2.1)

Plan Mode 在 v6 与 Workflow 不同:
- **Plan Mode**:Agent 用 read-only tools 探索 + 提议 plan,**不**改文件;用户审 plan 后才执行
- **Workflow**:代码主导,完全不需 plan mode

```bash
# Shift+Tab 切到 Plan Mode
v6 plan "Add OAuth to my app"
# v6:Reads src/auth/, src/middleware/, ...
#      Proposes:
#      1. Add oauth.py
#      2. Update middleware.py:34
#      3. Add test for ...
#      Press Enter to execute.
```

---

## 十、3 分钟硬中断 / Watchdog

```python
class Watchdog:
    """长跑任务 watchdog。
    
    - Cron job:3 分钟硬中断(Hermes 经验)
    - delegate_task:子 timeout 默认 300s(Hermes)
    - workflow run:durability.timeout_ms
    """
    
    async def watch(self, task, timeout_seconds: int):
        try:
            await asyncio.wait_for(task, timeout=timeout_seconds)
        except asyncio.TimeoutError:
            await self._hard_interrupt(task)
```

---

## 十一、Backup & Rollback(借 Hermes Curator)

```python
class BackupManager:
    """skill / belief / config 的备份与回滚。"""
    
    async def backup(self, kind: BackupKind) -> BackupId: ...
    async def list_backups(self, kind: BackupKind) -> list[Backup]: ...
    async def rollback(self, backup_id: BackupId) -> None: ...
    async def gc(self, retention: timedelta) -> None: ...
```

```bash
v6 backup create --kind skills
v6 backup list
v6 backup rollback <id>
v6 backup gc --retention 30d
```

---

## 十二、Dangerous action confirmation

```python
class DangerousActionConfirm:
    """irreversible action 需 explicit confirm。"""
    
    DANGEROUS_PATTERNS = [
        r'rm\s+-rf\s+/',
        r'sudo\s+',
        r'DROP\s+DATABASE',
        r'git\s+push\s+--force',
        # ...
    ]
    
    async def check(self, action: Action) -> bool:
        if action.risk_level == RiskLevel.IRREVERSIBLE:
            return await self.show_diff_and_confirm(action)
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, str(action.specification)):
                return await self.show_diff_and_confirm(action)
        return True
```

---

## 十三、Reliability invariants(总结)

| 不变量 | 含义 |
|--------|------|
| **R1: Idempotency** | 同一 OperationId 重试不重复副作用(借 Hermes fetchWithRetry) |
| **R2: Budget enforcement** | 3 budget(iter/cost/wall-clock)硬上限 |
| **R3: Watchdog** | 长跑必有 timeout |
| **R4: Audit** | 所有 state-changing action 必 log |
| **R5: Backup** | skill / belief 修改前必 snapshot |
| **R6: Secret redact** | 所有出站 message redact |
| **R7: Error structured** | 错误是 class,不是 string match(I-7) |

---

## 十四、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Permission 模式数 | 1 / 4 / 自定义 | **4**(借 Claude Code) | 已经验证 |
| Default permission | 允许 / 询问 | **询问**(default 模式) | 安全优先 |
| Secret backend | 单一 / 多 backend | **多 backend** | 企业需求 |
| Token 必须? | 是 / 否 | **否**(单机)/ 是(多用户)| 灵活 |
| Iteration budget | 软 / 硬 | **硬**(I-6) | 防失控 |
| Cost budget | 软 / 硬 | **硬**(I-6) | 防失控 |
| Wall-clock | 软 / 硬 | **硬**(默认 30 分钟) | 防卡死 |
| Cron 硬中断 | 1m / 3m / 5m | **3 分钟**(Hermes 验证) | 经验值 |
| Plan Mode | 实施 / Phase 5 | **Phase 2 起步** | 风险显著降低 |
| Auto mode classifier | 实施 / 不做 | **Phase 4 research preview** | Hermes 借鉴 |

---

> 下一篇:[13_evaluation_quality.md](./13_evaluation_quality.md) — 评估 + 质量
