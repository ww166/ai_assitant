# 92 · Human Channels v7

> v7 Human Channels = 17 channel + Gateway + Profile + Cross-channel continuity。

---

## 一、Channel Adapter

### 1.1 接口

```python
class ChannelAdapter(Protocol):
    """v7 Channel Adapter。"""
    
    async def connect(self) -> None: ...
    async def disconnect(self) -> None: ...
    async def send(self, message: ChannelMessage) -> None: ...
    async def receive(self) -> AsyncIterator[ChannelMessage]: ...
    async def subscribe(self, event_type: str, handler: Callable) -> None: ...

class ChannelMessage(BaseModel):
    """v7 Channel Message。"""
    
    id: str
    channel: str
    sender: ComponentId
    recipient: ComponentId
    content: str | dict
    
    # Metadata
    timestamp: datetime
    thread_id: str | None
    reply_to: str | None
    
    # v7
    attachments: list[AttachmentRef]
    interactive: bool                              # 是否有 UI 元素
```

### 1.2 17 Channel 计划

| Channel | 类型 | 用途 |
|---------|------|------|
| **CLI** | 本地 | 默认 |
| **TUI** | 本地 | 终端 UI |
| **HTTP** | 远程 | REST API |
| **WebSocket** | 远程 | 实时 |
| **SSE** | 远程 | Server-Sent Events |
| **Slack** | 第三方 | 团队协作 |
| **Discord** | 第三方 | 社区 |
| **Telegram** | 第三方 | 个人 |
| **WhatsApp** | 第三方 | 个人 |
| **Email** | 异步 | 邮件 |
| **SMS** | 异步 | 短信 |
| **Voice** | 实时 | 电话(via Twilio) |
| **Web** | 浏览器 | React/Vue 前端 |
| **Mobile** | 移动 | iOS/Android |
| **MCP** | 协议 | Model Context Protocol |
| **A2A** | 协议 | Agent2Agent |
| **Stdout** | 本地 | 日志输出 |

---

## 二、各 Channel 实现

### 2.1 CLI Channel

```python
class CLIChannel(ChannelAdapter):
    """v7 CLI Channel。"""
    
    async def connect(self) -> None:
        # No-op
        pass
    
    async def send(self, message: ChannelMessage) -> None:
        # 格式化输出
        formatted = self._format(message.content)
        print(formatted)
    
    async def receive(self) -> AsyncIterator[ChannelMessage]:
        # 读取 stdin
        while True:
            line = await self._readline()
            yield ChannelMessage(
                content=line,
                sender='user',
                timestamp=utcnow(),
            )
```

### 2.2 Slack Channel

```python
class SlackChannel(ChannelAdapter):
    """v7 Slack Channel。"""
    
    def __init__(self, bot_token: str, signing_secret: str):
        self.client = WebClient(token=bot_token)
        self.signing_secret = signing_secret
    
    async def connect(self) -> None:
        # 用 Socket Mode
        self.socket_client = SocketModeClient(
            app_token=self.app_token,
            web_client=self.client,
        )
        await self.socket_client.connect()
    
    async def send(self, message: ChannelMessage) -> None:
        await self.client.chat_postMessage(
            channel=message.recipient,
            text=message.content,
            blocks=self._format_blocks(message),
        )
    
    async def receive(self) -> AsyncIterator[ChannelMessage]:
        # 监听 Slack events
        async for event in self.socket_client.events:
            if event.type == 'message':
                yield ChannelMessage(
                    content=event.text,
                    sender=event.user,
                    timestamp=utcfromtimestamp(float(event.ts)),
                )
```

### 2.3 HTTP Channel

```python
class HTTPChannel(ChannelAdapter):
    """v7 HTTP Channel(REST API)。"""
    
    def __init__(self, host: str, port: int):
        self.app = web.Application()
        self._setup_routes()
    
    def _setup_routes(self) -> None:
        self.app.router.add_post('/messages', self._handle_post)
        self.app.router.add_get('/messages/{id}', self._handle_get)
        self.app.router.add_get('/stream', self._handle_stream)
    
    async def _handle_post(self, request: Request) -> Response:
        """接收消息。"""
        data = await request.json()
        message = ChannelMessage(**data)
        await self._dispatch(message)
        return web.json_response({'status': 'ok'})
    
    async def _handle_stream(self, request: Request) -> Response:
        """SSE 流。"""
        response = web.StreamResponse(
            headers={'Content-Type': 'text/event-stream'},
        )
        await response.prepare(request)
        
        async for msg in self._message_stream():
            await response.write(f'data: {msg.json()}\n\n'.encode())
        
        return response
```

---

## 三、Gateway

### 3.1 Gateway 架构

```
[Channel A] ─┐
[Channel B] ─┤
[Channel C] ─┼──> [Gateway] ──> [SessionRouter] ──> [Harness]
[Channel D] ─┤
[Channel E] ─┘
```

### 3.2 SessionRouter

```python
class SessionRouter:
    """v7 Session 路由器。"""
    
    def __init__(self, harness: Harness):
        self.harness = harness
        self.routing_rules: list[RoutingRule] = []
    
    async def route_message(
        self,
        message: ChannelMessage,
    ) -> Session:
        """根据消息路由到 session。"""
        
        # 1. 应用 routing rules
        for rule in self.routing_rules:
            if rule.matches(message):
                return await self._apply_rule(message, rule)
        
        # 2. 默认:基于 thread_id 找 session
        if message.thread_id:
            session = await self.harness.find_session_by_thread(message.thread_id)
            if session:
                return session
        
        # 3. 找不到 → 创建新 session
        return await self.harness.create_session(
            name=f'channel-{message.channel}-{message.sender}',
        )
    
    def add_rule(self, rule: RoutingRule) -> None:
        """添加 routing rule。"""
        self.routing_rules.append(rule)

class RoutingRule(BaseModel):
    """v7 Routing 规则。"""
    
    condition: str                                   # 表达式
    target_session: str | None                      # session 名
    target_user: str | None
    priority: int = 0
```

