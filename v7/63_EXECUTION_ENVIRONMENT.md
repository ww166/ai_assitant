# 63 · Execution Environment v7

> v7 执行环境 = Sandbox + Tool + Resource + Profile 综合管理。

---

## 一、Execution Environment 架构

```
┌─────────────────────────────────────────────────┐
│           v7 Execution Environment                │
│                                                   │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│   │ Sandbox  │  │  Tools   │  │ Resources│       │
│   │ (隔离)   │  │(可调用)  │  │(限制)    │       │
│   └──────────┘  └──────────┘  └──────────┘       │
│                                                   │
│   ┌──────────────────────────────────────────┐  │
│   │   Environment Manager                    │  │
│   │   - 创建/销毁 Sandbox                    │  │
│   │   - 注入 Tool                             │  │
│   │   - 应用 Resource Limits                  │  │
│   │   - 监控 + 日志                            │  │
│   └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

---

## 二、Environment Manager

### 2.1 核心接口

```python
class ExecutionEnvironment(BaseModel):
    """v7 Execution Environment。"""
    
    id: EnvironmentId
    profile: EnvironmentProfile
    
    # 子组件
    sandbox: SandboxInstance | None = None
    tools: dict[str, Tool] = {}
    resources: ResourceSpec
    
    # 状态
    status: Literal['provisioning', 'ready', 'executing', 'destroyed']
    
    # 时间
    created_at: datetime
    last_used_at: datetime
    destroyed_at: datetime | None
    
    # 元数据
    labels: dict = {}

class EnvironmentProfile(BaseModel):
    """v7 Environment Profile。"""
    
    name: str
    description: str
    
    # 镜像
    image: str | None
    
    # 预装工具
    preset_tools: list[str]                       # 工具名列表
    preset_skills: list[str]                      # Skill 名列表
    
    # 资源
    resources: ResourceSpec
    
    # 隔离
    isolation: Literal['none', 'process', 'container', 'vm']
    
    # 环境变量
    env_vars: dict = {}
    
    # 元数据
    version: int
    tags: list[str] = []
```

### 2.2 Environment Factory

```python
class EnvironmentFactory:
    """v7 Environment Factory。"""
    
    def __init__(self, sandbox_adapter: SandboxAdapter, tool_registry: ToolRegistry):
        self.sandbox_adapter = sandbox_adapter
        self.tool_registry = tool_registry
    
    async def create(self, profile: EnvironmentProfile) -> ExecutionEnvironment:
        """创建 Environment。"""
        
        env = ExecutionEnvironment(
            id=EnvironmentId(ulid()),
            profile=profile,
            resources=profile.resources,
            status='provisioning',
            created_at=utcnow(),
        )
        
        # 1. 创建 Sandbox
        sandbox = await self.sandbox_adapter.create(
            SandboxConfig(
                image=profile.image,
                resources=profile.resources,
                env_vars=profile.env_vars,
            ),
        )
        env.sandbox = sandbox
        
        # 2. 加载工具
        for tool_name in profile.preset_tools:
            tool = self.tool_registry.get(tool_name)
            env.tools[tool_name] = tool
        
        # 3. 加载 Skills
        # 4. 应用配置
        # 5. 启动监控
        
        env.status = 'ready'
        return env
    
    async def destroy(self, env: ExecutionEnvironment) -> None:
        """销毁 Environment。"""
        
        env.status = 'destroying'
        
        # 1. 清理资源
        # 2. 保存快照(若需要)
        # 3. 销毁 sandbox
        if env.sandbox:
            await self.sandbox_adapter.destroy(env.sandbox.id)
        
        env.status = 'destroyed'
        env.destroyed_at = utcnow()
