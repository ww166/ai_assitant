# 93 · Blueprint Ecosystem v7

> v7 Blueprint 模式 = agent-native package manager,继承 + 扩展 Flue。

---

## 一、Blueprint 概览

### 1.1 什么是 Blueprint

Blueprint = agent-native 的 package:
- 传统:`npm install package` → 装到 node_modules
- Blueprint:返回 markdown 给 AI coding agent → AI 帮你"安装"到自己项目

### 1.2 v7 vs Flue

v7 兼容 Flue blueprint 格式,可直接使用 Flue 生态。

---

## 二、Blueprint 格式

### 2.1 文件结构

```
<kind>--<name>.md
```

例如:
- `sandbox--docker.md`
- `channel--slack.md`
- `persistence--postgres.md`
- `tooling--github.md`

### 2.2 Blueprint Schema

```markdown
---
kind: sandbox
name: docker
version: 1.2.0
author: v7-community
license: Apache-2.0
v7_compat: ">=7.0"
description: |
  Docker-based sandbox for v7 agents.
  Provides container isolation with seccomp and capabilities.

tags:
  - sandbox
  - container
  - isolation

inputs:
  image:
    type: string
    required: true
    default: python:3.11-slim
    description: Docker image to use
  memory_mb:
    type: integer
    required: false
    default: 512
    description: Memory limit in MB

outputs:
  sandbox_instance:
    type: SandboxInstance
    description: The created Docker sandbox

dependencies:
  - sandbox--firecracker
  - persistence--sqlite

implementation: |
  # Implementation guide for AI coding agent
  
  ## Step 1: Create Adapter class
  
  Create file: `v7/sandbox/docker_adapter.py`
  
  ```python
  import docker
  from v7.sandbox import SandboxAdapter, SandboxConfig, SandboxInstance
  
  class DockerSandboxAdapter(SandboxAdapter):
      def __init__(self, docker_url: str = 'unix://var/run/docker.sock'):
          self.docker_url = docker_url
      
      async def create(self, config: SandboxConfig) -> SandboxInstance:
          client = docker.from_env()
          container = client.containers.run(
              image=config.image,
              command='sleep infinity',
              detach=True,
              mem_limit=f'{config.resources.memory_mb}m',
              # ... security configurations
          )
          return SandboxInstance(
              id=container.id,
              backend='docker',
              ...
          )
      
      # ... implement other methods
  ```
  
  ## Step 2: Register adapter
  
  In `v7/sandbox/__init__.py`:
  
  ```python
  from .docker_adapter import DockerSandboxAdapter
  
  sandbox_registry.register('docker', DockerSandboxAdapter)
  ```
  
  ## Step 3: Configure
  
  Update `config.yaml`:
  
  ```yaml
  sandbox:
    backend: docker
    docker_url: unix://var/run/docker.sock
  ```

security:
  verified_by: v7-security-team
  security_audit_date: 2026-05-01
  known_issues: []

examples:
  - name: Basic usage
    description: Create a Docker sandbox for code execution
    code: |
      sandbox = await docker_adapter.create(SandboxConfig(
          image='python:3.11-slim',
          resources=ResourceSpec(memory_mb=512),
      ))
---

# Docker Sandbox Blueprint

## Overview
...
```

---

## 三、Blueprint Registry

### 3.1 本地注册表

```python
class BlueprintRegistry:
    """v7 Blueprint Registry。"""
    
    def __init__(self):
        self.blueprints: dict[str, Blueprint] = {}
        self.by_kind: dict[str, list[str]] = defaultdict(list)
    
    def register(self, blueprint: Blueprint) -> None:
        """注册 blueprint。"""
        
        # 1. 验证
        self._validate(blueprint)
        
        # 2. 检查版本兼容性
        if not self._is_compatible(blueprint):
            raise IncompatibleBlueprintError(...)
        
        # 3. 验证签名(防篡改)
        if not self._verify_signature(blueprint):
            raise InvalidBlueprintError(...)
        
        # 4. 注册
        key = f'{blueprint.kind}--{blueprint.name}'
        self.blueprints[key] = blueprint
        self.by_kind[blueprint.kind].append(key)
    
    def get(self, kind: str, name: str) -> Blueprint:
        """获取 blueprint。"""
        
        key = f'{kind}--{name}'
        return self.blueprints.get(key)
    
    def list_by_kind(self, kind: str) -> list[Blueprint]:
        """按 kind 列出。"""
        return [self.blueprints[k] for k in self.by_kind[kind]]
```

