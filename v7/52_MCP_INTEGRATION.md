# 52 · MCP 集成(Model Context Protocol Integration)

> v7 first-class 集成 MCP(Anthropic 主导的标准协议)。
> 参考:https://modelcontextprotocol.io + https://github.com/modelcontextprotocol/modelcontextprotocol

---

## 一、MCP 概览

### 1.1 MCP 是什么

MCP(Model Context Protocol)是一个开放协议,标准化 LLM 应用与外部工具/数据源的通信。

**来源**:Anthropic 主导的开源项目,已被 OpenAI、Google 等采用。
**当前规范**:schema/2025-11-25/schema.ts(2025 年 11 月)

### 1.2 MCP 三类原语

| 原语 | 描述 | 控制方 |
|------|------|--------|
| **Resources** | 客户端可读的数据(文件、数据库记录、API 响应) | User/App |
| **Tools** | LLM 可调用的函数 | Model |
| **Prompts** | 预写模板(用户选择) | User |

### 1.3 MCP 通信

JSON-RPC 2.0 over:
- stdio(本地进程)
- HTTP + SSE(远程)

---

## 二、v7 MCP 集成架构

### 2.1 MCP Server 注册

```python
class MCPServerRegistry:
    """v7 MCP Server 注册表。"""
    
    def __init__(self):
        self.servers: dict[str, MCPServerConfig] = {}
    
    async def add_server(self, config: MCPServerConfig) -> None:
        """添加 MCP server。"""
        
        # 1. 验证
        await self._validate_server(config)
        
        # 2. 连接测试
        async with MCPClient(config) as client:
            await client.initialize()
            capabilities = await client.list_capabilities()
        
        # 3. 缓存能力
        config.cached_capabilities = capabilities
        
        # 4. 注册
        self.servers[config.name] = config
        
        log.info(f"MCP server {config.name} registered with {len(capabilities.tools)} tools")
```

### 2.2 MCP Client

```python
class MCPClient:
    """v7 MCP Client(基于 JSON-RPC)。"""
    
    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.session_id: str | None = None
        self.capabilities: MCPCapabilities | None = None
    
    async def __aenter__(self):
        # 连接(基于 transport)
        if self.config.transport == 'stdio':
            self.process = await asyncio.create_subprocess_exec(
                self.config.command,
                *self.config.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
            )
            self.transport = StdioTransport(self.process)
        
        elif self.config.transport == 'http':
            self.transport = HTTPTransport(self.config.url)
        
        # Initialize
        await self.initialize()
        return self
    
    async def initialize(self) -> MCPCapabilities:
        """MCP initialize handshake。"""
        
        response = await self.send_request('initialize', {
            'protocolVersion': '2025-11-25',
            'capabilities': {
                'roots': {'listChanged': False},
                'sampling': {},
            },
            'clientInfo': {
                'name': 'v7-agent',
                'version': '7.0.0',
            },
        })
        
        self.capabilities = MCPCapabilities(**response['capabilities'])
        self.session_id = response.get('sessionId')
        
        # Send initialized notification
        await self.send_notification('notifications/initialized')
        
        return self.capabilities
    
    async def list_tools(self) -> list[MCPTool]:
        """列出 tools。"""
        response = await self.send_request('tools/list', {})
        return [MCPTool(**t) for t in response['tools']]
    
    async def call_tool(
        self,
        name: str,
        arguments: dict,
    ) -> MCPToolResult:
        """调用 tool。"""
        
        response = await self.send_request('tools/call', {
            'name': name,
            'arguments': arguments,
        })
        
        return MCPToolResult(**response)
    
    async def list_resources(self) -> list[MCPResource]:
        """列出 resources。"""
        response = await self.send_request('resources/list', {})
        return [MCPResource(**r) for r in response['resources']]
    
    async def read_resource(self, uri: str) -> MCPResourceContent:
        """读取 resource。"""
        response = await self.send_request('resources/read', {'uri': uri})
        return MCPResourceContent(**response)
    
    async def list_prompts(self) -> list[MCPPrompt]:
        """列出 prompts。"""
        response = await self.send_request('prompts/list', {})
        return [MCPPrompt(**p) for p in response['prompts']]
    
    async def get_prompt(
        self,
        name: str,
        arguments: dict | None = None,
    ) -> MCPPromptResult:
        """获取 prompt template。"""
        response = await self.send_request('prompts/get', {
            'name': name,
            'arguments': arguments or {},
        })
        return MCPPromptResult(**response)
```

---

## 三、MCP Tool 桥接到 v7

### 3.1 MCP Tool → v7 Tool

