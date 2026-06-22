# 09 · 人机协作与 Channel(Human + Channels)

> v6 把 v5 §07"人类 root"哲学 + Hermes 多平台 Gateway + Flue HTTP/SDK 综合。
> 多 channel 适配 + Profile 多用户隔离 + Root 编辑权(v5 独立价值)。

---

## 一、v6 的"人类哲学"(继承 v5 §07,扩展)

### 1.1 v5 的"人类 root"(继承)

v5 §07 把人类视为 root user:
- 可观察所有消息
- 可编辑任意状态(belief / plan / goal)
- 可暂停 / 接管
- 永久 veto 权

**v6 保留** —— 这是 v5 独立价值之一(§6.6 [00 manifest](./00_v6_manifest.md))。

### 1.2 v6 扩展:用户接入面广度

来自 [CMP-3/§1.4 B](../v5/compired_0619_3.md)(Hermes 34 平台)+ [CMP-4/§1.3](../v5/compired_0619_4.md)(Flue 17 channel package):

v5 §07 只设计 TUI(工程视角)。**v6 把"人类在哪聊,agent 在哪在线"作为产品哲学**。

---

## 二、Channel 抽象(ChannelAdapter)

### 2.1 接口

```python
# v6/channels/adapter.py
class ChannelAdapter(Protocol):
    """统一 Channel 接口。每个平台一个实现。"""
    
    name: str
    
    async def setup(self, config: ChannelConfig) -> None:
        """初始化:auth / webhook 验证 / SDK 连接。"""
    
    async def receive(self) -> AsyncIterator[IncomingMessage]:
        """订阅入站消息(webhook / WebSocket / polling)。"""
    
    async def send(self, msg: OutgoingMessage) -> SentMessageRef:
        """发出站消息。"""
    
    async def verify_event(self, signature: bytes, body: bytes) -> bool:
        """webhook 签名验证。"""
    
    async def shutdown(self) -> None: ...

@dataclass(frozen=True)
class IncomingMessage:
    channel: str                            # adapter name
    user_id: str                            # 平台用户 id
    user_display_name: str
    session_hint: str | None                # 如 thread_ts、conversation_id
    text: str
    attachments: list[AttachmentRef]
    timestamp: datetime
    raw: dict                               # 原始事件,供 plugin 用
    # I-6
    trace_id: str

@dataclass
class OutgoingMessage:
    text: str
    attachments: list[AttachmentRef] | None = None
    reply_to: SentMessageRef | None = None
    # 富格式
    blocks: list[dict] | None = None         # platform-specific
```

### 2.2 优先级与起步实施

| Channel | 优先级 | Phase | 备注 |
|---------|--------|-------|------|
| **CLI**(TUI) | **P0** | Phase 1 | 开发 + 个人用户 |
| **HTTP API**(REST) | **P0** | Phase 1 | 程序化访问 |
| **WebSocket** | **P0** | Phase 1 | 实时双向 |
| **Slack** | **P1** | Phase 3 | 团队最常见 |
| **Discord** | **P1** | Phase 3 | 社区 |
| **Telegram** | **P1** | Phase 3 | 个人 |
| **Microsoft Teams** | **P2** | Phase 4 | 企业 |
| **Email** | **P2** | Phase 4 | 通用 fallback |
| **WhatsApp / 微信 / Feishu / 钉钉** | **P2** | Phase 4-5 | 区域 |
| **Webhook**(通用入站) | **P1** | Phase 3 | 集成万能 |

**关键**:每个 channel 通过 **Blueprint**(§11)扩展,Phase 1-2 只做 **CLI + HTTP + WebSocket**。

---

## 三、Gateway 进程

### 3.1 设计(借 Hermes [CMP-3/§1.4 B](../v5/compired_0619_3.md))

```python
# v6/gateway/gateway.py
class V6Gateway:
    """统一入口进程,管理多个 ChannelAdapter。
    
    同一 agent core 通过 gateway 接入 N 个平台。
    """
    channels: list[ChannelAdapter]
    router: SessionRouter
    
    async def run_forever(self):
        # 启动所有 channel,统一 receive 路由到 session
        await asyncio.gather(*[
            self._route_channel(ch) for ch in self.channels
        ])
    
    async def _route_channel(self, ch: ChannelAdapter) -> None:
        async for msg in ch.receive():
            await self._handle_message(ch, msg)
    
    async def _handle_message(self, ch: ChannelAdapter, msg: IncomingMessage) -> None:
        # 1. 找到 session(基于 channel + user + session_hint)
        session = await self.router.find_or_create(ch, msg)
        
        # 2. 触发 agent prompt
        op = await session.prompt(msg.text, attachments=msg.attachments)
        
        # 3. 流式回 channel
        async for chunk in op.stream():
            await ch.send(OutgoingMessage(text=chunk.text))
```

