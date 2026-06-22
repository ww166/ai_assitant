# 50 · Tool 系统 v7(Tool System)

> v7 Tool 系统 = 工具定义 + 生命周期 + 权限 + Footprint Ladder。

---

## 一、Tool 定义

### 1.1 Tool Schema

```python
@dataclass
class Tool:
    """v7 Tool 定义。"""
    
    name: str                                       # 唯一名
    description: str                                # 自然语言描述
    parameters: dict                                # JSON Schema
    
    # 实现
    function: Callable[..., ToolResult]
    
    # 元数据
    category: ToolCategory
    risk_level: RiskLevel                           # read | local_write | remote_write | irreversible
    requires_approval: bool = False
    
    # 来源
    source: ToolSource                              # built-in / plugin / mcp / skill
    
    # 统计
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    avg_duration_seconds: float = 0.0
    
    # 配置
    timeout_seconds: int = 60
    retry_strategy: RetryStrategy | None = None
    
    # 缓存
    cacheable: bool = False
    cache_ttl_seconds: int = 300

class ToolCategory(str, Enum):
    """v7 Tool 分类。"""
    READ = 'read'
    WRITE = 'write'
    EXECUTE = 'execute'
    SEARCH = 'search'
    TRANSFORM = 'transform'
    COMMUNICATE = 'communicate'
    ADMIN = 'admin'
```

### 1.2 Tool Env

```python
@dataclass
class ToolEnv:
    """v7 Tool 执行环境。"""
    
    session: Session
    harness: Harness
    
    # 上下文
    user_id: str
    working_directory: str
    env_vars: dict
    
    # 权限(动态)
    permissions: set[Permission]
    
    # 监控
    tracer: OTelTracer
    metrics_collector: MetricsCollector
    
    # 安全
    secret_resolver: SecretResolver
    sanitizer: InputSanitizer
```

---

## 二、Tool 执行

### 2.1 执行流程

```python
class ToolExecutor:
    """v7 Tool 执行器。"""
    
    async def execute(
        self,
        tool: Tool,
        env: ToolEnv,
        **kwargs,
    ) -> ToolResult:
        """执行 tool。"""
        
        # 1. 权限检查
        if not self._check_permission(tool, env):
            raise PermissionDeniedError(
                code='PERMISSION_DENIED',
                details={'tool': tool.name, 'required': tool.required_permissions},
            )
        
        # 2. 输入验证 + sanitize
        try:
            validated = validate_arguments(tool.parameters, kwargs)
        except ValidationError as e:
            raise SchemaValidationError(...)
        
        sanitized = env.sanitizer.sanitize(validated)
        
        # 3. 用户批准(若是 required_approval)
        if tool.requires_approval and not env.session.approved_tools.get(tool.name):
            approved = await ask_user(f'Approve tool {tool.name}? Args: {sanitized}')
            if not approved:
                raise PermissionDeniedError(...)
        
        # 4. 执行(带 OTel)
        with env.tracer.start_as_current_span(f'v7.tool.{tool.name}') as span:
            span.set_attribute('tool.name', tool.name)
            span.set_attribute('tool.args.size', len(json.dumps(sanitized)))
            
            try:
                # 超时
                result = await asyncio.wait_for(
                    tool.function(env, **sanitized),
                    timeout=tool.timeout_seconds,
                )
                
                # 5. 输出验证
                if not isinstance(result, ToolResult):
                    result = ToolResult(success=True, output=result)
                
                # 6. 记录统计
                tool.usage_count += 1
                if result.success:
                    tool.success_count += 1
                
                return result
            
            except asyncio.TimeoutError:
                tool.failure_count += 1
                raise TimeoutError(...)
            
            except Exception as e:
                tool.failure_count += 1
                span.record_exception(e)
                raise ToolExecutionError(...)
```

### 2.2 缓存

```python
class ToolCache:
    """v7 Tool 结果缓存。"""
    
    def __init__(self, max_size: int = 1000):
        self.cache = LRUCache(maxsize=max_size)
    
    def get(self, tool: str, args_hash: str) -> ToolResult | None:
        return self.cache.get(f'{tool}:{args_hash}')
    
    def put(self, tool: str, args_hash: str, result: ToolResult) -> None:
        if result.success:
            self.cache[f'{tool}:{args_hash}'] = result
```

---

## 三、Footprint Ladder(哲学 6)

### 3.1 6 阶阶梯

```python
class FootprintLadder:
    """v7 Footprint Ladder。"""
    
    LEVELS = [
        (1, 'extend_existing_code', '0 new surface'),
        (2, 'cli_command_skill', '0 model-tool footprint'),
        (3, 'service_gated_tool', 'gated by config'),
        (4, 'plugin', 'user-level discovery'),
        (5, 'mcp_server', 'catalog-level'),
        (6, 'new_core_tool', 'last resort'),
    ]
    
    async def decide_footprint(self, feature: Feature) -> int:
        """决定新功能应放哪一级。"""
        
        # 启发式
        if feature.is_user_facing and feature.frequency == 'high':
            return 3                                # service-gated
        if feature.is_extension_of_existing:
            return 1                                # extend existing
        if feature.affects_multiple_users:
            return 5                                # MCP server
        return 6                                    # core tool
    
    def validate(self, proposed_change: CodeChange) -> ValidationResult:
        """校验 PR 是否违反 ladder。"""
        
        if proposed_change.adds_core_tool:
            # 必须证明无其他选项
            if not proposed_change.justification:
                return ValidationResult.fail(
                    'must justify core tool addition over higher ladder levels',
                )
        
        return ValidationResult.ok()
```