```python
class MCPToolBridge:
    """v7 把 MCP tool 桥接为 v7 Tool。"""
    
    async def bridge_tool(self, mcp_tool: MCPTool, server_name: str) -> Tool:
        """把 MCP tool 转为 v7 Tool。"""
        
        # 1. 转换 schema
        v7_schema = convert_json_schema_to_pydantic(mcp_tool.inputSchema)
        
        # 2. 创建 v7 Tool
        async def tool_func(env: ToolEnv, **kwargs) -> ToolResult:
            # 调用 MCP tool
            client = await self.registry.get_client(server_name)
            
            try:
                mcp_result = await client.call_tool(mcp_tool.name, kwargs)
                
                # 转换结果
                return ToolResult(
                    success=not mcp_result.isError,
                    output=mcp_result.content,
                    error=mcp_result.error if mcp_result.isError else None,
                )
            except Exception as e:
                return ToolResult(success=False, error=str(e))
        
        # 3. 注册
        return Tool(
            name=f'mcp_{server_name}_{mcp_tool.name}',
            description=mcp_tool.description,
            schema=v7_schema,
            function=tool_func,
            risk_level=self._assess_risk(mcp_tool),
            source=ToolSource.MCP,
        )
    
    def _assess_risk(self, mcp_tool: MCPTool) -> RiskLevel:
        """评估 MCP tool 风险。"""
        
        # 启发式:看名字 / description 是否暗示危险操作
        dangerous_keywords = ['delete', 'remove', 'drop', 'destroy', 'send', 'transfer']
        
        if any(kw in mcp_tool.name.lower() for kw in dangerous_keywords):
            return RiskLevel.IRREVERSIBLE
        
        if any(kw in mcp_tool.description.lower() for kw in dangerous_keywords):
            return RiskLevel.HIGH
        
        return RiskLevel.LOW
```

### 3.2 MCP Resource → v7 Knowledge

```python
async def bridge_resource(self, mcp_resource: MCPResource, server_name: str) -> Knowledge:
    """把 MCP resource 转为 v7 Knowledge。"""
    
    client = await self.registry.get_client(server_name)
    content = await client.read_resource(mcp_resource.uri)
    
    return Knowledge(
        id=KnowledgeId(ulid()),
        uri=mcp_resource.uri,
        content=content.text or content.blob,
        mime_type=mcp_resource.mimeType,
        source=f'mcp:{server_name}',
        metadata={
            'name': mcp_resource.name,
            'description': mcp_resource.description,
        },
        retrieved_at=utcnow(),
    )
```

---

## 四、v7 作为 MCP Server

v7 也可以作为 MCP Server,让其他 LLM 应用使用 v7 的能力。

### 4.1 Server 实现

```python
class V7MCPServer:
    """v7 作为 MCP Server。"""
    
    def __init__(self, v7_kernel: Kernel):
        self.kernel = v7_kernel
        self.tools: list[MCPTool] = []
        self.resources: list[MCPResource] = []
        self.prompts: list[MCPPrompt] = []
    
    async def start(self, host: str = 'localhost', port: int = 8765) -> None:
        """启动 MCP server。"""
        
        # 注册 v7 能力
        self._register_tools()
        self._register_resources()
        self._register_prompts()
        
        # HTTP transport
        app = self._build_app()
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host, port)
        await site.start()
        
        log.info(f"v7 MCP Server started at {host}:{port}")
    
    def _register_tools(self) -> None:
        """注册 v7 工具为 MCP tools。"""
        
        for tool in self.kernel.tool_registry.list_tools():
            self.tools.append(MCPTool(
                name=tool.name,
                description=tool.description,
                inputSchema=convert_pydantic_to_json_schema(tool.schema),
            ))
    
    async def _handle_tools_call(self, request: dict) -> dict:
        """处理 tool call。"""
        
        tool_name = request['params']['name']
        arguments = request['params']['arguments']
        
        tool = self.kernel.tool_registry.get(tool_name)
        
        # 创建 ToolEnv
        env = ToolEnv(session=self.kernel.current_session)
        
        # 调用
        result = await tool.function(env, **arguments)
        
        return {
            'content': [
                {
                    'type': 'text',
                    'text': str(result.output),
                },
            ],
            'isError': not result.success,
        }
```

---

## 五、MCP 与 v7 哲学

### 5.1 Footprint Ladder(哲学 6)

MCP server 在第 5 阶 ladder:
```
1. 扩展现有代码
2. CLI 命令 + skill
3. Service-gated tool
4. Plugin
5. MCP server  ← MCP 在这
6. New core tool
```

### 5.2 I-4 Cache Sacred

MCP tool descriptions 进 system prompt(若 L1 loaded),需要缓存友好:

```python
# v7 MCP tool description 注入 system prompt 时
# 保持 byte-stable(添加 / 删除 MCP server 都在下一 session)
def add_mcp_server(self, config: MCPServerConfig) -> None:
    # 当前 session 不立即生效
    self.servers[config.name] = config
    self.cache_dirty = True  # 下一 session 重建 system prompt
```

### 5.3 I-6 OTel

每个 MCP call 自动 emit OTel span:

