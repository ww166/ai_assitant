# 133 · Hooks 兼容 v7(Claude Code + Codex)

> v7 完整兼容 Claude Code 27 个 hook 事件 + Codex lifecycle hooks,实现更深度的 hook 系统。

**参考来源**:
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/hooks-guide
- Codex:https://raw.githubusercontent.com/openai/codex/main/docs/config.md

---

## 一、Hook 事件完整映射

### 1.1 v7 Hook 事件(对齐 Claude Code 27 + Codex lifecycle)

来源:Claude Code hooks-reference + Codex config

| # | 事件 | 触发时机 | v7 实现 | Codex |
|---|------|---------|---------|-------|
| 1 | **SessionStart** | Session 开始/恢复 | ✅ v7 Session.open hook | - |
| 2 | **Setup** | `--init-only` 模式 | ✅ v7 init hook | - |
| 3 | **UserPromptSubmit** | 用户提交提示后 | ✅ v7 before-prompt hook | - |
| 4 | **UserPromptExpansion** | 命令展开 | ✅ v7 slash-command hook | - |
| 5 | **PreToolUse** | 工具调用前 | ✅ v7 pre-tool hook + Supervisor | - |
| 6 | **PermissionRequest** | 权限对话框 | ✅ v7 approval hook | - |
| 7 | **PermissionDenied** | 自动模式拒绝 | ✅ v7 permission hook | - |
| 8 | **PostToolUse** | 工具调用成功 | ✅ v7 post-tool hook | - |
| 9 | **PostToolUseFailure** | 工具调用失败 | ✅ v7 failure hook | - |
| 10 | **PostToolBatch** | 批量工具完成 | ✅ v7 batch hook | - |
| 11 | **Notification** | 发送通知 | ✅ v7 notification hook | - |
| 12 | **MessageDisplay** | 消息显示时 | ✅ v7 display hook | - |
| 13 | **SubagentStart** | Subagent 启动 | ✅ v7 delegate hook | - |
| 14 | **SubagentStop** | Subagent 结束 | ✅ v7 delegate-result hook | - |
| 15 | **TaskCreated** | Task 创建 | ✅ v7 task-create hook | - |
| 16 | **TaskCompleted** | Task 完成 | ✅ v7 task-complete hook | - |
| 17 | **Stop** | 响应结束 | ✅ v7 stop hook | - |
| 18 | **StopFailure** | API 错误终止 | ✅ v7 error-stop hook | - |
| 19 | **TeammateIdle** | Team member idle | ✅ v7 idle hook | - |
| 20 | **InstructionsLoaded** | CLAUDE.md/AGENTS.md 加载 | ✅ v7 instructions-loaded hook | - |
| 21 | **ConfigChange** | 配置变更 | ✅ v7 config-change hook | - |
| 22 | **CwdChanged** | 工作目录变更 | ✅ v7 cwd-change hook | - |
| 23 | **FileChanged** | 文件监视 | ✅ v7 file-change hook | - |
| 24 | **WorktreeCreate** | Worktree 创建 | ✅ v7 worktree-create hook | - |
| 25 | **WorktreeRemove** | Worktree 移除 | ✅ v7 worktree-remove hook | - |
| 26 | **PreCompact** | Compaction 前 | ✅ v7 pre-compact hook | - |
| 27 | **PostCompact** | Compaction 后 | ✅ v7 post-compact hook | - |
| 28 | **Elicitation** | MCP 请求用户输入 | ✅ v7 mcp-elicitation hook | - |
| 29 | **ElicitationResult** | 用户响应后 | ✅ v7 mcp-elicit-result hook | - |
| 30 | **SessionEnd** | Session 终止 | ✅ v7 session-end hook | - |
| 31 | (Codex) **PreToolUse** | Codex 工具前 | ✅ 兼容 Codex | ✅ |
| 32 | (Codex) **PostToolUse** | Codex 工具后 | ✅ 兼容 Codex | ✅ |
| 33 | (Codex) **SessionStart** | Codex session 开始 | ✅ 兼容 Codex | ✅ |
| 34 | (Codex) **Stop** | Codex 响应结束 | ✅ 兼容 Codex | ✅ |
| 35 | (Codex) **Notification** | Codex 通知 | ✅ 兼容 Codex | ✅ |