### 3.2 远程注册表

```python
class RemoteBlueprintRegistry:
    """v7 远程 Blueprint Registry(像 npm)。"""
    
    async def search(
        self,
        query: str,
        kind: str | None = None,
    ) -> list[BlueprintSummary]:
        """搜索 blueprint。"""
        
        url = f'{self.base_url}/search?q={query}'
        if kind:
            url += f'&kind={kind}'
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                results = await resp.json()
        
        return [BlueprintSummary(**r) for r in results]
    
    async def download(
        self,
        kind: str,
        name: str,
        version: str,
    ) -> Blueprint:
        """下载 blueprint。"""
        
        url = f'{self.base_url}/blueprints/{kind}/{name}/{version}'
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                data = await resp.json()
        
        return Blueprint(**data)
```

---

## 四、Blueprint 应用

### 4.1 CLI:install

```python
class BlueprintInstaller:
    """v7 Blueprint Installer。"""
    
    async def install(
        self,
        kind: str,
        name: str,
        target_dir: str = '.',
    ) -> InstallResult:
        """安装 blueprint。"""
        
        # 1. 下载
        blueprint = await self.remote_registry.download(kind, name, 'latest')
        
        # 2. 验证
        self._validate(blueprint)
        
        # 3. 生成实现代码
        implementation = self._generate_implementation(blueprint)
        
        # 4. 写入文件
        for file_path, content in implementation.items():
            full_path = Path(target_dir) / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)
        
        # 5. 注册
        self.local_registry.register(blueprint)
        
        # 6. 配置
        await self._update_config(blueprint, target_dir)
        
        return InstallResult(
            blueprint=blueprint,
            files_created=list(implementation.keys()),
        )
    
    def _generate_implementation(self, blueprint: Blueprint) -> dict[str, str]:
        """从 blueprint implementation guide 生成文件。"""
        
        files = {}
        
        # 从 blueprint 的 implementation 字段解析
        # 通常包含 markdown + 代码块
        # AI coding agent 会用 LLM 解析 + 调整
        
        # 简化:直接返回 guide,让 agent 处理
        files[f'BLUEPRINT_{blueprint.kind}_{blueprint.name}.md'] = blueprint.implementation
        
        return files
```

### 4.2 与 AI Coding Agent 集成

```python
class BlueprintAgentIntegration:
    """v7 Blueprint + AI Coding Agent 集成。"""
    
    async def apply_with_agent(
        self,
        blueprint: Blueprint,
        project_dir: str,
    ) -> ApplyResult:
        """用 AI coding agent 应用 blueprint。"""
        
        # 1. 准备 prompt
        prompt = f"""
        Apply the following blueprint to the project at {project_dir}:
        
        {blueprint.to_markdown()}
        
        Steps:
        1. Read the implementation guide
        2. Create files as specified
        3. Update configuration
        4. Run tests to verify
        5. Report what you did
        """
        
        # 2. 调用 agent
        result = await self.coding_agent.execute(prompt)
        
        return ApplyResult(
            blueprint=blueprint,
            success=result.success,
            files_created=result.files_created,
            notes=result.notes,
        )
```

---

## 五、4 种 Kind

### 5.1 Sandbox Blueprint

```yaml
kind: sandbox
name: firecracker
description: Firecracker microVM-based sandbox for high security
implementation: |
  # Create v7/sandbox/firecracker_adapter.py
  # ... (详见 62_SANDBOX.md)
```

### 5.2 Channel Blueprint

```yaml
kind: channel
name: telegram
description: Telegram bot channel for v7
implementation: |
  # Create v7/channel/telegram.py
  # Use python-telegram-bot
  # Implement ChannelAdapter interface
```

### 5.3 Persistence Blueprint

```yaml
kind: persistence
name: redis
description: Redis-based persistence for v7
implementation: |
  # Create v7/persistence/redis_adapter.py
  # Use redis-py
  # Implement PersistenceAdapter interface
```

### 5.4 Tooling Blueprint

```yaml
kind: tooling
name: github
description: GitHub MCP server integration
implementation: |
  # Use @modelcontextprotocol/server-github
  # Bridge to v7 Tool
  # See 52_MCP_INTEGRATION.md
```

