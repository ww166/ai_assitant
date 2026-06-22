# 94 · Operations v7

> v7 Operations = Deployment + Upgrade + Rollback + Scaling。

---

## 一、Deployment

### 1.1 部署模式

```python
class DeploymentMode(str, Enum):
    """v7 部署模式。"""
    
    STANDALONE = 'standalone'                      # 单机
    DISTRIBUTED = 'distributed'                    # 分布式
    SERVERLESS = 'serverless'                      # Serverless
    EDGE = 'edge'                                  # Edge
```

### 1.2 部署清单

```yaml
# deployment.yaml
v7:
  version: 7.0.0
  
  deployment:
    mode: distributed
    replicas: 3
    
    # Resources
    resources:
      cpu_per_replica: 2.0
      memory_per_replica_mb: 4096
      
    # Persistence
    persistence:
      backend: postgres
      connection: ${DATABASE_URL}
      pool_size: 20
      
    # Memory
    memory:
      backend: qdrant
      url: ${QDRANT_URL}
      
    # Model
    model:
      primary: anthropic/claude-sonnet-4-6
      fallback: openai/gpt-4o
      api_keys:
        anthropic: ${ANTHROPIC_API_KEY}
        openai: ${OPENAI_API_KEY}
      
    # Channel
    channels:
      enabled: [cli, http, websocket, slack]
      
    # Sandbox
    sandbox:
      backend: docker
      
    # Monitoring
    observability:
      otel_endpoint: ${OTEL_ENDPOINT}
      prometheus_port: 9090
      
    # Security
    security:
      require_auth: true
      secret_management: env
```

### 1.3 Kubernetes 部署

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: v7-harness
spec:
  replicas: 3
  selector:
    matchLabels:
      app: v7-harness
  template:
    metadata:
      labels:
        app: v7-harness
    spec:
      containers:
      - name: v7
        image: v7:7.0.0
        ports:
        - containerPort: 8080
        env:
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: v7-secrets
              key: anthropic-api-key
        resources:
          requests:
            cpu: "2"
            memory: "4Gi"
          limits:
            cpu: "4"
            memory: "8Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
```

---

## 二、Upgrade

### 2.1 升级策略

```python
class UpgradeStrategy(str, Enum):
    """v7 升级策略。"""
    
    BLUE_GREEN = 'blue_green'                      # 蓝绿
    CANARY = 'canary'                              # 金丝雀
    ROLLING = 'rolling'                            # 滚动
    RECREATE = 'recreate'                          # 重建

class UpgradeManager:
    """v7 升级管理器。"""
    
    async def upgrade(
        self,
        from_version: str,
        to_version: str,
        strategy: UpgradeStrategy,
    ) -> UpgradeResult:
        """执行升级。"""
        
        # 1. 预检查
        await self._pre_upgrade_checks(from_version, to_version)
        
        # 2. 备份
        backup = await self._backup_state()
        
        # 3. 应用策略
        if strategy == UpgradeStrategy.BLUE_GREEN:
            result = await self._blue_green_upgrade(to_version)
        
        elif strategy == UpgradeStrategy.CANARY:
            result = await self._canary_upgrade(to_version)
        
        elif strategy == UpgradeStrategy.ROLLING:
            result = await self._rolling_upgrade(to_version)
        
        # 4. 验证
        await self._post_upgrade_validation()
        
        # 5. 清理旧版本
        await self._cleanup_old_version()
        
        return result
```

### 2.2 Schema Migration

```python
class SchemaMigrator:
    """v7 Schema 迁移器。"""
    
    MIGRATIONS = {
        ('v7.0', 'v7.1'): migrate_v70_to_v71,
        ('v7.1', 'v7.2'): migrate_v71_to_v72,
    }
    
    async def migrate(self, target_version: str) -> None:
        """迁移 schema。"""
        
        current = await self.get_current_version()
        
        while current != target_version:
            key = (current, next_version(current))
            if key not in self.MIGRATIONS:
                raise MigrationError(f'no migration from {current}')
            
            migration = self.MIGRATIONS[key]
            
            # 1. 备份
            await self.backup()
            
            # 2. 迁移
            await migration(self)
            
            # 3. 验证
            if not await self._validate_migration():
                await self.rollback()
                raise MigrationValidationError()
            
            current = next_version(current)
