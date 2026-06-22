# 62 · Sandbox v7

> v7 Sandbox Adapter = 12 backend + 安全隔离 + 资源限制。

---

## 一、Sandbox Adapter

### 1.1 接口

```python
class SandboxAdapter(Protocol):
    """v7 Sandbox 适配器。"""
    
    async def create(
        self,
        config: SandboxConfig,
    ) -> SandboxInstance: ...
    
    async def execute(
        self,
        sandbox_id: SandboxId,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult: ...
    
    async def upload_file(
        self,
        sandbox_id: SandboxId,
        local_path: str,
        remote_path: str,
    ) -> None: ...
    
    async def download_file(
        self,
        sandbox_id: SandboxId,
        remote_path: str,
        local_path: str,
    ) -> None: ...
    
    async def destroy(self, sandbox_id: SandboxId) -> None: ...
```

### 1.2 Sandbox Instance

```python
class SandboxInstance(BaseModel):
    """v7 Sandbox 实例。"""
    
    id: SandboxId
    backend: str
    
    # 配置
    image: str | None
    resources: ResourceSpec
    
    # 状态
    status: Literal['creating', 'running', 'stopped', 'destroyed']
    
    # 连接信息
    endpoint: str | None
    
    # 时间
    created_at: datetime
    last_used_at: datetime
    destroyed_at: datetime | None
    
    # 资源使用
    cpu_seconds_used: float = 0.0
    memory_bytes_used: int = 0
    disk_bytes_used: int = 0
```

---

## 二、12 种 Sandbox Backend

### 2.1 Backend 列表

| Backend | 描述 | 适用 |
|---------|------|------|
| **local** | 本地进程 | 开发/测试 |
| **docker** | Docker 容器 | 标准 |
| **podman** | Podman 容器 | rootless |
| **ssh** | SSH 远程 | 远程执行 |
| **lxc** | LXC 容器 | 轻量 |
| **firecracker** | microVM | 高安全 |
| **gVisor** | 用户态内核 | 高安全 |
| **WASM** | WebAssembly | 受限执行 |
| **Cloudflare Workers** | Edge | 低延迟 |
| **Modal** | Serverless | 弹性 |
| **Daytona** | Dev Env | 云开发 |
| **E2B** | Firecracker | 隔离 |

### 2.2 Backend 实现示例

```python
class DockerSandboxAdapter:
    """v7 Docker Sandbox Adapter。"""
    
    def __init__(self, docker_url: str = 'unix://var/run/docker.sock'):
        self.docker_url = docker_url
    
    async def create(self, config: SandboxConfig) -> SandboxInstance:
        """创建 Docker 容器。"""
        
        import docker
        client = docker.from_env()
        
        container = client.containers.run(
            image=config.image or 'python:3.11-slim',
            command='sleep infinity',
            detach=True,
            mem_limit=config.resources.memory,
            cpu_quota=config.resources.cpu * 100_000,
            network_mode='none' if config.isolate_network else 'bridge',
            read_only=config.read_only_filesystem,
            security_opt=['no-new-privileges'],
            cap_drop=['ALL'],
            cap_add=['CHOWN', 'DAC_OVERRIDE', 'SETGID', 'SETUID'],
            user='nobody',
            tmpfs={'/tmp': 'size=100m,mode=1777'},
        )
        
        return SandboxInstance(
            id=SandboxId(container.id),
            backend='docker',
            image=config.image,
            resources=config.resources,
            status='running',
            endpoint=f'docker://{container.id}',
            created_at=utcnow(),
        )
    
    async def execute(
        self,
        sandbox_id: SandboxId,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult:
        """在容器中执行命令。"""
        
        import docker
        client = docker.from_env()
        container = client.containers.get(sandbox_id)
        
        try:
            exec_result = container.exec_run(
                cmd=['sh', '-c', command],
                timeout=timeout_seconds,
                user='nobody',
            )
            
            return CommandResult(
                exit_code=exec_result.exit_code,
                stdout=exec_result.output.decode('utf-8', errors='replace'),
                stderr='',
                duration_seconds=exec_result.duration,
            )
        
        except Exception as e:
            return CommandResult(
                exit_code=-1,
                stdout='',
                stderr=str(e),
                duration_seconds=timeout_seconds,
            )
```

```python
class FirecrackerSandboxAdapter:
    """v7 Firecracker microVM Sandbox(高安全)。"""
    
    async def create(self, config: SandboxConfig) -> SandboxInstance:
        """创建 Firecracker microVM。"""
        
        # 1. 启动 microVM
        vm = await self.firecracker.start_vm(
            kernel_image=config.kernel,
            rootfs=config.rootfs,
            vcpu_count=config.resources.cpu,
            mem_size_mib=config.resources.memory_mb,
        )
        
        # 2. 设置网络
        await self._setup_network(vm, config)
        
        # 3. 配置 jailer
        await self.jailer.setup(vm)
        
        return SandboxInstance(
            id=SandboxId(vm.vm_id),
            backend='firecracker',
            resources=config.resources,
            status='running',
            endpoint=vm.api_socket,
            created_at=utcnow(),
        )
```

