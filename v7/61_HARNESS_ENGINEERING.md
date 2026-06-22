# 61 · Harness Engineering v7

> v7 Harness = 12-factor + 状态管理 + Configuration + Adapter 集成。

---

## 一、12-Factor Harness

继承 Heroku 12-Factor 原则,适配 AI Harness:

| Factor | 应用 |
|--------|------|
| **Codebase** | 一份代码,多 deployment |
| **Dependencies** | 显式声明(pyproject.toml) |
| **Config** | .env + config.yaml(secret 分离) |
| **Backing services** | 5 Adapter(Persistence/Sandbox/Memory/Model/Channel) |
| **Build, release, run** | 严格分离 |
| **Processes** | Stateless(状态外部化) |
| **Port binding** | HTTP / WebSocket |
| **Concurrency** | 多 process / 多 agent |
| **Disposability** | 快速启动 + 优雅关闭 |
| **Dev/prod parity** | 一致环境 |
| **Logs** | stdout / OTel |
| **Admin processes** | CLI 命令 |

---

## 二、Configuration 管理

### 2.1 .env + config.yaml

```bash
# .env(仅 secret)
ANTHROPIC_API_KEY=sk-ant-xxxxx
GITHUB_TOKEN=ghp_xxxxx
OPENAI_API_KEY=sk-xxxxx

# 数据库
DATABASE_URL=postgresql://user:pass@host:5432/db
REDIS_URL=redis://host:6379

# Vector DB
QDRANT_URL=http://qdrant:6333

# 监控
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel:4317
```

```yaml
# config.yaml(非 secret)
harness:
  name: 'main'
  region: 'us-east-1'
  
  model:
    primary: 'anthropic/claude-sonnet-4-6'
    fallback: 'anthropic/claude-haiku-4-5'
    temperature: 0.0
    max_tokens: 8192
  
  persistence:
    backend: 'postgres'
    pool_size: 20
  
  sandbox:
    backend: 'docker'
    image: 'v7/sandbox:latest'
    timeout_seconds: 300
  
  memory:
    backend: 'qdrant'
    embedding_model: 'voyage-large-2'
  
  channel:
    default: 'cli'
    enabled: ['cli', 'http', 'websocket']
  
  supervisor:
    monitoring_strategy: 'active'
    checks: ['invariant', 'cost', 'progress']
  
  cost:
    budget_per_session_usd: 10.0
    budget_per_goal_usd: 50.0
    cache_hit_rate_target: 0.9
```

### 2.2 配置加载

```python
class HarnessConfig:
    """v7 Harness 配置。"""
    
    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.env = self._load_env()
    
    def _load_config(self, path: str) -> dict:
        """加载 config.yaml。"""
        if path and Path(path).exists():
            with open(path) as f:
                return yaml.safe_load(f)
        return {}
    
    def _load_env(self) -> dict:
        """加载 .env(secret)。"""
        # 用 python-dotenv
        from dotenv import load_dotenv
        load_dotenv()
        
        return {
            'ANTHROPIC_API_KEY': os.environ.get('ANTHROPIC_API_KEY'),
            'GITHUB_TOKEN': os.environ.get('GITHUB_TOKEN'),
            # ...
        }
    
    def get(self, key: str, default=None):
        """获取配置(优先 .env, fallback config.yaml)。"""
        return self.env.get(key) or self.config.get(key, default)
    
    def validate(self) -> list[ConfigError]:
        """校验配置完整性。"""
        errors = []
        
        if not self.env.get('ANTHROPIC_API_KEY'):
            errors.append(ConfigError(field='ANTHROPIC_API_KEY', reason='required'))
        
        if not self.config.get('harness'):
            errors.append(ConfigError(field='harness', reason='required'))
        
        return errors
```

### 2.3 Profile(继承 v6)

```python
class HarnessProfile(BaseModel):
    """v7 Harness Profile。"""
    
    name: str
    description: str
    
    # 配置覆盖
    config: dict
    
    # Agents
    agents: list[str]
    
    # Sandbox 资源
    resources: ResourceSpec
    
    # 隔离级别
    isolation: Literal['none', 'process', 'container', 'vm']
    
    # 元数据
    created_at: datetime
    created_by: ComponentId
```