```

---

## 三、Rollback

### 3.1 自动回滚

```python
class RollbackManager:
    """v7 回滚管理器。"""
    
    async def auto_rollback_on_failure(
        self,
        threshold: float = 0.05,                    # 5% error rate
    ) -> None:
        """失败时自动回滚。"""
        
        # 监控
        error_rate = await self.metrics.error_rate(window='5m')
        
        if error_rate > threshold:
            log.critical(f'Error rate {error_rate} > threshold, rolling back')
            await self.rollback()
    
    async def rollback(self) -> None:
        """回滚到上一版本。"""
        
        # 1. 切流量到旧版本
        await self.traffic_switcher.switch_to(self.previous_version)
        
        # 2. 恢复数据库
        await self.db.restore_from_backup()
        
        # 3. 恢复配置
        await self.config.restore_from_backup()
        
        # 4. 通知
        await self.notify_admin(RollbackEvent(
            from_version=self.current_version,
            to_version=self.previous_version,
            reason='auto-rollback on high error rate',
        ))
```

---

## 四、Scaling

### 4.1 自动扩缩容

```python
class AutoScaler:
    """v7 自动扩缩容。"""
    
    SCALING_POLICY = {
        'scale_up_threshold': 0.7,                  # CPU > 70%
        'scale_down_threshold': 0.3,                # CPU < 30%
        'min_replicas': 2,
        'max_replicas': 20,
        'cooldown_seconds': 300,
    }
    
    async def monitor_and_scale(self) -> ScaleEvent | None:
        """监控 + 自动扩缩容。"""
        
        metrics = await self.get_metrics()
        
        current_replicas = await self.get_replica_count()
        
        if metrics.avg_cpu > self.SCALING_POLICY['scale_up_threshold']:
            # 扩容
            new_replicas = min(
                current_replicas + 1,
                self.SCALING_POLICY['max_replicas'],
            )
            if new_replicas > current_replicas:
                await self.scale_to(new_replicas)
                return ScaleEvent(kind='up', from_=current_replicas, to=new_replicas)
        
        elif metrics.avg_cpu < self.SCALING_POLICY['scale_down_threshold']:
            # 缩容
            new_replicas = max(
                current_replicas - 1,
                self.SCALING_POLICY['min_replicas'],
            )
            if new_replicas < current_replicas:
                await self.scale_to(new_replicas)
                return ScaleEvent(kind='down', from_=current_replicas, to=new_replicas)
        
        return None
```

### 4.2 水平扩展策略

```python
SCALING_STRATEGIES = {
    'l4_vs_l7': {
        # L4 是 subagent(轻量),L7 是 Orchestrator(重量)
        'l4': {'min': 5, 'max': 50, 'trigger_cpu': 0.6},
        'l7': {'min': 2, 'max': 10, 'trigger_cpu': 0.7},
    },
    'session_based': {
        'metric': 'active_sessions',
        'scale_up_at': 1000,                          # 1000 active sessions
        'scale_down_at': 200,
    },
    'queue_based': {
        'metric': 'kanban_queue_depth',
        'scale_up_at': 100,
        'scale_down_at': 10,
    },
}
```

---

## 五、State Management

### 5.1 状态外部化

```python
class StateManager:
    """v7 状态管理。"""
    
    async def checkpoint(
        self,
        harness: Harness,
    ) -> CheckpointResult:
        """保存 harness 状态快照。"""
        
        state = {
            'harness_name': harness.name,
            'active_sessions': [s.id for s in harness.sessions.list()],
            'session_states': {
                s.id: await s.get_state_snapshot()
                for s in harness.sessions.list()
            },
            'belief_snapshot': await harness.memory.belief_store.snapshot(),
            'skill_library_snapshot': await harness.skill_library.snapshot(),
            'config': harness.config.config,
            'timestamp': utcnow().isoformat(),
        }
        
        # 1. 上传到对象存储
        checkpoint_id = await self.storage.store(state)
        
        # 2. 索引
        await self.index(checkpoint_id, state)
        
        return CheckpointResult(checkpoint_id=checkpoint_id, state=state)
    
    async def restore(self, checkpoint_id: str) -> Harness:
        """从 checkpoint 恢复。"""
        
        state = await self.storage.load(checkpoint_id)
        
        # 创建新 harness
        harness = await HarnessFactory.create(state['config'])
        
        # 恢复 sessions
        for session_id, session_state in state['session_states'].items():
            session = await harness.create_session(name=session_state['name'])
            await session.restore_from(session_state)
        
        return harness