---

## 三、安全策略

### 3.1 Sandbox 配置

```python
@dataclass
class SandboxConfig:
    """v7 Sandbox 配置。"""
    
    image: str | None = None
    
    # 资源限制
    resources: ResourceSpec = field(default_factory=lambda: ResourceSpec(
        cpu=1.0,                                     # 1 CPU
        memory_mb=512,                               # 512 MB
        disk_mb=1024,                                # 1 GB
        network_egress_mb=100,                       # 100 MB
        max_duration_seconds=3600,                   # 1 hour max
    ))
    
    # 隔离
    isolate_network: bool = True
    read_only_filesystem: bool = True
    no_new_privileges: bool = True
    drop_all_capabilities: bool = True
    
    # 用户
    run_as_user: str = 'nobody'
    run_as_group: str = 'nogroup'
    
    # Seccomp
    seccomp_profile: str | None = 'default'
    
    # 环境
    env_vars: dict = field(default_factory=dict)
    working_directory: str = '/tmp'
    
    # 监控
    enable_syscall_tracing: bool = False
    enable_network_tracing: bool = False
```

### 3.2 Syscall 白名单(可选)

```python
class SeccompProfile:
    """v7 Seccomp Profile。"""
    
    # 允许的 syscall
    ALLOWED_SYSCALLS = [
        'read', 'write', 'open', 'close', 'stat', 'fstat',
        'mmap', 'mprotect', 'munmap', 'brk',
        'rt_sigaction', 'rt_sigprocmask', 'rt_sigreturn',
        'ioctl', 'pread64', 'pwrite64', 'readv', 'writev',
        'access', 'pipe', 'dup', 'dup2',
        'socket', 'connect', 'sendto', 'recvfrom',      # 网络(可禁用)
        'clone', 'fork', 'execve', 'exit', 'exit_group',
        'wait4', 'kill',
        'getcwd', 'chdir',
        'time', 'gettimeofday', 'clock_gettime',
        'getuid', 'getgid', 'geteuid', 'getegid',
        'setuid', 'setgid',                          # privilege
        # ...
    ]
    
    # 禁止的 syscall
    BLOCKED_SYSCALLS = [
        'ptrace', 'mount', 'umount2', 'reboot',
        'kexec_load', 'kexec_file_load',
        'init_module', 'finit_module',
        'setns', 'unshare',                          # 命名空间操作
        'chroot',                                    # chroot
        # ...
    ]
```

---

## 四、资源限制

```python
class ResourceLimiter:
    """v7 Sandbox 资源限制。"""
    
    async def apply(self, sandbox: SandboxInstance, resources: ResourceSpec) -> None:
        """应用资源限制。"""
        
        # CPU
        await self.limit_cpu(sandbox, resources.cpu)
        
        # Memory
        await self.limit_memory(sandbox, resources.memory_mb)
        
        # Disk
        await self.limit_disk(sandbox, resources.disk_mb)
        
        # Network
        await self.limit_network(sandbox, resources.network_egress_mb)
        
        # 时间
        await self.schedule_kill(sandbox, resources.max_duration_seconds)
    
    async def monitor(self, sandbox: SandboxInstance) -> ResourceUsage:
        """监控资源使用。"""
        
        return ResourceUsage(
            cpu_seconds=await self._read_cpu(sandbox),
            memory_bytes=await self._read_memory(sandbox),
            disk_bytes=await self._read_disk(sandbox),
            network_bytes_sent=await self._read_network_sent(sandbox),
            network_bytes_received=await self._read_network_received(sandbox),
        )
```

---

## 五、命令执行

### 5.1 执行模型

```python
class CommandExecutor:
    """v7 命令执行器。"""
    
    async def execute(
        self,
        sandbox: SandboxInstance,
        command: str,
        timeout_seconds: int = 30,
    ) -> CommandResult:
        """执行命令。"""
        
        start_time = time.monotonic()
        
        try:
            # 在 sandbox 中执行
            result = await asyncio.wait_for(
                sandbox.execute(command, timeout_seconds),
                timeout=timeout_seconds + 5,           # 额外 buffer
            )
            
            duration = time.monotonic() - start_time
            
            # 检查输出大小(防 DoS)
            if len(result.stdout) > MAX_OUTPUT_SIZE:
                result.stdout = result.stdout[:MAX_OUTPUT_SIZE] + '\n... [truncated]'
            
            return result
        
        except asyncio.TimeoutError:
            # 超时 → kill sandbox
            await sandbox.destroy()
            raise CommandTimeoutError(
                code='COMMAND_TIMEOUT',
                details={'command': command, 'timeout': timeout_seconds},
            )
```

