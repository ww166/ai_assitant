# 53 · A2A 集成(Agent2Agent Protocol)

> v7 first-class 集成 A2A(Google 主导的多 Agent 协议)。
> 参考:https://github.com/google/A2A + https://a2a-protocol.org

---

## 一、A2A 概览

### 1.1 A2A 是什么

A2A(Agent2Agent)是 Google 主导的开放协议,让不同框架、不同厂商的 Agent 互相通信。

**目标**:
- 打破 Agent 孤岛
- 复杂多 Agent 协作
- 保护 Agent 内部状态(opaque)
- 企业级安全

**核心特性**:
- JSON-RPC 2.0 over HTTP(S)
- Agent Card(能力发现)
- 同步 request/response
- 流式(SSE)
- 异步推送(push notifications)
- 富数据(text / files / structured JSON)

### 1.2 A2A vs MCP

| 维度 | MCP | A2A |
|------|-----|-----|
| 通信双方 | Agent ↔ Tool | Agent ↔ Agent |
| 主导方 | Anthropic | Google + IBM Research + 社区 |
| 状态 | Tool stateless | Agent opaque |
| 通信方式 | JSON-RPC 2.0 | JSON-RPC 2.0 |
| 用途 | LLM 调用工具 | Agent 协作 |

**关系**:**互补**,不竞争。
- A2A 解决 Agent 之间的协作
- MCP 解决 Agent 调用工具

---

## 二、A2A 核心概念

### 2.1 Agent Card

Agent Card 是 Agent 的"名片",描述其能力:

```json
{
  "name": "code-reviewer",
  "description": "Reviews code for security, style, and correctness",
  "url": "https://api.example.com/agents/code-reviewer",
  "version": "1.0.0",
  "capabilities": {
    "streaming": true,
    "pushNotifications": true,
    "stateTransitionHistory": false
  },
  "authentication": {
    "schemes": ["bearer"]
  },
  "defaultInputModes": ["text", "file"],
  "defaultOutputModes": ["text", "json"],
  "skills": [
    {
      "id": "security-audit",
      "name": "Security Audit",
      "description": "Identifies security vulnerabilities in code",
      "inputModes": ["text", "file"],
      "outputModes": ["text", "json"],
      "examples": [
        {
          "input": "Review src/auth.py for security issues",
          "output": "Found 2 issues: SQL injection in line 45, missing CSRF protection"
        }
      ]
    }
  ]
}
```

### 2.2 消息类型

```python
class A2AMessageType(str, Enum):
    """A2A 消息类型。"""
    
    # 标准消息
    TEXT = 'text'
    FILE = 'file'
    DATA = 'data'                                   # 结构化 JSON
    
    # 状态消息
    STATUS = 'status'                               # 任务状态
    ARTIFACT = 'artifact'                           # 产出物
    
    # 控制消息
    REQUEST = 'request'
    RESPONSE = 'response'
    CANCEL = 'cancel'
```

### 2.3 Task Lifecycle

```
submitted → working → input-required → completed
                          ↓
                      failed / canceled
```

---

## 三、v7 作为 A2A Server

### 3.1 暴露 v7 Agent 为 A2A