---

## 四、权限模型

### 4.1 权限层级

```python
class Permission(str, Enum):
    """v7 权限。"""
    
    FILE_READ = 'file.read'
    FILE_WRITE_LOCAL = 'file.write.local'
    FILE_WRITE_REMOTE = 'file.write.remote'
    BASH_READ = 'bash.read'
    BASH_WRITE = 'bash.write'
    BASH_IRREVERSIBLE = 'bash.irreversible'        # rm, dd
    NETWORK_EGRESS = 'network.egress'
    SECRET_READ = 'secret.read'
    SYSTEM_CONFIG = 'system.config'
    USER_DATA_READ = 'user_data.read'
    USER_DATA_WRITE = 'user_data.write'

class ToolPermissionChecker:
    """v7 工具权限检查器。"""
    
    async def check(
        self,
        tool: Tool,
        env: ToolEnv,
        required: set[Permission],
    ) -> bool:
        """检查权限。"""
        
        # 1. 基础权限
        if not required.issubset(env.permissions):
            return False
        
        # 2. 风险升级
        if tool.risk_level == RiskLevel.IRREVERSIBLE:
            # 需要二次确认
            if env.session.last_approval_for(tool.name) < now - timedelta(minutes=5):
                return False
        
        return True
```

---

## 五、Built-in Tools(v7 默认)

### 5.1 核心 7 个

```python
BUILTIN_TOOLS = [
    Tool(
        name='Read',
        description='Read a file from the local filesystem.',
        parameters={
            'type': 'object',
            'properties': {
                'file_path': {'type': 'string', 'description': 'Absolute path'},
                'limit': {'type': 'integer', 'description': 'Max lines'},
                'offset': {'type': 'integer', 'description': 'Start line'},
            },
            'required': ['file_path'],
        },
        risk_level=RiskLevel.READ,
        category=ToolCategory.READ,
    ),
    Tool(
        name='Write',
        description='Write a file to the local filesystem.',
        parameters={
            'type': 'object',
            'properties': {
                'file_path': {'type': 'string'},
                'content': {'type': 'string'},
            },
            'required': ['file_path', 'content'],
        },
        risk_level=RiskLevel.LOCAL_WRITE,
        category=ToolCategory.WRITE,
    ),
    Tool(
        name='Edit',
        description='Edit a file by replacing strings.',
        parameters={
            'type': 'object',
            'properties': {
                'file_path': {'type': 'string'},
                'old_string': {'type': 'string'},
                'new_string': {'type': 'string'},
            },
            'required': ['file_path', 'old_string', 'new_string'],
        },
        risk_level=RiskLevel.LOCAL_WRITE,
        category=ToolCategory.WRITE,
    ),
    Tool(
        name='Bash',
        description='Execute a bash command.',
        parameters={
            'type': 'object',
            'properties': {
                'command': {'type': 'string'},
                'timeout': {'type': 'integer', 'default': 30000},
            },
            'required': ['command'],
        },
        risk_level=RiskLevel.REMOTE_WRITE,           # 可升级到 IRREVERSIBLE
        category=ToolCategory.EXECUTE,
        requires_approval=True,                       # 默认需确认
    ),
    Tool(
        name='Grep',
        description='Search file contents with regex.',
        parameters={
            'type': 'object',
            'properties': {
                'pattern': {'type': 'string'},
                'path': {'type': 'string'},
                'output_mode': {'type': 'enum', 'enum': ['content', 'files_with_matches', 'count']},
            },
            'required': ['pattern'],
        },
        risk_level=RiskLevel.READ,
        category=ToolCategory.SEARCH,
    ),
    Tool(
        name='Glob',
        description='Find files by glob pattern.',
        parameters={
            'type': 'object',
            'properties': {
                'pattern': {'type': 'string'},
            },
            'required': ['pattern'],
        },
        risk_level=RiskLevel.READ,
        category=ToolCategory.SEARCH,
    ),
    Tool(
        name='Task',
        description='Launch a subagent (delegate).',
        parameters={
            'type': 'object',
            'properties': {
                'prompt': {'type': 'string'},
                'description': {'type': 'string'},
                'subagent_type': {'type': 'string'},
            },
            'required': ['prompt', 'description', 'subagent_type'],
        },
        risk_level=RiskLevel.READ,
        category=ToolCategory.EXECUTE,
    ),
]
```

---

## 六、Plugin 系统