---

## 三、生命周期

### 3.1 Harness 启动

```python
class HarnessFactory:
    """v7 Harness 工厂。"""
    
    async def create(
        self,
        profile: HarnessProfile | None = None,
    ) -> Harness:
        """创建 Harness。"""
        
        config = HarnessConfig()
        
        # 1. 校验配置
        errors = config.validate()
        if errors:
            raise ConfigValidationError(errors)
        
        # 2. 创建 Adapter 实例
        persistence = await self._create_persistence(config)
        sandbox = await self._create_sandbox(config)
        memory = await self._create_memory(config)
        model = await self._create_model(config)
        channel = await self._create_channel(config)
        
        # 3. 创建 Supervisor
        supervisor_factory = SupervisorFactory(config)
        
        # 4. 创建 harness
        harness = Harness(
            name=profile.name if profile else 'default',
            config=config,
            store=persistence,
            sandbox=sandbox,
            memory=memory,
            model=model,
            channel=channel,
            supervisor_factory=supervisor_factory,
            tracer=tracer,
        )
        
        # 5. post_setup
        await memory.post_setup(harness)
        
        # 6. 注册 plugins
        await self._load_plugins(harness)
        
        return harness
    
    async def _create_persistence(self, config) -> PersistenceAdapter:
        """创建 Persistence Adapter(根据 backend)。"""
        
        backend = config.get('persistence.backend', 'sqlite')
        
        if backend == 'sqlite':
            return SQLitePersistence(config.get('DATABASE_URL', 'sqlite:///v7.db'))
        
        elif backend == 'postgres':
            return PostgresPersistence(config.get('DATABASE_URL'))
        
        elif backend == 'redis':
            return RedisPersistence(config.get('REDIS_URL'))
        
        # ... 其他 backend
```

### 3.2 Harness 关闭

```python
class Harness:
    async def shutdown(self) -> None:
        """优雅关闭。"""
        
        # 1. 停止接受新请求
        await self.stop_accepting()
        
        # 2. 等待 in-flight requests
        await self.wait_for_inflight(timeout=30)
        
        # 3. Flush 数据
        await self.flush_all()
        
        # 4. 关闭 Adapter
        await self.store.close()
        await self.sandbox.close()
        await self.memory.close()
        await self.model.close()
        await self.channel.close()
        
        # 5. 关闭 Supervisor
        await self.supervisor_factory.shutdown_all()
        
        # 6. 保存最终 checkpoint
        await self.save_final_state()
```

---

## 四、状态管理

### 4.1 状态外部化

```python
class HarnessStateManager:
    """v7 Harness 状态管理。"""
    
    # 状态分类
    TRANSIENT_STATE = 'transient'                  # 不持久化
    PERSISTENT_STATE = 'persistent'                # 持久化
    
    def is_transient(self, key: str) -> bool:
        """判断状态是否 transient。"""
        return key in TRANSIENT_KEYS
    
    async def persist_state(self, harness: Harness) -> None:
        """持久化 harness 状态。"""
        
        state = {
            'name': harness.name,
            'active_sessions': [s.id for s in harness.sessions.list()],
            'last_checkpoint_id': harness.last_checkpoint_id,
            'timestamp': utcnow().isoformat(),
        }
        
        await harness.store.save_harness_state(state)
```

### 4.2 Stateless 原则

```
Harness 进程:
- 不保存用户特定状态(用 session)
- 配置外部化(env / yaml)
- 缓存可重建
- 启动时间 < 10s

Session:
- 在 harness 外持久化
- 跨 harness 实例可恢复
```

---

## 五、健康检查

```python
class HarnessHealthChecker:
    """v7 Harness 健康检查。"""
    
    async def check(self, harness: Harness) -> HealthReport:
        return HealthReport(
            healthy=True,
            checks={
                'persistence': await self._check_persistence(harness),
                'sandbox': await self._check_sandbox(harness),
                'memory': await self._check_memory(harness),
                'model': await self._check_model(harness),
                'channel': await self._check_channel(harness),
            },
            timestamp=utcnow(),
        )
    
    async def _check_persistence(self, harness: Harness) -> ComponentHealth:
        try:
            await harness.store.ping()
            return ComponentHealth(healthy=True)
        except Exception as e:
            return ComponentHealth(healthy=False, error=str(e))
```