---

## 二、v7 Hook 配置

### 2.1 配置文件

```yaml
# .v7/settings.yaml(对齐 Claude Code)
hooks:
  SessionStart:
    - matcher: "*"
      hooks:
        - type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/session-start.sh"
        - type: http
          url: "https://v7.example.com/hooks/session-start"
          headers:
            Authorization: "Bearer ${TOKEN}"
        - type: prompt
          prompt: "Initialize the session with project context"
  
  PreToolUse:
    - matcher: "Bash"
      if: "Bash(rm *)"
      hooks:
        - type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/block-rm.sh"
          args: []
  
  PostToolUse:
    - matcher: "Read|Edit|Write"
      hooks:
        - type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/auto-format.sh"
  
  Stop:
    - matcher: "*"
      hooks:
        - type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/session-summary.sh"
  
  Notification:
    - matcher: "permission_prompt|idle_prompt|auth_success|elicitation_dialog"
      hooks:
        - type: command
          command: "echo 'Notification: $NOTIFICATION_MESSAGE'"
```

### 2.2 v7 Hook 类型

```python
class HookType(str, Enum):
    """v7 Hook 类型。"""
    
    COMMAND = 'command'                              # shell 命令
    HTTP = 'http'                                     # HTTP endpoint
    PROMPT = 'prompt'                                 # LLM prompt
    PYTHON = 'python'                                 # Python 函数(v7 扩展)
    WEBHOOK = 'webhook'                               # Webhook(v7 扩展)
    AGENT = 'agent'                                   # 调 subagent(v7 扩展)
```

### 2.3 v7 增强特性

```python
@dataclass
class HookConfig:
    """v7 Hook 配置(对齐 Claude Code + 增强)。"""
    
    # 基本
    type: HookType
    command: str | None = None
    url: str | None = None
    prompt: str | None = None
    
    # 匹配
    matcher: str = '*'                                # tool 匹配
    if_condition: str | None = None                  # 额外条件
    
    # Claude Code 兼容
    args: list[str] = []
    
    # v7 增强
    async_hook: bool = False                          # 后台执行
    timeout_ms: int = 30000                          # 超时
    retry_count: int = 0                             # 重试
    on_failure: Literal['ignore', 'log', 'warn', 'fail', 'fallback'] = 'log'
    fallback_hook: str | None = None                 # 失败 fallback
    condition: Callable | None = None                 # 动态条件
    chain: list[str] = []                            # 串联其他 hooks
    rate_limit_per_minute: int = 60                  # 限流
    
    # 权限
    requires_sudo: bool = False
    sandbox: SandboxConfig | None = None
```

---

## 三、Hook 输入输出 Schema

### 3.1 v7 Hook 输入(对齐 Claude Code JSON)

```python
class V7HookInput(BaseModel):
    """v7 Hook 输入(JSON via stdin / POST body)。"""
    
    session_id: str
    transcript_path: str
    
    # Event-specific fields
    event_name: str                                   # 'PreToolUse' / 'PostToolUse' / etc.
    
    # Tool events
    tool_name: str | None = None
    tool_input: dict | None = None
    tool_response: dict | None = None
    
    # Message events
    prompt: str | None = None
    
    # Session events
    source: Literal['startup', 'resume', 'clear'] | None = None
    reason: str | None = None
    
    # Other
    cwd: str | None = None
    permission_mode: str | None = None
    hook_event_name: str
    
    # v7 增强
    v7_session: dict | None = None                  # v7 session state
    v7_constraints: list[dict] | None = None          # active constraints
    v7_beliefs: list[dict] | None = None             # relevant beliefs
```

### 3.2 v7 Hook 输出(对齐 Claude Code + 增强决策)