```

---

## 三、Environment Pool

### 3.1 池化

```python
class EnvironmentPool:
    """v7 Environment 池(预热 + 复用)。"""
    
    def __init__(self, factory: EnvironmentFactory, pool_size: int = 5):
        self.factory = factory
        self.pool_size = pool_size
        self.available: queue.Queue = queue.Queue(maxsize=pool_size)
        self.in_use: set[EnvironmentId] = set()
    
    async def acquire(self, profile: EnvironmentProfile) -> ExecutionEnvironment:
        """获取 Environment。"""
        
        # 1. 尝试从池中获取匹配的
        try:
            env = self.available.get_nowait()
            if env.profile == profile:
                self.in_use.add(env.id)
                return env
            else:
                # 不匹配,放回 + 创建新的
                self._recycle(env)
        except queue.Empty:
            pass
        
        # 2. 创建新的
        env = await self.factory.create(profile)
        self.in_use.add(env.id)
        return env
    
    async def release(self, env: ExecutionEnvironment) -> None:
        """释放 Environment 回池。"""
        
        self.in_use.discard(env.id)
        
        # 若池未满,放回
        if self.available.qsize() < self.pool_size:
            # 重置环境
            await self._reset_environment(env)
            self.available.put(env)
        else:
            # 销毁
            await self.factory.destroy(env)
