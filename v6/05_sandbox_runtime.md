# 05 · Sandbox 与 Runtime(执行环境抽象)

> v6 把 Sandbox 作为 Adapter(I-5),综合 Flue 12 种 + Hermes 6 种 + Harness OSS Gitspace 经验。
> 同一份 agent 代码可在 local / docker / ssh / modal / cloudflare / e2b / 等多 backend 运行。

---

## 一、问题陈述

### 1.1 v5 的不足

v5 §09 提到"Docker 沙箱",但:
- 无接口抽象
- 假设单机
- 无 serverless / edge 部署
- 无多用户隔离

### 1.2 对比对象的现状

| 项目 | Sandbox 数量 | 来源 |
|------|-------------|------|
| **Flue** | **12 种**(local + virtual + 10 remote:boxd / cloudflare / cloudflare-shell / daytona / e2b / exedev / islo / mirage / modal / vercel) | [CMP-4/§1.8](../v5/compired_0619_4.md) |
| **Hermes** | **6 种**(local / docker / ssh / modal / daytona / singularity) | [CMP-3/§1.10](../v5/compired_0619_3.md) |
| **Harness OSS** | Gitspace 容器(单一) | [CMP-2/§1.3](../v5/compired_0619_2.md) |
| **v5** | 设计中 Docker | v5 §09 |

### 1.3 v6 决策

**SandboxAdapter ABC + 至少 3 个生产 backend(local / docker / cloudflare 或 modal)**。Phase 1-2 起步,Phase 3-4 扩展。

---

## 二、SandboxAdapter ABC

### 2.1 接口

```python
# v6/sandbox/adapter.py
from typing import Protocol, AsyncContextManager

class SandboxAdapter(Protocol):
    """所有 sandbox backend 实现这个接口。"""
    
    name: str
    
    async def provision(self, spec: SandboxSpec) -> SandboxInstance:
        """开新 sandbox 实例,返回 handle。"""
    
    async def exec(
        self,
        instance: SandboxInstance,
        command: list[str],
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int = 30_000,
        stdin: bytes | None = None,
    ) -> ExecResult:
        """在 sandbox 内执行命令。"""
    
    async def fs_read(self, instance, path: str) -> bytes: ...
    async def fs_write(self, instance, path: str, content: bytes) -> None: ...
    async def fs_list(self, instance, path: str) -> list[FsEntry]: ...
    async def fs_glob(self, instance, pattern: str) -> list[str]: ...
    
    async def upload(self, instance, local_path: Path, remote_path: str) -> None: ...
    async def download(self, instance, remote_path: str, local_path: Path) -> None: ...
    
    async def shutdown(self, instance: SandboxInstance) -> None: ...
    
    async def hibernate(self, instance: SandboxInstance) -> None:
        """可选:hibernate idle sandbox(借 Flue/Hermes serverless 设计)。
        实现可 NoOp。"""
    
    async def wake(self, instance: SandboxInstance) -> None:
        """可选:wake hibernated。"""

@dataclass(frozen=True)
class SandboxSpec:
    image: str = "v6-base:latest"          # 镜像
    cpu: float = 1.0
    memory_mb: int = 512
    disk_mb: int = 2048
    network_mode: NetworkMode = NetworkMode.RESTRICTED
    env: dict[str, str] = field(default_factory=dict)
    mounts: list[Mount] = field(default_factory=list)

@dataclass(frozen=True)
class SandboxInstance:
    id: str                                  # adapter 自己的 ID
    adapter_name: str
    spec: SandboxSpec
    state: SandboxState                      # provisioning|ready|busy|hibernated|terminated
    created_at: datetime

@dataclass(frozen=True)
class ExecResult:
    exit_code: int
    stdout: bytes
    stderr: bytes
    duration_ms: int
    truncated: bool                          # 输出是否被截断
```

### 2.2 v6 必须实现的 3 个起步 backend

| Adapter | 优先级 | 用途 |
|---------|--------|------|
| `local` | **P0**(Phase 1) | 开发 / Termux / 笔记本 |
| `docker` | **P0**(Phase 1) | 标准生产 / Hermes 兼容 |
| `cloudflare` 或 `modal` | **P1**(Phase 2) | Serverless edge / hibernate |

### 2.3 后续 backend(借 Flue blueprint 模式)

通过 **Blueprint**(§11)扩展。用户的 AI coding agent 跑 `v6 add sandbox e2b` 后生成 `~/.v6/sandboxes/e2b.py`,而不是 `pip install v6-sandbox-e2b`。

详见 [11_blueprints_ecosystem.md](./11_blueprints_ecosystem.md)。

---

## 三、Local Adapter