### 3.2 SessionRouter

```python
class SessionRouter:
    """从 (channel, user, hint) 映射到 session。"""
    
    async def find_or_create(
        self,
        ch: ChannelAdapter,
        msg: IncomingMessage,
    ) -> Session:
        key = f"{ch.name}:{msg.user_id}:{msg.session_hint or 'default'}"
        return await self.harness.sessions.get_or_create(key)
```

### 3.3 Cross-channel continuity(借 Hermes README)

```python
# 用户在 Telegram 说"继续我们昨天 Slack 上的对话"
async def handle_cross_channel(msg: IncomingMessage) -> None:
    if mentioned_other_channel(msg.text):
        previous = await find_recent_session(msg.user_id, channel='*')
        # 复用 previous session 或导入其 history
        ...
```

---

## 四、HTTP / WebSocket API

### 4.1 HTTP 设计(借 Flue HTTP routes)

```python
# v6/gateway/http_api.py
@app.post("/agents/{agent_name}/instances/{instance_id}/sessions/{session_name}/prompt")
async def http_prompt(
    agent_name: str,
    instance_id: str,
    session_name: str,
    body: PromptBody,
    auth: AuthInfo = Depends(authenticate),
):
    harness = await get_harness(agent_name, instance_id)
    session = await harness.sessions.get_or_create(session_name)
    op = await session.prompt(body.text)
    return {
        "operation_id": op.id,
        "status": op.status,
    }
```

### 4.2 路由模板

```
POST /agents/{name}/instances/{id}/sessions/{session}/prompt
POST /agents/{name}/instances/{id}/sessions/{session}/skill
POST /agents/{name}/instances/{id}/sessions/{session}/task
POST /agents/{name}/instances/{id}/dispatches    # async dispatch
GET  /agents/{name}/instances/{id}/sessions/{session}/operations/{op_id}
GET  /workflows/{name}/runs/{run_id}              # workflow
GET  /runs/{run_id}/events                        # SSE stream
GET  /kanban/boards/{board}/tasks                 # Kanban
```

### 4.3 SSE 流式响应

```python
@app.get("/runs/{run_id}/events")
async def sse_events(run_id: RunId):
    async def event_stream():
        async for evt in event_store.subscribe(run_id=run_id):
            yield f"data: {evt.model_dump_json()}\n\n"
    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

### 4.4 Route Handler(借 Flue F-ECO-3)

```python
# 用户可在 agent 文件中导出 route handler 自定义 auth / rate limit
# agents/triage.py
from v6.runtime import AgentRouteHandler

async def route(c, next):
    # 自定义 auth
    if not c.request.headers.get('X-Org-Id'):
        return Response(status=401)
    # ... 业务逻辑 ...
    return await next()

# v6 gateway 自动 wire route handler
```

---

## 五、Profile 多实例隔离(借 Hermes [CMP-3/§1.8.3](../v5/compired_0619_3.md))

### 5.1 概念

```
~/.v6/                          ← 默认 profile(HOME)
~/.v6/profiles/<name>/          ← 命名 profile
```

每个 profile 有独立:
- `config.yaml`
- `.env`(secret only,见 §6)
- `memory.db` / `belief.db`
- `skills/` / `plugins/`
- `sessions/`
- `logs/`
- `cron/`

### 5.2 切换机制(借 Hermes `_apply_profile_override`)

```python
# v6/runtime/profile.py
def apply_profile_override() -> None:
    """在所有模块 import 之前调用。"""
    profile = os.environ.get('V6_PROFILE')
    if profile:
        os.environ['V6_HOME'] = str(Path.home() / '.v6' / 'profiles' / profile)
    # 否则:V6_HOME = ~/.v6/

# 在 v6/cli/__main__.py 最顶部:
apply_profile_override()
# ... 之后所有 import / get_v6_home() 都 scope 到 profile
```

### 5.3 Profile-safe 代码规则

```python
# ✅ GOOD
from v6.constants import get_v6_home
config_path = get_v6_home() / "config.yaml"