```python
class V7HookOutput(BaseModel):
    """v7 Hook 输出(支持丰富决策)。"""
    
    # Claude Code 兼容
    continue_: bool = True                            # 'continue' field
    stop_reason: str | None = None
    suppress_output: bool = False
    decision: Literal['approve', 'block', undefined] | None = None
    reason: str | None = None
    
    # Tool-specific
    hookSpecificOutput: HookSpecificOutput | None = None
    updatedMCPDConfig: dict | None = None
    
    # v7 增强
    new_constraints: list[Constraint] | None = None   # 注入约束
    new_beliefs: list[Belief] | None = None            # 注入信念
    modify_tool_input: dict | None = None              # 修改工具输入
    inject_message: str | None = None                 # 注入消息

class HookSpecificOutput(BaseModel):
    """Event-specific output。"""
    
    hookEventName: str
    
    # PreToolUse
    permissionDecision: Literal['allow', 'deny', 'ask'] | None = None
    permissionDecisionReason: str | None = None
    
    # UserPromptSubmit
    additionalContext: str | None = None
    
    # SessionStart
    additionalContext: str | None = None
    # ... 其他事件
```

### 3.3 v7 Hook Output 决策扩展

```python
V7_DECISION_ACTIONS = [
    'allow',                                          # 允许
    'deny',                                            # 拒绝
    'ask',                                             # 询问用户
    'escalate',                                        # 升级(Supervisor)
    'modify',                                          # 修改输入
    'redact',                                          # 编辑 PII
    'inject_constraint',                               # 注入新约束
    'inject_belief',                                   # 注入新信念
    'fallback_to_alternative',                          # 降级到备选
    'retry',                                            # 重试
    'parallel_alt',                                    # 并行备选
]
```

---

## 四、异步 Hook

### 4.1 v7 Async Hook

来源:Claude Code supports async hooks

```python
class V7AsyncHookExecutor:
    """v7 异步 Hook 执行器。"""
    
    async def execute(
        self,
        hook: HookConfig,
        input_data: V7HookInput,
    ) -> V7HookOutput:
        """执行 hook(支持异步)。"""
        
        if hook.async_hook:
            # 异步:立即返回 + 后台执行
            asyncio.create_task(self._execute_async(hook, input_data))
            return V7HookOutput(continue_=True)
        else:
            # 同步
            return await self._execute_sync(hook, input_data)
    
    async def _execute_async(
        self,
        hook: HookConfig,
        input_data: V7HookInput,
    ) -> None:
        """后台执行。"""
        
        try:
            result = await self._invoke_hook(hook, input_data)
            # 记录结果
            await self.hook_result_store.add(result)
        except Exception as e:
            log.error(f'Async hook failed: {e}')
```

### 4.2 HTTP Hook

```python
class V7HTTPHookExecutor:
    """v7 HTTP Hook。"""
    
    async def execute(
        self,
        url: str,
        input_data: V7HookInput,
        timeout_ms: int = 30000,
    ) -> V7HookOutput:
        """HTTP Hook(POST 请求)。"""
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    url,
                    json=input_data.model_dump(),
                    timeout=aiohttp.ClientTimeout(total=timeout_ms / 1000),
                ) as resp:
                    body = await resp.json()
                    return V7HookOutput(**body)
            except asyncio.TimeoutError:
                raise HookTimeoutError(...)
```

### 4.3 Prompt Hook

```python
class V7PromptHookExecutor:
    """v7 Prompt Hook(LLM 决策)。"""
    
    async def execute(
        self,
        prompt: str,
        input_data: V7HookInput,
    ) -> V7HookOutput:
        """用 LLM 决策。"""
        
        full_prompt = f"""
        Context:
        {input_data.model_dump_json()}
        
        Task:
        {prompt}
        
        Decide: allow / deny / ask / modify (with reason)
        
        Output JSON: {{"decision": "...", "reason": "..."}}
        """
        
        response = await llm.generate(full_prompt, schema=HookDecisionSchema)
        
        return V7HookOutput(
            decision=response.decision,
            reason=response.reason,
        )
```