```python
# v6/sandbox/local.py
class LocalSandboxAdapter(SandboxAdapter):
    """直接在本机进程跑。"""
    name = "local"
    
    async def provision(self, spec: SandboxSpec) -> SandboxInstance:
        # 用 chroot / cgroups / namespace(可选,需 root)
        # 或简单的 cwd 隔离 + 进程权限
        workspace = self._allocate_workspace()
        return SandboxInstance(
            id=ulid(),
            adapter_name=self.name,
            spec=spec,
            state=SandboxState.READY,
            created_at=datetime.utcnow(),
        )
    
    async def exec(self, instance, command, ...) -> ExecResult:
        proc = await asyncio.create_subprocess_exec(
            *command,
            cwd=...,
            env=...,
            stdout=PIPE, stderr=PIPE, stdin=PIPE,
        )
        # ... timeout 处理 ...
        return ExecResult(...)
```

**适用**:
- 开发期 / 测试期
- 用户 100% 信任 agent 的场景
- Termux / 资源受限场景

**风险**:不是真隔离;agent 错误可能影响主机。

---

## 四、Docker Adapter

```python
# v6/sandbox/docker.py
class DockerSandboxAdapter(SandboxAdapter):
    """Docker 容器执行(借 Hermes / Harness)。"""
    name = "docker"
    
    def __init__(self, docker_host: str = "/var/run/docker.sock"):
        self.client = docker.from_env(...)
    
    async def provision(self, spec: SandboxSpec) -> SandboxInstance:
        container = await self.client.containers.create(
            image=spec.image,
            mem_limit=f"{spec.memory_mb}m",
            cpu_quota=int(spec.cpu * 100_000),
            network_mode="bridge" if spec.network_mode != NetworkMode.NONE else "none",
            volumes={m.source: {'bind': m.target, 'mode': m.mode} for m in spec.mounts},
            environment=spec.env,
        )
        await container.start()
        return SandboxInstance(
            id=container.id,
            adapter_name=self.name,
            spec=spec,
            state=SandboxState.READY,
            created_at=datetime.utcnow(),
        )
    
    async def exec(self, instance, command, ...) -> ExecResult:
        # docker exec
        ...
```

**适用**:
- 标准生产
- 与 Hermes / Harness Gitspace 风格一致
- 真隔离(filesystem / network / pid)

**关键设计**(借 Harness OSS `compired_0619_2.md` Docker socket 协商):
- 自动协商 docker API version(Docker Desktop / Rancher / Colima / native)
- `V6_DOCKER_HOST` env 配置 socket 路径

---

## 五、Cloudflare Adapter

```python
# v6/sandbox/cloudflare.py
class CloudflareSandboxAdapter(SandboxAdapter):
    """运行在 Cloudflare Workers Durable Object 内的 sandbox。
    
    适用于 edge agent / 多区域低延迟。
    Hibernate idle 时几乎零成本。
    """
    name = "cloudflare"
    
    async def provision(self, spec):
        # 通过 Cloudflare API 创建 DO instance
        # 用 Workers Bindings 暴露 shell-like 接口
        ...
    
    async def hibernate(self, instance):
        # CF DO 自动 hibernate when idle
        # 此方法触发显式 sleep
        ...
```

**适用**:
- Edge 部署
- 用户量大 + idle 多的场景(经济上 cost-effective)
- 不需重型计算的 agent

**关键经济性**(借 Hermes README "$5 VPS"):
- Hibernate idle 时 0 计费
- Wake-on-demand 几百 ms

---

## 六、Modal Adapter(可选)

```python
# v6/sandbox/modal.py
class ModalSandboxAdapter(SandboxAdapter):
    """Modal serverless 容器。"""
    name = "modal"
    
    async def provision(self, spec):
        # Modal Function spawn
        ...
```

**适用**:
- 需 GPU(Modal 强项)
- ML / data processing pipeline
- 与 Cloudflare 互补(CF 适合纯 IO,Modal 适合 compute)

---

## 七、Network 模式与安全

### 7.1 NetworkMode 枚举

```python
class NetworkMode(str, Enum):
    NONE = 'none'                            # 完全无网络
    RESTRICTED = 'restricted'                # 白名单出站
    PROXIED = 'proxied'                      # 走代理(可审计)
    OPEN = 'open'                            # 完全开放(危险)
```

### 7.2 默认值

- Phase 1-2:**默认 RESTRICTED**,白名单 PyPI / GitHub / Anthropic API
- Phase 3+:可在 Profile 设 OPEN(用户显式)

### 7.3 Egress 审计

所有 RESTRICTED / PROXIED 模式的出站请求记入 audit log(I-6 OTel span)。