### 5.2 输出截断

```python
MAX_OUTPUT_SIZE = 1_000_000  # 1 MB

def truncate_output(text: str, max_size: int = MAX_OUTPUT_SIZE) -> str:
    """截断输出。"""
    
    if len(text) <= max_size:
        return text
    
    # 保留首尾
    head_size = int(max_size * 0.6)
    tail_size = int(max_size * 0.4)
    
    return (
        text[:head_size] +
        f'\n\n... [truncated {len(text) - max_size} bytes] ...\n\n' +
        text[-tail_size:]
    )
```

---

## 六、持久化

### 6.1 文件持久化

```python
class SandboxFileManager:
    """v7 Sandbox 文件管理。"""
    
    async def persist_changes(self, sandbox: SandboxInstance) -> str:
        """将 sandbox 文件系统快照,生成 commit-like ID。"""
        
        # 1. 打包文件系统
        tar_path = await self._create_snapshot(sandbox)
        
        # 2. 计算 hash
        snapshot_hash = sha256(tar_path)
        
        # 3. 上传到对象存储
        await self.storage.upload(f'snapshots/{snapshot_hash}', tar_path)
        
        return snapshot_hash
    
    async def restore(self, sandbox_id: SandboxId, snapshot_hash: str) -> None:
        """从快照恢复。"""
        
        tar_path = await self.storage.download(f'snapshots/{snapshot_hash}')
        await self._restore_snapshot(sandbox_id, tar_path)
```

---

## 七、案例研究

### 7.1 案例:Python 代码执行

```python
# Agent 想执行 Python 代码
sandbox = await sandbox_factory.create(SandboxConfig(
    image='python:3.11-slim',
    resources=ResourceSpec(cpu=1.0, memory_mb=512),
    read_only_filesystem=True,
))

# 上传代码
await sandbox.upload_file(
    '/app/script.py',
    '/tmp/script.py',
)

# 执行
result = await sandbox.execute('python /tmp/script.py', timeout_seconds=30)

print(f'Exit: {result.exit_code}')
print(f'Stdout: {result.stdout}')
print(f'Stderr: {result.stderr}')

# 清理
await sandbox.destroy()
```

### 7.2 案例:Git 操作

```python
# Agent 需要在 sandbox 中 git clone + 改 + push
sandbox = await sandbox_factory.create(SandboxConfig(
    image='git-runner:latest',
    resources=ResourceSpec(cpu=1.0, memory_mb=1024),
))

# 设置 git
await sandbox.execute('git config --global user.name "AI Agent"')
await sandbox.execute('git config --global user.email "agent@v7.ai"')

# Clone
await sandbox.execute('git clone https://github.com/user/repo.git /tmp/repo')

# 改文件
await sandbox.upload_file('/local/fix.py', '/tmp/repo/fix.py')

# Commit + push
await sandbox.execute('cd /tmp/repo && git add -A')
await sandbox.execute('cd /tmp/repo && git commit -m "AI fix"')
await sandbox.execute('cd /tmp/repo && git push origin main')

await sandbox.destroy()
```

---

## 八、Sandbox 监控

```python
class SandboxMonitor:
    """v7 Sandbox 监控。"""
    
    async def metrics(self) -> SandboxMetrics:
        return SandboxMetrics(
            active_sandboxes=await self._count_active(),
            total_executions_24h=await self._count_executions_since(now - timedelta(hours=24)),
            avg_execution_time=await self._avg_execution_time(),
            failure_rate=await self._failure_rate(),
            escape_attempts=await self._count_escape_attempts(),  # 关键!
        )
```

---

## 九、与其他不变量集成

| 不变量 | Sandbox 关系 |
|--------|-------------|
| I-5 Adapter | Sandbox 是 Adapter |
| I-6 OTel | sandbox execution 自动 span |
| I-7 Structured | Sandbox error 是 V7Error |

---

## 十、反思

**反思 1**:隔离开销
- 越安全越慢
- v7 允许 per-task 选择

**反思 2**:Escape 风险
- 即使有 sandbox 也有 escape 风险
- v7 用多层防御(seccomp + cap_drop + 监控)

**反思 3**:持久化
- 文件系统变化需要持久化
- v7 用 snapshot

**反思 4**:与 Tool 系统
- Tool 用 Sandbox 执行
- v7 提供便利

---

> **下一篇**:[63_EXECUTION_ENVIRONMENT.md](./63_EXECUTION_ENVIRONMENT.md) — Execution Environment