```python
class V7A2AServer:
    """v7 作为 A2A Server。"""
    
    def __init__(self, v7_kernel: Kernel):
        self.kernel = v7_kernel
        self.agent_card: AgentCard = self._build_agent_card()
    
    def _build_agent_card(self) -> AgentCard:
        """构建 Agent Card(从 v7 Profile 派生)。"""
        
        return AgentCard(
            name=self.kernel.config.name,
            description=self.kernel.config.description,
            url=self.kernel.config.url,
            version='7.0.0',
            capabilities=AgentCapabilities(
                streaming=True,
                pushNotifications=True,
                stateTransitionHistory=True,
            ),
            authentication=AuthenticationConfig(
                schemes=['bearer'],
            ),
            defaultInputModes=['text', 'file'],
            defaultOutputModes=['text', 'json'],
            skills=[
                Skill(
                    id=p.name,
                    name=p.display_name,
                    description=p.description,
                    inputModes=p.input_modes,
                    outputModes=p.output_modes,
                    examples=p.examples,
                )
                for p in self.kernel.profiles.values()
            ],
        )
    
    async def start(self, host: str = '0.0.0.0', port: int = 9000) -> None:
        """启动 A2A server。"""
        
        app = web.Application()
        
        # Agent Card endpoint(.well-known/agent.json)
        app.router.add_get('/.well-known/agent.json', self._handle_agent_card)
        
        # JSON-RPC endpoint
        app.router.add_post('/rpc', self._handle_jsonrpc)
        
        # SSE endpoint(streaming)
        app.router.add_get('/sse/{task_id}', self._handle_sse)
        
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host, port)
        await site.start()
    
    async def _handle_jsonrpc(self, request: Request) -> Response:
        """处理 JSON-RPC 请求。"""
        
        body = await request.json()
        
        # 验证
        if body.get('jsonrpc') != '2.0':
            return web.json_response(jsonrpc_error(-32600, 'invalid_request'))
        
        method = body['method']
        params = body.get('params', {})
        request_id = body.get('id')
        
        try:
            # 路由方法
            if method == 'tasks/send':
                result = await self._handle_tasks_send(params)
            elif method == 'tasks/get':
                result = await self._handle_tasks_get(params)
            elif method == 'tasks/cancel':
                result = await self._handle_tasks_cancel(params)
            elif method == 'tasks/sendSubscribe':
                return await self._handle_streaming(params)
            else:
                return web.json_response(jsonrpc_error(-32601, 'method_not_found', request_id))
            
            return web.json_response({
                'jsonrpc': '2.0',
                'id': request_id,
                'result': result,
            })
        
        except Exception as e:
            return web.json_response(jsonrpc_error(-32603, str(e), request_id))
    
    async def _handle_tasks_send(self, params: dict) -> dict:
        """处理 tasks/send(同步任务)。"""
        
        task_id = params['id']
        message = params['message']
        
        # 创建 v7 task
        goal = await self._message_to_goal(message)
        
        # 执行
        operation = await self.kernel.execute_goal(goal)
        
        # 返回结果
        return {
            'id': task_id,
            'status': 'completed',
            'artifacts': [
                {
                    'type': 'text',
                    'content': operation.output,
                },
            ],
        }
```

---

## 四、v7 作为 A2A Client

### 4.1 A2A Client

```python
class A2AClient:
    """v7 作为 A2A Client(调用其他 Agent)。"""
    
    def __init__(self, server_url: str, auth_token: str | None = None):
        self.server_url = server_url
        self.auth_token = auth_token
        self.agent_card: AgentCard | None = None
    
    async def initialize(self) -> AgentCard:
        """获取远端 Agent Card。"""
        
        async with aiohttp.ClientSession() as session:
            async with session.get(f'{self.server_url}/.well-known/agent.json') as resp:
                card_data = await resp.json()
                self.agent_card = AgentCard(**card_data)
        
        return self.agent_card
    
    async def send_task(
        self,
        task_id: str,
        message: A2AMessage,
        session_id: str | None = None,
    ) -> A2ATaskResponse:
        """发送任务(同步)。"""
        
        request = {
            'jsonrpc': '2.0',
            'id': 1,
            'method': 'tasks/send',
            'params': {
                'id': task_id,
                'message': message.to_dict(),
                'sessionId': session_id,
            },
        }
        
        headers = {}
        if self.auth_token:
            headers['Authorization'] = f'Bearer {self.auth_token}'
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f'{self.server_url}/rpc',
                json=request,
                headers=headers,
            ) as resp:
                response = await resp.json()
        
        if 'error' in response:
            raise A2AError(response['error'])
        
        return A2ATaskResponse(**response['result'])
    
    async def send_task_streaming(
        self,
        task_id: str,
        message: A2AMessage,
    ) -> AsyncIterator[A2AEvent]:
        """发送任务(流式,SSE)。"""
        
        request = {
            'jsonrpc': '2.0',
            'id': 1,
            'method': 'tasks/sendSubscribe',
            'params': {
                'id': task_id,
                'message': message.to_dict(),
            },
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f'{self.server_url}/rpc',
                json=request,
                headers={'Accept': 'text/event-stream'},
            ) as resp:
                async for line in resp.content:
                    if line.startswith(b'data:'):
                        event_data = json.loads(line[5:].decode())
                        yield A2AEvent(**event_data)
```