---

## 六、Harness 隔离

### 6.1 多 Profile

```python
# dev profile
harness_dev = await factory.create(profile=HarnessProfile(
    name='dev',
    config={'model.temperature': 0.5},              # 调试用更高温度
    isolation='process',
))

# prod profile
harness_prod = await factory.create(profile=HarnessProfile(
    name='prod',
    config={'model.temperature': 0.0},              # 生产严格
    isolation='container',                          # 容器隔离
))
```

### 6.2 隔离级别

| 隔离级别 | 适用 |
|---------|------|
| none | 开发 / 测试 |
| process | 轻量生产 |
| container | 标准生产 |
| vm | 高安全 |

---

## 七、Setup Wizard

```python
class HarnessSetupWizard:
    """v7 Harness 设置向导。"""
    
    async def run(self) -> HarnessProfile:
        """运行 setup wizard。"""
        
        print('Welcome to v7 Harness Setup!')
        print('=' * 50)
        
        # 1. 选择模型
        model = await self.ask_choice(
            'Select your primary LLM:',
            ['anthropic/claude-sonnet-4-6', 'anthropic/claude-haiku-4-5', 'openai/gpt-4o'],
        )
        
        # 2. 配置 secret
        api_key = await self.ask_secret(f'Enter API key for {model}:')
        await self._save_to_env(model, api_key)
        
        # 3. 选择 backend
        persistence = await self.ask_choice('Persistence backend:', ['sqlite', 'postgres', 'redis'])
        
        # 4. 测试连接
        await self._test_connection(persistence)
        
        # 5. 创建 profile
        profile = HarnessProfile(
            name='main',
            config={'model.primary': model, 'persistence.backend': persistence},
            created_at=utcnow(),
        )
        
        await self._save_profile(profile)
        
        return profile
```

---

## 八、Harness 监控

```python
class HarnessMonitor:
    """v7 Harness 监控。"""
    
    async def metrics(self, harness: Harness) -> HarnessMetrics:
        return HarnessMetrics(
            active_sessions=await self._count_active_sessions(harness),
            total_operations_24h=await self._count_operations_since(now - timedelta(hours=24)),
            total_cost_24h=await self._sum_cost_since(now - timedelta(hours=24)),
            cache_hit_rate=await self._cache_hit_rate(harness),
            avg_response_time_seconds=await self._avg_response_time(harness),
            error_rate=await self._error_rate(harness),
        )
```

---

## 九、案例研究

### 9.1 案例:开发 Harness

```python
dev_profile = HarnessProfile(
    name='dev',
    description='Development harness',
    config={
        'model.primary': 'claude-haiku-4-5',         # 便宜
        'model.temperature': 0.5,
        'sandbox.backend': 'local',
        'persistence.backend': 'sqlite',
        'supervisor.monitoring_strategy': 'active',
        'cost.budget_per_goal_usd': 5.0,
    },
    isolation='process',
)

dev_harness = await factory.create(profile=dev_profile)
```

### 9.2 案例:生产 Harness

```python
prod_profile = HarnessProfile(
    name='prod',
    description='Production harness',
    config={
        'model.primary': 'claude-sonnet-4-6',        # 强
        'model.temperature': 0.0,
        'sandbox.backend': 'docker',
        'persistence.backend': 'postgres',
        'memory.backend': 'qdrant',
        'supervisor.monitoring_strategy': 'invasive',
        'cost.budget_per_goal_usd': 50.0,
        'channel.enabled': ['http', 'websocket', 'slack'],
    },
    isolation='container',
)

prod_harness = await factory.create(profile=prod_profile)
```

---

## 十、反思

**反思 1**:12-Factor 适用性
- 多数原则直接适用
- 少数需调整

**反思 2**:配置复杂度
- 太多配置难管理
- v7 提供 wizard

**反思 3**:隔离开销
- 越隔离越慢
- v7 允许 per-profile 选择

**反思 4**:健康检查
- 需定期检查
- v7 集成 OTel

---

> **下一篇**:[62_SANDBOX.md](./62_SANDBOX.md) — Sandbox