```

---

## 四、Command Execution

```python
class EnvironmentExecutor:
    """v7 Environment Command 执行器。"""
    
    async def execute(
        self,
        env: ExecutionEnvironment,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult:
        """在 Environment 中执行命令。"""
        
        if not env.sandbox:
            raise EnvironmentNotReadyError(
                code='ENV_NOT_READY',
                details={'env_id': env.id, 'status': env.status},
            )
        
        # 检查资源
        if not self._check_resources_available(env):
            raise ResourceExhaustedError(...)
        
        # OTel span
        with tracer.start_as_current_span('v7.env.execute') as span:
            span.set_attribute('env.id', env.id)
            span.set_attribute('env.profile', env.profile.name)
            span.set_attribute('command.size', len(command))
            
            # 执行
            result = await env.sandbox.execute(command, timeout_seconds)
            
            # 更新使用统计
            env.last_used_at = utcnow()
            
            span.set_attribute('exit_code', result.exit_code)
            span.set_attribute('duration_seconds', result.duration_seconds)
            
            return result
```

---

## 五、Tool Integration

```python
class EnvironmentTools:
    """v7 Environment Tools 集成。"""
    
    async def inject_tools(self, env: ExecutionEnvironment) -> None:
        """注入工具到 Environment。"""
        
        for tool_name, tool in env.tools.items():
            # 设置 tool 的 env context
            tool.env = ToolEnv(
                session=env.session,
                harness=env.harness,
                working_directory=env.profile.working_directory or '/tmp',
                permissions=env.permissions,
                sandbox=env.sandbox,
            )
    
    async def call_tool(
        self,
        env: ExecutionEnvironment,
        tool_name: str,
        **kwargs,
    ) -> ToolResult:
        """调用 Environment 中的 tool。"""
        
        if tool_name not in env.tools:
            raise ToolNotInEnvironmentError(
                code='TOOL_NOT_IN_ENV',
                details={'tool': tool_name, 'available': list(env.tools.keys())},
            )
        
        tool = env.tools[tool_name]
        return await tool.execute(tool.env, **kwargs)
```

---

## 六、Resource Management

```python
class ResourceSpec(BaseModel):
    """v7 Resource 规格。"""
    
    cpu: float = 1.0                              # CPU 核心数
    memory_mb: int = 512                          # 内存 MB
    disk_mb: int = 1024                           # 磁盘 MB
    network_egress_mb: int = 100                  # 出站 MB
    max_duration_seconds: int = 3600              # 最大运行时长

class ResourceMonitor:
    """v7 Resource 监控。"""
    
    async def monitor(self, env: ExecutionEnvironment) -> ResourceUsage:
        """监控资源使用。"""
        
        sandbox_usage = await env.sandbox.get_resource_usage()
        
        return ResourceUsage(
            cpu_pct=sandbox_usage.cpu / env.profile.resources.cpu * 100,
            memory_mb=sandbox_usage.memory_bytes / 1024 / 1024,
            disk_mb=sandbox_usage.disk_bytes / 1024 / 1024,
            network_mb=(
                (sandbox_usage.network_bytes_sent + sandbox_usage.network_bytes_received)
                / 1024 / 1024
            ),
            elapsed_seconds=(utcnow() - env.created_at).total_seconds(),
        )
```

---

## 七、Profile 管理

### 7.1 内置 Profile

```python
BUILTIN_PROFILES = {
    'python-data-science': EnvironmentProfile(
        name='python-data-science',
        description='Python data science environment',
        image='python-ds:latest',
        preset_tools=['Read', 'Write', 'Edit', 'Bash', 'Grep', 'Glob'],
        preset_skills=['pandas', 'numpy', 'matplotlib'],
        resources=ResourceSpec(cpu=2.0, memory_mb=2048, disk_mb=5120),
    ),
    'web-dev': EnvironmentProfile(
        name='web-dev',
        description='Web development environment',
        image='node:20-slim',
        preset_tools=['Read', 'Write', 'Edit', 'Bash', 'Grep', 'Glob', 'Browser'],
        preset_skills=['npm', 'webpack', 'react'],
        resources=ResourceSpec(cpu=2.0, memory_mb=1024, disk_mb=2048),
    ),
    'secure-runner': EnvironmentProfile(
        name='secure-runner',
        description='High security isolated runner',
        image='v7-secure:latest',
        preset_tools=['Read', 'Bash', 'Grep'],
        resources=ResourceSpec(cpu=1.0, memory_mb=512, disk_mb=512),
        isolation='vm',
    ),
}
```

### 7.2 自定义 Profile

```yaml
# ~/.v7/profiles/my-profile.yaml
name: my-custom-profile
description: Custom profile for my project
image: my-image:tag
preset_tools:
  - Read
  - Write
  - Edit
  - Bash
preset_skills:
  - my-skill-1
  - my-skill-2
resources:
  cpu: 4.0
  memory_mb: 4096
  disk_mb: 10240
isolation: container
env_vars:
  MY_VAR: "value"
tags:
  - production
  - ml
```

---

## 八、Environment 持久化与重放

```python
class EnvironmentReplayer:
    """v7 Environment 重放器(支持 I-3)。"""
    
    async def snapshot(self, env: ExecutionEnvironment) -> EnvironmentSnapshot:
        """快照 Environment。"""
        
        return EnvironmentSnapshot(
            env_id=env.id,
            sandbox_image=env.profile.image,
            filesystem_snapshot=await env.sandbox.snapshot_filesystem(),
            env_vars=env.profile.env_vars,
            tools=[t.name for t in env.tools.values()],
            timestamp=utcnow(),
        )
    
    async def restore(self, snapshot: EnvironmentSnapshot) -> ExecutionEnvironment:
        """从快照恢复 Environment。"""
        
        env = await self.factory.create(EnvironmentProfile(
            image=snapshot.sandbox_image,
            env_vars=snapshot.env_vars,
        ))
        
        # 恢复文件系统
        await env.sandbox.restore_filesystem(snapshot.filesystem_snapshot)
        
        # 重新加载工具
        for tool_name in snapshot.tools:
            tool = self.tool_registry.get(tool_name)
            env.tools[tool_name] = tool
        
        return env
```

---

## 九、案例研究

### 9.1 案例:数据科学 Environment

```python
env = await env_factory.create(BUILTIN_PROFILES['python-data-science'])

# 上传数据集
await env.sandbox.upload_file('/local/data.csv', '/tmp/data.csv')

# 执行分析
result = await env.execute('python /tmp/analyze.py', timeout_seconds=300)
print(result.stdout)

# 保存分析结果
await env.sandbox.download_file('/tmp/results.json', '/local/results.json')

await env.destroy()
```

### 9.2 案例:Web 开发 Environment

```python
env = await env_factory.create(BUILTIN_PROFILES['web-dev'])

# 启动 dev server
await env.execute('npm install', timeout_seconds=120)
process = await env.execute_async('npm run dev')

# 浏览
await env.call_tool('Browser', url='http://localhost:3000')

# 关闭
await process.kill()
await env.destroy()
```

---

## 十、反思

**反思 1**:Environment 隔离 vs 性能
- 越隔离越慢
- v7 允许 per-task 选择

**反思 2**:Profile 复用
- 不同项目需要不同 profile
- v7 支持自定义

**反思 3**:资源监控
- 实时监控开销
- v7 用抽样

**反思 4**:与环境一致性
- Dev / prod 不一致是大问题
- v7 用 image 标准化

---

> **下一篇**:[72_BELIEF_UPDATING.md](./72_BELIEF_UPDATING.md) — Belief Updating