### 4.2 v7 Agent 集成远端 Agent

```python
class A2AAgentAdapter:
    """把远端 A2A Agent 包装为 v7 Agent。"""
    
    def __init__(self, server_url: str):
        self.client = A2AClient(server_url)
    
    async def register_as_v7_profile(self, registry: AgentRegistry) -> AgentProfile:
        """注册为 v7 Agent Profile。"""
        
        card = await self.client.initialize()
        
        # 创建 v7 Profile
        async def remote_agent_function(state: KernelState) -> Operation:
            # 调用远端
            message = A2AMessage(
                role='user',
                parts=[TextPart(text=state.current_query)],
            )
            
            response = await self.client.send_task(
                task_id=str(uuid4()),
                message=message,
                session_id=state.session.id,
            )
            
            # 转换响应
            return Operation(
                output=response.artifacts[0].content,
                cost_usd=compute_cost(response),     # 估算
                ...
            )
        
        profile = AgentProfile(
            name=f'remote_{card.name}',
            description=card.description,
            tools=[],                                # 远端 Agent 自己用 tool
            executor=remote_agent_function,
            source=ProfileSource.A2A_REMOTE,
            remote_agent_card=card,
        )
        
        await registry.register(profile)
        return profile
```

---

## 五、多 A2A Agent 协作

### 5.1 Orchestration via A2A

```python
class A2AOrchestrator:
    """v7 Orchestrator 通过 A2A 协调多 Agent。"""
    
    def __init__(self):
        self.clients: dict[str, A2AClient] = {}
    
    async def orchestrate(
        self,
        goal: Goal,
        agents: list[str],
    ) -> Goal:
        """编排多个 A2A Agent。"""
        
        # 1. 获取各 Agent 的 capability
        capabilities = {}
        for agent_url in agents:
            client = A2AClient(agent_url)
            card = await client.initialize()
            capabilities[agent_url] = card.skills
        
        # 2. 任务分配(可用 CNP)
        assignments = await self._assign_tasks(goal, capabilities)
        
        # 3. 并行执行(异步)
        tasks = []
        for assignment in assignments:
            client = self.clients[assignment.agent_url]
            tasks.append(client.send_task(
                task_id=assignment.task_id,
                message=assignment.message,
            ))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 4. 综合
        return await self._synthesize(goal, results)
```

---

## 六、v7 与 A2A 哲学集成

### 6.1 多 Agent 协作机制

| v7 机制 | A2A 对应 |
|--------|---------|
| Delegate | tasks/send(同步) |
| Kanban | tasks/send + polling |
| CNP | tasks/send + 选最低价 |
| Auction | 多 client tasks/send 竞标 |
| Consensus | 多次 tasks/send + majority vote |

### 6.2 不变量与 A2A

| v7 不变量 | A2A 实施 |
|----------|---------|
| I-3 可重放 | A2A 任务可重新发送 |
| I-6 OTel | 每个 A2A call emit span |
| I-7 结构化错误 | JSON-RPC error |
| I-10 无死锁 | A2A task timeout + recovery |
| I-11 无竞争 | A2A task lock(若必要) |

---

## 七、安全考虑

### 7.1 A2A 安全威胁

- 恶意 Agent(注入、执行恶意操作)
- 资源耗尽(DoS)
- 隐私泄露
- 通信拦截