---

## 八、Hibernate / Wake 设计(借 Flue serverless)

### 8.1 何时 hibernate

```python
class IdleDetector:
    async def check_periodic(self) -> None:
        for instance in self.active_instances:
            if instance.idle_seconds > self.hibernate_after_seconds:
                await instance.adapter.hibernate(instance)
                await self.publish(MessageType.SANDBOX_HIBERNATED, {'instance_id': instance.id})
```

默认 `hibernate_after_seconds = 300`(5 分钟)。

### 8.2 何时 wake

```python
async def exec_with_wake(adapter, instance, command, ...):
    if instance.state == SandboxState.HIBERNATED:
        await adapter.wake(instance)
        await wait_until_ready(instance, timeout_ms=10_000)
    return await adapter.exec(instance, command, ...)
```

### 8.3 Cost 影响

每个 hibernate/wake event 记入 cost tracking:
- hibernate_duration_seconds(0 cost 时段)
- wake_overhead_ms(冷启动延迟)

---

## 九、Deploy Target(运行 agent 自身的环境)

⚠️ **Sandbox 是 agent 跑代码的环境;Deploy Target 是 agent 自己跑的环境**。两者不同。

### 9.1 v6 起步支持

| Target | 状态 | 适用 |
|--------|------|------|
| **Node-style Python**(`uvicorn` / `gunicorn`) | **P0**(Phase 1) | 标准 VPS |
| **Docker container** | **P0**(Phase 1) | 容器化 |
| **Cloudflare Workers**(Python on Workers) | **P2** | Edge |
| **GitHub Actions**(scheduled / on-demand) | **P1** | CI 集成 |
| **Modal** | **P2** | GPU 任务 |
| **Daytona** | **P2** | 协作开发 |

### 9.2 Deploy Target 与 Sandbox Adapter 的组合

| Deploy Target | 适合的 Sandbox Adapter |
|---------------|----------------------|
| Node-style Python | local / docker / ssh / modal |
| Docker container | docker / modal |
| Cloudflare Workers | cloudflare(同源) |
| GitHub Actions | docker(Action runner) |
| Modal | modal(同源) |

### 9.3 Compile-to-artifact

借 Flue [CMP-4/F-DEPLOY-1](../v5/compired_0619_4.md):

Python 不像 TypeScript 有原生 compile,但可以:
- `v6 build` 命令生成 `dist/v6-agent.tar.gz`,包含:
  - 所有 agent / workflow 模块
  - frozen requirements.txt(uv lock)
  - skill / blueprint 静态资源
  - dockerfile(可选)
- 部署到任何 Python runtime

**重要决策**:**v6 不强制 compile-to-artifact**,Python 本质上是脚本语言。但**提供** `v6 build` 让用户**可以选**这种部署模式。

---

## 十、File System(FlueFs 等价物)

借 Flue `harness.fs`([CMP-4/§1.5](../v5/compired_0619_4.md)):

```python
class V6Fs(Protocol):
    """统一文件系统接口,内部走 SandboxAdapter。
    
    Agent 不直接调 SandboxAdapter,而是用 fs.read('/path')。
    """
    async def read(self, path: str, max_bytes: int = MAX_READ_BYTES) -> bytes: ...
    async def write(self, path: str, content: bytes) -> None: ...
    async def edit(self, path: str, old: str, new: str) -> None: ...
    async def list(self, path: str) -> list[FsEntry]: ...
    async def glob(self, pattern: str) -> list[str]: ...
    async def grep(self, pattern: str, paths: list[str]) -> list[GrepMatch]: ...
```

这层让 6 个 built-in tool(Read / Write / Edit / Bash / Grep / Glob,见 §06)与 sandbox 解耦。

---

## 十一、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Sandbox 数量起步 | 1 / 3 / 6 / 12 | **3**(local/docker/cloudflare 或 modal) | 平衡覆盖与实施成本 |
| Compile-to-artifact | 强制 / 不做 / 可选 | **可选**(`v6 build`) | Python 限制,但提供能力 |
| 默认 network mode | NONE / RESTRICTED / OPEN | **RESTRICTED** | 安全 + 实用 |
| Hibernate 时长 | 60s / 5min / 1h | **5 分钟**(配置) | Flue/Hermes 经验值 |
| Sandbox 与 deploy 分开? | 同 / 分 | **分**(本章 §9 强调) | 概念清晰 |
| Cloudflare 必做? | 是 / 否 | **Phase 2 必做**(其一) | Serverless 是行业方向 |

---

> 下一篇:[06_tools_skills.md](./06_tools_skills.md) — 工具 + Skill 系统