```python
async def call_tool_with_telemetry(self, name: str, args: dict) -> MCPToolResult:
    with tracer.start_as_current_span(f'mcp.tool.{name}', attributes={
        'mcp.server': self.config.name,
        'mcp.tool': name,
        'mcp.args.size': len(json.dumps(args)),
    }) as span:
        try:
            result = await self.call_tool(name, args)
            span.set_attribute('mcp.success', not result.isError)
            return result
        except Exception as e:
            span.record_exception(e)
            raise
```

---

## 六、安全考虑

### 6.1 MCP Server 风险

- 任意代码执行(stdio transport)
- 数据外泄(http transport)
- Tool 输出未验证

### 6.2 v7 缓解

```python
class MCPSecurityPolicy:
    """v7 MCP 安全策略。"""
    
    # 1. Server 沙箱
    sandbox_required: bool = True
    
    # 2. Tool 输出验证
    validate_tool_output: bool = True
    
    # 3. Resource 内容大小限制
    max_resource_size_mb: int = 10
    
    # 4. Network egress 限制
    allowed_domains: list[str] | None = None
    
    # 5. 权限审计
    log_all_calls: bool = True
    
    # 6. 危险操作需用户确认
    dangerous_ops_require_approval: bool = True
```

### 6.3 用户确认

```python
async def call_dangerous_mcp_tool(
    self,
    server: str,
    tool: str,
    args: dict,
) -> MCPToolResult:
    """危险 MCP tool 需用户确认。"""
    
    if self._is_dangerous(server, tool):
        approved = await ask_user(
            f"MCP tool {server}.{tool} is potentially dangerous. "
            f"Approve?\nArgs: {args}",
        )
        if not approved:
            raise PermissionDeniedError(...)
    
    return await self.call_tool(tool, args)
```

---

## 七、MCP 兼容工具列表(v7 内置)

| MCP Server | 描述 | 用途 |
|-----------|------|------|
| `@modelcontextprotocol/server-filesystem` | 文件系统 | 文件操作 |
| `@modelcontextprotocol/server-git` | Git | 版本控制 |
| `@modelcontextprotocol/server-github` | GitHub | Issue / PR |
| `@modelcontextprotocol/server-postgres` | PostgreSQL | 数据库 |
| `@modelcontextprotocol/server-sqlite` | SQLite | 嵌入式数据库 |
| `@modelcontextprotocol/server-puppeteer` | Puppeteer | 浏览器自动化 |
| `@modelcontextprotocol/server-slack` | Slack | 消息 |
| `@modelcontextprotocol/server-google-maps` | Maps | 地理 |

---

## 八、案例研究

### 8.1 案例:v7 用 GitHub MCP Server

```python
# 1. 注册 GitHub MCP
github_config = MCPServerConfig(
    name='github',
    transport='stdio',
    command='npx',
    args=['-y', '@modelcontextprotocol/server-github'],
    env={'GITHUB_TOKEN': os.environ['GITHUB_TOKEN']},
)

await mcp_registry.add_server(github_config)

# 2. 桥接 tools 到 v7
for mcp_tool in await mcp_registry.list_tools('github'):
    v7_tool = await mcp_bridge.bridge_tool(mcp_tool, 'github')
    tool_registry.register(v7_tool)

# 3. Agent 使用
agent_prompt = """
使用 GitHub MCP 工具:
- mcp_github_create_issue: 创建 issue
- mcp_github_list_prs: 列出 PR
- mcp_github_get_file: 获取文件

请帮我查看 PR #123 并给出代码 review。
"""

result = await agent.execute(agent_prompt)
# Agent 自动调用 mcp_github_get_file, mcp_github_list_prs 等
```

### 8.2 案例:v7 作为 MCP Server

```python
# 启动 v7 MCP server,让 Claude Desktop 用 v7 工具
v7_server = V7MCPServer(kernel)
await v7_server.start()

# 在 Claude Desktop 配置:
# mcpServers:
#   v7:
#     url: http://localhost:8765

# 现在 Claude Desktop 可以调用 v7 工具
```

---

## 九、与其他协议的关系

| 协议 | v7 支持 |
|------|---------|
| **MCP** (Model Context Protocol) | ✅ first-class |
| **A2A** (Agent2Agent) | ✅ first-class |
| **ANP** (Agent Network Protocol) | ⚠️ P2 |
| **OpenAPI** | ✅ REST API |
| **WebSocket** | ✅ Channel adapter |
| **JSON-RPC** | ✅ MCP 用 |

---

## 十、反思

**反思 1**:MCP 版本演进
- schema/2025-11-25 之后可能变
- v7 用 capability 协商

**反思 2**:MCP 性能
- 每个 MCP call 是 IPC / 网络
- v7 用 batch + cache 优化

**反思 3**:安全性
- MCP server 是 arbitrary code execution
- v7 用 sandbox + 白名单

**反思 4**:与 A2A 关系
- MCP:Agent ↔ Tool
- A2A:Agent ↔ Agent
- v7 同时支持,详见 [53_A2A_INTEGRATION.md](./53_A2A_INTEGRATION.md)

---

> **下一篇**:[53_A2A_INTEGRATION.md](./53_A2A_INTEGRATION.md) — A2A 集成