---

## 六、Blueprint 安全

```python
class BlueprintSecurityChecker:
    """v7 Blueprint 安全检查器。"""
    
    async def check(self, blueprint: Blueprint) -> SecurityReport:
        """安全检查。"""
        
        issues = []
        
        # 1. 签名验证
        if not self._verify_signature(blueprint):
            issues.append(SecurityIssue(
                kind='invalid_signature',
                severity='critical',
            ))
        
        # 2. 已知漏洞扫描
        known = await self._scan_known_vulnerabilities(blueprint)
        issues.extend(known)
        
        # 3. 危险代码模式
        dangerous_patterns = self._scan_dangerous(blueprint.implementation)
        issues.extend(dangerous_patterns)
        
        # 4. 权限审计
        required_perms = self._extract_required_permissions(blueprint)
        issues.extend(self._audit_permissions(required_perms))
        
        return SecurityReport(blueprint=blueprint, issues=issues)
    
    def _scan_dangerous(self, code: str) -> list[SecurityIssue]:
        """扫描危险代码模式。"""
        
        dangerous = [
            (r'eval\s*\(', 'use of eval'),
            (r'exec\s*\(', 'use of exec'),
            (r'subprocess\.call\([^)]*shell=True', 'shell=True usage'),
            (r'os\.system\(', 'os.system usage'),
            (r'pickle\.loads?\(', 'pickle deserialization'),
        ]
        
        issues = []
        for pattern, description in dangerous:
            if re.search(pattern, code):
                issues.append(SecurityIssue(
                    kind='dangerous_pattern',
                    description=description,
                    severity='high',
                ))
        
        return issues
```

---

## 七、Blueprint 发现

```python
class BlueprintDiscovery:
    """v7 Blueprint 发现。"""
    
    async def discover(self, query: str) -> list[BlueprintRecommendation]:
        """根据需求发现 blueprint。"""
        
        prompt = f"""
        User wants: {query}
        
        Available blueprints:
        {format_blueprints(self.all_blueprints)}
        
        Recommend the best blueprint(s) for this use case.
        """
        
        response = await llm.generate(prompt, schema=RecommendationSchema)
        return response.recommendations
```

---

## 八、Blueprint 版本

```python
class BlueprintVersion:
    """v7 Blueprint 版本。"""
    
    SEMVER = 'semver'                              # Semantic Versioning
    
    async def check_compatibility(
        self,
        blueprint: Blueprint,
        v7_version: str,
    ) -> CompatibilityResult:
        """检查与 v7 版本的兼容性。"""
        
        if not blueprint.v7_compat:
            return CompatibilityResult(compatible=False, reason='no v7_compat field')
        
        # 解析 semver range
        from semver import VersionInfo, Spec
        spec = Spec(blueprint.v7_compat)
        v = VersionInfo.parse(v7_version)
        
        if v in spec:
            return CompatibilityResult(compatible=True)
        else:
            return CompatibilityResult(compatible=False, reason=f'{v7_version} not in {blueprint.v7_compat}')
```

---

## 九、案例研究

### 9.1 案例:安装 Slack Channel

```bash
$ v7 blueprint install channel slack

Downloading channel--slack@1.2.0...
Verifying signature... ✓
Checking compatibility (v7.0.0)... ✓

Files created:
  - v7/channel/slack.py
  - config.yaml (updated with SLACK_BOT_TOKEN env)

Tests:
  - test_channel_slack.py

Apply with AI agent? [Y/n] Y

Applying... ✓
Done! Slack channel ready. Configure SLACK_BOT_TOKEN in .env to enable.
```

### 9.2 案例:Discover Blueprint

```
User: "I need a vector database"
Discovery: "Recommended: persistence--qdrant@v2.1.0"
```

---

## 十、反思

**反思 1**:Blueprint 数量
- 太少不够,太多难选
- v7 推荐 curated list

**反思 2**:安全审计
- 每个 blueprint 需审计
- v7 社区维护 trusted list

**反思 3**:AI agent 集成
- 依赖 AI coding agent 质量
- v7 用 Claude Code 默认

**反思 4**:跨项目兼容
- Blueprint 应跨 v7 版本兼容
- v7 用 semver

---

> **下一篇**:[94_OPERATIONS.md](./94_OPERATIONS.md) — Operations