# ❌ BAD —— 破 profile
config_path = Path.home() / ".v6" / "config.yaml"
```

### 5.4 CLI

```bash
v6 --profile work doctor
v6 --profile personal cron list
v6 profile create research
v6 profile list
v6 profile delete archived
```

---

## 六、配置纪律(借 Hermes [CMP-3/H-CFG-1](../v5/compired_0619_3.md))

### 6.1 硬规则

> "**No new V6_* env vars for non-secret config**. `.env` is for secrets only (API keys, tokens, passwords). All behavioral settings — timeouts, thresholds, feature flags, display prefs — go in `config.yaml`."

### 6.2 PR Rejection 模板

```
This PR adds V6_FOO_TIMEOUT env var for behavioral config.
v6 requires non-secret config in config.yaml.
Please:
1. Add the field to ConfigSchema in v6/config/schema.py
2. Document in v6/docs/configuration.md
3. Bridge to internal env var if subprocess needs it
Closing as configuration violation.
```

### 6.3 Setup wizard(借 Hermes H-ENG-5)

```bash
v6 setup        # 引导用户:
                # - 选 profile
                # - 选 model provider + API key
                # - 选 enabled channels
                # - 选 enabled tools (curses UI)
                # - 选 memory provider
                # - 选 sandbox adapter
```

---

## 七、人类介入(继承 v5 §07,精炼)

### 7.1 4 种介入方式(继承)

| 方式 | 何时 | 工具 |
|------|------|------|
| **旁路观察** | 默认 | `v6 log --follow` |
| **暂停编辑** | 发现问题 | `v6 pause` + `v6 belief edit` + `v6 resume` |
| **提示引导**(hint) | 不暂停 | `v6 hint "..."` |
| **接管执行** | 系统无法恢复 | `v6 assume-control` |

### 7.2 Root 编辑(v5 独立价值,保留)

```bash
v6 belief list                          # 列出所有 belief
v6 belief edit <id> --claim "..."       # 编辑
v6 belief pin <id>                      # 钉住(免疫自动衰减)
v6 belief retract <id> --reason "..."   # 撤回
v6 plan show --goal <id>
v6 plan edit <id> --step ...
v6 goal create --description "..."
```

### 7.3 Audit log(所有 human + AI 行为)

```python
@every_human_action
async def audit_log(action: HumanAction) -> None:
    await audit_store.append(AuditEntry(
        actor='human',
        action=action.type,
        before=action.before_state,
        after=action.after_state,
        timestamp=datetime.utcnow(),
        ip=action.ip,
    ))
```

### 7.4 Undo(5 分钟内任意 edit)

```bash
v6 undo                       # 撤销最近一次 edit
v6 undo --list                # 列出可撤销
v6 undo <edit_id>             # 撤销指定
```

---

## 八、流式响应与中断(借 Claude Code)

### 8.1 中断协议(借 Claude Code `Esc Esc`)

```python
# CLI 实时支持中断
async def interactive_session():
    while True:
        text = await prompt_user()
        op = asyncio.create_task(session.prompt(text))
        
        # 监听 Esc(2 次)
        if await wait_for_esc_or_complete(op):
            await op.cancel()       # 中断当前 op
            print("Cancelled.")
        else:
            print(await op.result())
```

### 8.2 Steering(redirect)

```python
# 不停 op,直接发新 user msg(下个 turn 处理)
async def steer(session: Session, correction: str):
    await session.send_steering(correction)  # 不破 alternation(在下次 turn 前注入)
```

### 8.3 中断后 Plan adjust

中断后系统**不**继续执行剩余 Action,而是:
1. 标记当前 op `INTERRUPTED`
2. 用户给出新指令 / 选择 abandon
3. Planner 基于当前 state replan

---

## 九、平台特定礼仪

### 9.1 Slack / Discord 等(借 Hermes)

- 不发 message > N 字符(截断 + 文件附件)
- 使用 thread 而非污染主频道
- @ mention 触发明确响应,普通消息不响应

### 9.2 Email

- 主题摘要任务
- 一次 reply 一段完整结论(不 stream)

### 9.3 Telegram

- 命令以 `/` 开头
- 支持 inline keyboard 选择

---

## 十、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Channel 起步数 | 1 / 3 / 7 | **3**(CLI + HTTP + WebSocket) | 实施成本 + 覆盖核心 |
| Channel 扩展机制 | npm-style / Blueprint | **Blueprint**(§11) | Flue 模式优秀 |
| Gateway 进程结构 | 同进程 / 独立进程 | **同进程**(Phase 1-3),独立(Phase 4+) | 简单起步 |
| Profile 默认开 | 是 / 否 | **否**(default 单 profile)+ 可启用 | 简化起步 |
| Root 编辑全权 | 全权 / 限权 | **全权**(继承 v5) | v5 独立价值 |
| Audit log 范围 | 仅高危 / 全部 | **全部**(human + AI) | 信任 + 调试 |
| Undo 范围 | 任意 / 5 分钟 / 1 小时 | **5 分钟**(借 v5 §07) | 平衡 |
| Cross-channel continuity | 实施 / Phase 5 | **Phase 5** | 复杂 |

---

> 下一篇:[10_observability.md](./10_observability.md) — OpenTelemetry + LiveLog + Cost