```

---

## 六、监控与告警(运维角度)

### 6.1 关键指标

```python
class OperationalMetrics:
    """v7 运维指标。"""
    
    # 基础设施
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    network_io: float
    
    # 应用
    requests_per_second: float
    avg_response_time: float
    error_rate: float
    active_sessions: int
    
    # 业务
    tasks_completed_per_hour: float
    cost_per_hour: float
    user_satisfaction: float
```

### 6.2 告警规则

```python
ALERTING_RULES = [
    AlertRule(
        name='high_error_rate',
        condition='error_rate > 0.05',
        severity='high',
        channels=['slack', 'pagerduty'],
    ),
    AlertRule(
        name='high_latency',
        condition='p99_latency > 60',
        severity='medium',
        channels=['slack'],
    ),
    AlertRule(
        name='budget_near_limit',
        condition='budget_remaining < 0.1 * budget_total',
        severity='high',
        channels=['email', 'slack'],
    ),
    AlertRule(
        name='down',
        condition='availability < 0.95',
        severity='critical',
        channels=['pagerduty', 'phone'],
    ),
]
```

---

## 七、运维 Runbook

### 7.1 常见 Runbook

```yaml
# runbooks/high_error_rate.md
name: High Error Rate
trigger: error_rate > 5% for 5 minutes
severity: high

steps:
  1. Check Grafana dashboard for error breakdown
  2. Identify error type:
     - LLM API errors: Check provider status page
     - DB errors: Check connection pool, query latency
     - Sandbox errors: Check container health
  3. If LLM API issue:
     - Trigger fallback model
     - Notify users of degraded service
  4. If DB issue:
     - Check connection pool
     - Consider scaling up
  5. If persistent:
     - Initiate rollback
     - Page on-call
```

---

## 八、案例研究

### 8.1 案例:蓝绿部署

```
1. 部署新版本 v7.1.0(blue)
2. 健康检查通过
3. 切 10% 流量到 blue
4. 监控错误率
5. 5 分钟内错误率 < 0.1%
6. 切 100% 流量到 blue
7. 旧版本(green)保留 24h 作 rollback buffer
```

### 8.2 案例:自动扩容

```
当前: 3 replicas, CPU 80%
触发扩容: → 4 replicas
5 分钟后: CPU 75%(不够)
继续扩容: → 5 replicas
CPU 65%(稳定)
```

---

## 九、反思

**反思 1**:零停机升级
- 难但必需
- v7 用蓝绿/金丝雀

**反思 2**:状态迁移
- 跨版本状态需谨慎
- v7 用 migration tool

**反思 3**:扩缩容延迟
- Kubernetes HPA 有延迟
- v7 用 predictive scaling

**反思 4**:成本控制
- 过度扩容浪费
- v7 用 cost-aware scaling

---

> **下一篇**:[111_FALLBACK.md](./111_FALLBACK.md) — Fallback