---

## 五、Codex Lifecycle Hooks

来源:Codex `config.md` - "Lifecycle hooks"

```python
class V7CodexHookBridge:
    """v7 ↔ Codex Hooks 桥。"""
    
    # Codex 配置路径
    CODEX_CONFIG_PATH = '.codex/config.toml'
    CODEX_REQS_PATH = 'requirements.toml'
    
    async def load_codex_hooks(self, project_dir: str) -> list[HookConfig]:
        """加载 Codex hooks。"""
        
        config_path = Path(project_dir) / self.CODEX_CONFIG_PATH
        if not config_path.exists():
            return []
        
        # Codex 用 TOML 配置
        config = toml.load(config_path)
        
        hooks = []
        for event_name, hook_configs in config.get('hooks', {}).items():
            for hook_config in hook_configs:
                hooks.append(HookConfig(
                    event=event_name,
                    type=HookType.COMMAND,
                    command=hook_config['command'],
                    v7_compat='codex',
                ))
        
        return hooks
    
    async def translate_codex_to_v7(self, codex_hook: CodexHookConfig) -> HookConfig:
        """Codex hook → v7 hook。"""
        
        return HookConfig(
            event=self._map_event(codex_hook.event),
            type=HookType.from_string(codex_hook.type),
            command=codex_hook.command,
            # Codex 特有
            managed_only=codex_hook.allow_managed_hooks_only,
            source='codex',
        )
    
    def _map_event(self, codex_event: str) -> str:
        """Codex event → v7 event。"""
        
        MAP = {
            'session_start': 'SessionStart',
            'session_end': 'SessionEnd',
            'pre_tool_use': 'PreToolUse',
            'post_tool_use': 'PostToolUse',
            'stop': 'Stop',
            'notification': 'Notification',
        }
        return MAP.get(codex_event, codex_event)
```

---

## 六、Hook 案例

### 6.1 案例:Block Destructive Bash(对齐 Claude Code)

```bash
#!/bin/bash
# .v7/hooks/block-rm.sh(Claude Code 兼容)
COMMAND=$(jq -r '.tool_input.command // empty')

if echo "$COMMAND" | grep -q 'rm -rf'; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "Destructive command blocked by hook"
    }
  }'
else
  exit 0  # 让 v7 走正常权限流程
fi
```

### 6.2 案例:Auto-format(对齐 Claude Code)

```bash
#!/bin/bash
# .v7/hooks/auto-format.sh
FILE=$(jq -r '.tool_input.file_path')

case "$FILE" in
  *.py)  black "$FILE" ;;
  *.ts)  prettier --write "$FILE" ;;
  *.go)  gofmt -w "$FILE" ;;
  *.md)  prettier --write "$FILE" ;;
esac
```

### 6.3 案例:v7 增强:动态约束注入

```python
#!/usr/bin/env python3
# .v7/hooks/security-check.py(v7 增强)
"""检测到敏感文件时注入约束。"""
import json
import sys

input_data = json.load(sys.stdin)
file_path = input_data.get('tool_input', {}).get('file_path', '')

if any(p in file_path for p in ['/etc/', '/var/log/', '/proc/']):
    output = {
        'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': 'deny',
            'permissionDecisionReason': f'Sensitive path: {file_path}',
        },
        # v7 增强:注入约束
        'newConstraints': [{
            'description': f'Files in sensitive paths require extra approval: {file_path}',
            'provenance': 'system',
            'pinned': True,
        }],
    }
    print(json.dumps(output))
else:
    sys.exit(0)  # 继续
```

### 6.4 案例:v7 增强:Hook Chain(串联)

```yaml
# .v7/settings.yaml
hooks:
  PostToolUse:
    - matcher: "Write|Edit"
      chain:
        - name: "auto-format"
          type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/format.sh"
        - name: "lint-check"
          type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/lint.sh"
          on_failure: log
        - name: "commit-if-clean"
          type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/auto-commit.sh"
          condition: "passed(lint-check)"
```