### 7.2 v7 缓解

```python
class A2ASecurityPolicy:
    """v7 A2A 安全策略。"""
    
    # 1. Authentication
    require_authentication: bool = True
    auth_token_rotation_interval_hours: int = 24
    
    # 2. Authorization
    trusted_agent_urls: list[str] = []             # 白名单
    
    # 3. Rate limiting
    max_tasks_per_minute: int = 60
    
    # 4. Content validation
    validate_message_content: bool = True
    max_message_size_mb: int = 10
    
    # 5. Audit
    log_all_communications: bool = True
    
    # 6. Timeout
    task_timeout_seconds: int = 300
```

---

## 八、Push Notifications

### 8.1 异步推送

```python
class A2APushNotificationHandler:
    """处理 A2A push notifications。"""
    
    async def handle_push(self, event: A2AEvent) -> None:
        """处理推送事件。"""
        
        if event.kind == 'task.status_update':
            await self._update_task_status(event)
        
        elif event.kind == 'task.artifact_update':
            await self._handle_artifact(event)
        
        elif event.kind == 'task.failed':
            await self._handle_failure(event)
    
    async def register_webhook(
        self,
        agent_url: str,
        task_id: str,
        webhook_url: str,
    ) -> None:
        """注册 webhook。"""
        
        request = {
            'jsonrpc': '2.0',
            'method': 'tasks/pushNotification/set',
            'params': {
                'taskId': task_id,
                'webhookUrl': webhook_url,
                'authentication': {
                    'schemes': ['bearer'],
                },
            },
        }
        
        # 发送注册
        async with aiohttp.ClientSession() as session:
            await session.post(f'{agent_url}/rpc', json=request)
```

---

## 九、案例研究

### 9.1 案例:v7 调用 Google ADK Agent

```python
# v7 调用用 Google ADK 框架构建的 Agent

# 1. 配置远端 Agent
adk_client = A2AClient('https://adk-agent.example.com')
await adk_client.initialize()

# 2. 桥接为 v7 Profile
adapter = A2AAgentAdapter('https://adk-agent.example.com')
profile = await adapter.register_as_v7_profile(registry)

# 3. Orchestrator 用
async def research_workflow(ctx: RunContext, input: ResearchInput) -> ResearchOutput:
    # 调用远端 ADK Agent 做研究
    research = await ctx.harness.session('researcher').prompt(
        f"Research: {input.question}",
    )
    
    # 调用 v7 本地 Agent 总结
    summary = await ctx.harness.session('summarizer').prompt(
        f"Summarize: {research}",
    )
    
    return summary
```

### 9.2 案例:Claude Desktop 调用 v7

```
# 用户在 Claude Desktop 想用 v7 的代码生成

# v7 启动 A2A server
v7_server = V7A2AServer(kernel)
await v7_server.start()

# Claude Desktop 配置 ~/.config/claude/mcp_servers.json:
# {
#   "v7-a2a": {
#     "url": "http://localhost:9000"
#   }
# }

# Claude Desktop 自动发现 v7 的 Agent Card
# 显示可用 skills: code-generation, code-review, deployment
# 用户可让 Claude 调用 v7
```

---

## 十、与其他协议的关系

| 协议 | v7 支持 |
|------|---------|
| MCP | ✅ [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) |
| A2A | ✅ 本文 |
| ANP | ⚠️ P2 |
| OpenAPI | ✅ |
| gRPC | ⚠️ P1 |

---

## 十一、反思

**反思 1**:A2A 早期阶段
- 协议仍在演进
- v7 关注 capability 协商

**反思 2**:安全
- 远端 Agent 不信任
- v7 用白名单 + sandbox

**反思 3**:性能
- 多次 A2A call 慢
- v7 用 batch + cache

**反思 4**:Opus 兼容
- 不同框架可能不完全兼容
- v7 强制 capability 协商

---

> **下一篇**:[60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md) — Prompt 系统 v7