---

## 四、Cross-Channel Continuity

### 4.1 跨 Channel 会话保持

```python
class CrossChannelSession:
    """v7 跨 Channel 会话。"""
    
    async def migrate(
        self,
        session: Session,
        from_channel: ChannelAdapter,
        to_channel: ChannelAdapter,
    ) -> Session:
        """跨 channel 迁移会话。"""
        
        # 1. 保存当前状态
        await session.save_state()
        
        # 2. 通知 from channel: 会话将迁移
        await from_channel.send(ChannelMessage(
            content='会话正在迁移,请在新 channel 继续',
            channel=from_channel.name,
        ))
        
        # 3. 在 to channel 创建链接
        await to_channel.send(ChannelMessage(
            content=f'继续会话: <session_link>{session.id}</session_link>',
            channel=to_channel.name,
            interactive=True,
        ))
        
        # 4. 更新 routing
        session.primary_channel = to_channel.name
        
        return session
```

### 4.2 Unified Inbox

```python
class UnifiedInbox:
    """v7 统一收件箱(汇总所有 channel)。"""
    
    async def fetch_all(
        self,
        user_id: str,
        since: datetime,
    ) -> list[ChannelMessage]:
        """从所有 channel 拉取消息。"""
        
        all_messages = []
        
        for channel in self.channels.values():
            try:
                messages = await channel.fetch(user_id, since)
                all_messages.extend(messages)
            except Exception as e:
                log.warning(f'channel {channel.name} fetch failed: {e}')
        
        # 按时间排序
        all_messages.sort(key=lambda m: m.timestamp, reverse=True)
        
        return all_messages
```

---

## 五、Steering / 中断

### 5.1 Steering 协议(借 Claude Code)

```python
class SteeringProtocol:
    """v7 Steering 协议(用户在执行中引导)。"""
    
    async def steer(
        self,
        session: Session,
        steering: SteeringMessage,
    ) -> None:
        """应用 steering。"""
        
        # 1. 暂停当前 execution
        await session.pause_current_operation()
        
        # 2. 应用 steering
        if steering.kind == 'change_direction':
            # 改变方向
            await session.add_user_message(steering.content)
        
        elif steering.kind == 'abort':
            # 中止
            await session.abort()
        
        elif steering.kind == 'inject_constraint':
            # 注入约束
            constraint = Constraint(
                description=steering.content,
                source=ConstraintSource(kind='user_stated', speaker='user'),
                provenance='user',
                pinned=True,
            )
            await session.constraint_store.add(constraint)
            # I-12 propagation
            await propagate_constraints(ConstraintChange(constraint))
        
        # 3. 恢复执行
        await session.resume()
```

---

## 六、Profile + Channel

```python
class UserProfile(BaseModel):
    """v7 User Profile。"""
    
    user_id: UserId
    name: str
    
    # 偏好 channel
    preferred_channel: str
    enabled_channels: list[str]
    
    # 偏好设置
    language: str = 'en'
    timezone: str = 'UTC'
    notification_level: Literal['all', 'important', 'critical', 'none']
    
    # 权限
    permissions: set[Permission]
    
    # 持久化偏好
    persistent_beliefs: set[BeliefId]              # 跨 session 保留
    persistent_constraints: set[ConstraintId]       # 跨 session 保留
```

---

## 七、Platform 特定礼仪

### 7.1 Slack 礼仪

```python
SLACK_ETIQUETTE = {
    'max_message_length': 4000,
    'use_blocks_for_rich': True,
    'thread_for_long': True,
    'mention_required': True,
    'response_format': 'slack_blocks',
}
```

### 7.2 Email 礼仪

```python
EMAIL_ETIQUETTE = {
    'subject_required': True,
    'max_subject_length': 100,
    'use_html': False,
    'include_footer': True,
    'reply_within_thread': True,
}
```

---

## 八、案例研究

### 8.1 案例:Slack → CLI 切换

```
User in Slack: "继续上次对话"

1. Slack channel 接收消息
2. SessionRouter 找到对应 session
3. Session 在新 channel (CLI) 恢复
4. CLI 显示 "继续 Slack 上的对话"
```

### 8.2 案例:WebSocket 实时流

```javascript
// Browser client
const ws = new WebSocket('wss://v7.ai/stream');

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === 'tool_call') {
        showToolCall(message);
    } else if (message.type === 'observation') {
        showObservation(message);
    }
};
```

---

## 九、反思

**反思 1**:Channel 数量
- 17 种可能过多
- v7 默认 4-5 种

**反思 2**:跨 Channel 一致性
- 不同 channel 表达不同
- v7 用统一 envelope

**反思 3**:用户偏好
- 用户偏好多变
- v7 用 Profile + 自适应

**反思 4**:隐私
- Channel 平台隐私策略不同
- v7 提示用户

---

> **下一篇**:[93_BLUEPRINT_ECOSYSTEM.md](./93_BLUEPRINT_ECOSYSTEM.md) — Blueprint Ecosystem