---

## 七、Hook 监控与管理

### 7.1 Hook Dashboard

```python
class V7HookMonitor:
    """v7 Hook 监控。"""
    
    async def metrics(self) -> HookMetrics:
        return HookMetrics(
            total_hooks=await self.count_total(),
            by_event=await self.count_by_event(),
            by_status=await self.count_by_status(),
            avg_duration_ms=await self.avg_duration(),
            failure_rate=await self.failure_rate(),
            most_failed_hooks=await self.top_failures(),
        )
```

### 7.2 Hook 调试

```python
class V7HookDebugger:
    """v7 Hook 调试器。"""
    
    async def test(
        self,
        hook: HookConfig,
        sample_input: V7HookInput,
    ) -> HookTestResult:
        """测试 hook。"""
        
        start = time.monotonic()
        try:
            result = await self.executor.execute(hook, sample_input)
            duration = time.monotonic() - start
            
            return HookTestResult(
                success=True,
                output=result,
                duration_ms=duration * 1000,
            )
        except Exception as e:
            return HookTestResult(
                success=False,
                error=str(e),
                duration_ms=(time.monotonic() - start) * 1000,
            )
```

---

## 八、与 Claude Code Hook 差异

| 维度 | Claude Code | v7 |
|------|-------------|-----|
| 事件数 | 27 | **35**(27 + 8 v7 扩展) |
| 类型 | command / http / prompt | **+ python / webhook / agent** |
| Async | 支持 | ✅ |
| Retry | 无 | ✅ |
| Fallback | 无 | ✅ |
| Rate limit | 无 | ✅ |
| 串联 | 无 | ✅ chain |
| 条件 | matcher + if | ✅ + 动态 condition |
| 决策动作 | allow/deny/ask | **+ escalate/modify/redact/inject_constraint** |
| 监控 | 无 | ✅ Dashboard |
| 调试 | 手动 | ✅ test 命令 |

---

## 九、与其他不变量集成

| 不变量 | Hook 关系 |
|--------|----------|
| I-6 OTel | 每次 hook emit span |
| I-7 Structured Errors | Hook 错误是 V7Error |
| I-12 Propagation | Hook 可触发 propagation |
| I-11 Race-safe | Hook 资源访问序列化 |

---

## 十、案例:从 Claude Code 迁移 hooks

```python
async def migrate_claude_code_hooks(project_dir: str) -> list[HookConfig]:
    """迁移 .claude/settings.json hooks → .v7/settings.yaml hooks。"""
    
    claude_settings = json.load(open(f'{project_dir}/.claude/settings.json'))
    
    v7_hooks = []
    for event_name, hook_groups in claude_settings.get('hooks', {}).items():
        for group in hook_groups:
            for hook_def in group['hooks']:
                v7_hook = HookConfig(
                    event=event_name,
                    matcher=group.get('matcher', '*'),
                    type=HookType.from_string(hook_def.get('type', 'command')),
                    command=hook_def.get('command'),
                    url=hook_def.get('url'),
                    prompt=hook_def.get('prompt'),
                    # 保留 Claude Code 兼容
                    if_condition=hook_def.get('if'),
                    args=hook_def.get('args', []),
                )
                v7_hooks.append(v7_hook)
    
    return v7_hooks
```

---

## 十一、反思

**反思 1**:完全兼容 Hook 事件
- 27 个事件必须 100% 支持
- 否则迁移失败

**反思 2**:Hook 类型扩展
- Python 函数类型是 v7 强项(无 shell 依赖)
- Agent 类型支持智能决策

**反思 3**:Hook 安全
- Hook 本身可能注入恶意代码
- v7 限制 hook 权限 + 审计

**反思 4**:Hook 性能
- 频繁 hook 可能慢
- v7 用 caching + async + rate limit

---

> **下一篇**:[140_CODEX_CAPABILITIES.md](./140_CODEX_CAPABILITIES.md) — Codex 能力矩阵