详见 [50_TOOL_SYSTEM.md §Plugin](#) — 详见下文:

```python
class Plugin:
    """v7 Plugin(借 Hermes)。"""
    
    name: str
    version: str
    description: str
    
    # Lifecycle hooks
    on_load: Callable | None
    on_unload: Callable | None
    
    # 6 个 hook(借 Hermes)
    @property
    def hooks(self) -> dict[str, Callable]:
        return {
            'pre_tool_call': self.pre_tool_call,
            'post_tool_call': self.post_tool_call,
            'pre_llm_call': self.pre_llm_call,
            'post_llm_call': self.post_llm_call,
            'pre_compaction': self.pre_compaction,
            'post_compaction': self.post_compaction,
        }
    
    # 资源
    tools: list[Tool] = []
    skills: list[Skill] = []
    constraints: list[Constraint] = []
    
    # 元数据
    author: str
    license: str
```

### 6.1 Plugin 约束

```python
class PluginConstraints:
    """v7 Plugin 约束(借 Hermes)。"""
    
    # Plugin MUST NOT 修改 core
    CANNOT_MODIFY_CORE = True
    
    # Plugin MUST 提供 hash
    REQUIRES_HASH = True
    
    # Plugin MUST 沙箱隔离
    REQUIRES_SANDBOX = True
```

---

## 七、Service-Gated Tools

```python
class ServiceGatedTool:
    """v7 Service-Gated Tool(借 Hermes)。"""
    
    def __init__(self, tool: Tool, config_key: str):
        self.tool = tool
        self.config_key = config_key
    
    def is_available(self, env: ToolEnv) -> bool:
        """检查是否启用。"""
        return env.harness.config.get(self.config_key, False)
    
    def should_appear_in_prompt(self, env: ToolEnv) -> bool:
        """决定是否出现在 system prompt。"""
        return self.is_available(env)
```

示例:Github API tool 仅在配置了 GITHUB_TOKEN 时才出现。

---

## 八、Tool 测试

```python
def test_tool_basic(tool: Tool) -> None:
    """测试 tool 基本工作。"""
    
    env = create_test_env()
    result = await tool.execute(env, **valid_args)
    
    assert result.success is True
    assert result.output is not None

def test_tool_validation(tool: Tool) -> None:
    """测试 tool 验证。"""
    
    env = create_test_env()
    with pytest.raises(SchemaValidationError):
        await tool.execute(env, **invalid_args)

def test_tool_permission(tool: Tool) -> None:
    """测试 tool 权限。"""
    
    env = create_test_env_without_permissions()
    with pytest.raises(PermissionDeniedError):
        await tool.execute(env, **valid_args)

def test_tool_timeout(tool: Tool) -> None:
    """测试 tool 超时。"""
    
    env = create_test_env()
    with pytest.raises(TimeoutError):
        await tool.execute(env, **slow_args)
```

---

## 九、Tool Dashboard

```python
class ToolDashboard:
    """v7 Tool 仪表板。"""
    
    async def metrics(self) -> ToolMetrics:
        return ToolMetrics(
            total_tools=len(self.registry),
            most_used=await self.top_tools(k=10),
            success_rate_by_tool=await self.success_rates(),
            avg_duration_by_tool=await self.avg_durations(),
            failure_rate_alerts=await self.failure_alerts(),
        )
```

---

## 十、案例研究

### 10.1 案例:自定义工具

```python
custom_tool = Tool(
    name='DeployToStaging',
    description='Deploy the current branch to staging environment.',
    parameters={
        'type': 'object',
        'properties': {
            'branch': {'type': 'string'},
            'commit_sha': {'type': 'string'},
        },
        'required': ['branch', 'commit_sha'],
    },
    function=deploy_to_staging,
    risk_level=RiskLevel.REMOTE_WRITE,
    category=ToolCategory.EXECUTE,
    requires_approval=True,
    timeout_seconds=300,
    source=ToolSource.PLUGIN,
)
```

### 10.2 案例:MCP Tool 桥接

```python
# 详见 [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md)
mcp_tool = await mcp_bridge.bridge_tool(
    mcp_tool=mcp_tool_def,
    server_name='github',
)

# 注册到 v7 tool registry
tool_registry.register(mcp_tool)
```

---

## 十一、与其他不变量集成

| 不变量 | Tool 关系 |
|--------|----------|
| I-5 Adapter | Tool 通过 Adapter |
| I-6 OTel | 每次 tool call 自动 span |
| I-7 Structured | Tool error 是 V7Error |

---

## 十二、反思

**反思 1**:Tool 数量
- 太多 = 难选,太少 = 不够用
- v7 默认 7 + plugin + MCP

**反思 2**:权限粒度
- 太粗 = 安全漏洞
- 太细 = 难配置
- v7 10 层级

**反思 3**:Tool 失败
- Tool 失败必须有结构化错误
- v7 用 V7Error

**反思 4**:Tool 可发现性
- LLM 必须能选对 tool
- v7 描述清晰 + examples

---

> **下一篇**:[51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md) — Skill 系统