# 83 · Reliability v7

> v7 Reliability = SLA + 降级 + 灾备 + 监控告警。

---

## 一、SLA 定义

### 1.1 SLA 维度

```python
class SLA(BaseModel):
    """v7 SLA。"""
    
    # 可用性
    availability_target: float = 0.999              # 99.9%
    max_downtime_per_month_minutes: int = 43       # 30天 × 24h × 60min × 0.001
    
    # 延迟
    p50_latency_seconds: float = 1.0
    p95_latency_seconds: float = 5.0
    p99_latency_seconds: float = 30.0
    
    # 吞吐
    requests_per_second: int = 100
    concurrent_sessions: int = 1000
    
    # 错误率
    error_rate_target: float = 0.001               # < 0.1%
    
    # 恢复
    rpo_seconds: int = 3600                       # Recovery Point Objective(1 hour)
    rto_seconds: int = 14400                      # Recovery Time Objective(4 hours)
```

### 1.2 SLA 监控

```python
class SLAMonitor:
    """v7 SLA 监控器。"""
    
    async def measure(self) -> SLAMeasurement:
        """测量 SLA 指标。"""
        
        return SLAMeasurement(
            availability=await self._measure_availability(),
            p50_latency=await self._measure_latency(percentile=50),
            p95_latency=await self._measure_latency(percentile=95),
            p99_latency=await self._measure_latency(percentile=99),
            rps=await self._measure_rps(),
            error_rate=await self._measure_error_rate(),
            achieved_at=utcnow(),
        )
    
    async def check_slo(self, sla: SLA) -> SLOStatus:
        """检查 SLO(用 SLI 实测值)。"""
        
        measurement = await self.measure()
        
        violations = []
        if measurement.availability < sla.availability_target:
            violations.append(SLOViolation(
                metric='availability',
                target=sla.availability_target,
                actual=measurement.availability,
            ))
        
        if measurement.p99_latency > sla.p99_latency_seconds:
            violations.append(SLOViolation(
                metric='p99_latency',
                target=sla.p99_latency_seconds,
                actual=measurement.p99_latency,
            ))
        
        return SLOStatus(
            violated=bool(violations),
            violations=violations,
        )
```

---

## 二、降级策略

### 2.1 降级级别

```python
class DegradationLevel(str, Enum):
    """v7 降级级别。"""
    
    NONE = 'none'                                  # 正常
    L1 = 'level_1'                                  # 轻微降级
    L2 = 'level_2'                                  # 中度降级
    L3 = 'level_3'                                  # 重度降级
    EMERGENCY = 'emergency'                          # 紧急

class DegradationPolicy(BaseModel):
    """降级策略。"""
    
    # 触发条件
    triggers: list[DegradationTrigger]
    
    # 动作
    actions: list[DegradationAction]
    
    # 自动 vs 手动
    auto_apply: bool = False

DEGRADATION_POLICIES = {
    DegradationLevel.L1: DegradationPolicy(
        triggers=[
            DegradationTrigger(metric='cache_hit_rate', comparator='<', threshold=0.7),
            DegradationTrigger(metric='avg_latency', comparator='>', threshold=5.0),
        ],
        actions=[
            DegradationAction('disable_expensive_tools'),
            DegradationAction('reduce_model_to_haiku'),
        ],
        auto_apply=True,
    ),
    DegradationLevel.L2: DegradationPolicy(
        triggers=[
            DegradationTrigger(metric='error_rate', comparator='>', threshold=0.05),
            DegradationTrigger(metric='p99_latency', comparator='>', threshold=60.0),
        ],
        actions=[
            DegradationAction('enable_aggressive_caching'),
            DegradationAction('disable_non_essential_features'),
        ],
        auto_apply=True,
    ),
    DegradationLevel.L3: DegradationPolicy(
        triggers=[
            DegradationTrigger(metric='availability', comparator='<', threshold=0.95),
        ],
        actions=[
            DegradationAction('enable_read_only_mode'),
            DegradationAction('notify_admin'),
        ],
        auto_apply=False,                            # 需管理员确认
    ),
    DegradationLevel.EMERGENCY: DegradationPolicy(
        triggers=[
            DegradationTrigger(metric='availability', comparator='<', threshold=0.5),
        ],
        actions=[
            DegradationAction('failover_to_backup_region'),
            DegradationAction('page_oncall'),
        ],
        auto_apply=True,
    ),
}
```

### 2.2 自动降级执行器

```python
class AutoDegradationEngine:
    """v7 自动降级引擎。"""
    
    async def monitor_and_apply(self) -> list[DegradationEvent]:
        """监控 + 应用降级。"""
        
        measurements = await self.sla_monitor.measure()
        events = []
        
        for level, policy in DEGRADATION_POLICIES.items():
            if self._should_trigger(policy.triggers, measurements):
                if policy.auto_apply:
                    event = await self._apply_degradation(level, policy.actions)
                    events.append(event)
                else:
                    # 询问管理员
                    await self.notify_admin(level, policy.actions)
        
        return events
    
    async def _apply_degradation(
        self,
        level: DegradationLevel,
        actions: list[DegradationAction],
    ) -> DegradationEvent:
        """应用降级。"""
        
        for action in actions:
            await self._execute_action(action)
        
        return DegradationEvent(
            level=level,
            actions=actions,
            timestamp=utcnow(),
        )
    
    async def _execute_action(self, action: DegradationAction) -> None:
        """执行降级动作。"""
        
        if action.name == 'disable_expensive_tools':
            # 禁用昂贵工具
            self.tool_registry.disable_by_cost(threshold=0.10)
        
        elif action.name == 'reduce_model_to_haiku':
            # 切到便宜模型
            self.model_registry.set_default('claude-haiku-4-5')
        
        elif action.name == 'enable_aggressive_caching':
            self.cache.enable_aggressive_mode()
        
        # ...
```

---

## 三、Failover

### 3.1 Failover 策略

```python
class FailoverManager:
    """v7 Failover 管理器。"""
    
    async def check_and_failover(self) -> bool:
        """检查 + 故障转移。"""
        
        # 检查主节点健康
        if await self.is_healthy(self.primary):
            return False
        
        # 主节点不健康 → 切到备份
        log.warning(f'Primary {self.primary} unhealthy, failing over')
        
        # 1. 选择备份
        backup = await self.select_backup()
        
        # 2. 同步状态
        await self.sync_state(self.primary, backup)
        
        # 3. 切流量
        await self.redirect_traffic(backup)
        
        # 4. 通知
        await self.notify_admin(FailoverEvent(
            from_=self.primary,
            to=backup,
            timestamp=utcnow(),
        ))
        
        return True
```

---

## 四、灾备(Disaster Recovery)

详见 [113_DISASTER_RECOVERY.md](./113_DISASTER_RECOVERY.md)。

```python
class DisasterRecoveryManager:
    """v7 灾备管理器。"""
    
    async def backup(self) -> BackupResult:
        """备份。"""
        
        backup_id = BackupId(ulid())
        
        # 1. 数据库快照
        db_snapshot = await self.db.snapshot()
        
        # 2. 文件系统快照
        fs_snapshot = await self.fs.snapshot()
        
        # 3. 配置快照
        config_snapshot = await self.config.snapshot()
        
        # 4. 上传到异地存储
        await self.upload_to_offsite(backup_id, {
            'db': db_snapshot,
            'fs': fs_snapshot,
            'config': config_snapshot,
        })
        
        return BackupResult(
            backup_id=backup_id,
            size_bytes=...,
            timestamp=utcnow(),
        )
```

---

## 五、监控告警

```python
class AlertManager:
    """v7 告警管理器。"""
    
    async def alert(
        self,
        severity: Literal['info', 'warning', 'error', 'critical'],
        message: str,
        details: dict,
    ) -> None:
        """发送告警。"""
        
        alert = Alert(
            severity=severity,
            message=message,
            details=details,
            timestamp=utcnow(),
        )
        
        # 1. 记录
        await self.alert_store.add(alert)
        
        # 2. 去重
        if await self._is_duplicate(alert):
            return
        
        # 3. 路由
        channels = self._route_channels(severity)
        for channel in channels:
            await self._send(channel, alert)
        
        # 4. 升级(若未 ack)
        if severity == 'critical':
            await self._schedule_escalation(alert)
```

### 5.1 告警路由

```python
ALERT_ROUTING = {
    'info': ['slack-channel'],
    'warning': ['slack-channel', 'pagerduty-low'],
    'error': ['slack-channel', 'pagerduty-medium', 'email-oncall'],
    'critical': ['slack-channel', 'pagerduty-high', 'phone-call', 'sms'],
}
```

---

## 六、Capacity Planning

```python
class CapacityPlanner:
    """v7 容量规划。"""
    
    async def forecast(self, days_ahead: int = 30) -> CapacityForecast:
        """容量预测。"""
        
        # 1. 历史数据
        history = await self.metrics_store.history(days=90)
        
        # 2. 预测
        forecast = self._forecast_with_arima(history, days_ahead)
        
        # 3. 瓶颈识别
        bottlenecks = self._identify_bottlenecks(forecast)
        
        # 4. 建议
        recommendations = self._generate_recommendations(forecast, bottlenecks)
        
        return CapacityForecast(
            period_days=days_ahead,
            forecast=forecast,
            bottlenecks=bottlenecks,
            recommendations=recommendations,
        )
```

---

## 七、案例研究

### 7.1 案例:LLM API 故障 → Failover

```
主: Anthropic API
备份: OpenAI API

1. Anthropic API 超时(error rate > 50%)
2. AutoDegradationEngine 检测
3. 触发 emergency degradation
4. 切到 OpenAI API
5. 同步 session state
6. 通知管理员
```

### 7.2 案例:Cache hit rate 下降 → 降级

```
cache hit rate: 0.5(< 0.7 阈值)

1. AutoDegradationEngine 检测
2. 触发 L1 degradation
3. 启用 aggressive caching
4. 切换到便宜的 model
5. 禁用昂贵工具
```

---

## 八、与其他不变量集成

| 不变量 | Reliability 关系 |
|--------|-----------------|
| I-9 Liveness | SLA 监控 |
| I-3 Replayable | 灾备 |

---

## 九、反思

**反思 1**:SLA 制定
- 太严格 → 成本高
- v7 提供参考 SLA

**反思 2**:降级粒度
- 太粗 → 影响正常用户
- 太细 → 难管理

**反思 3**:Failover 成本
- 切流量有抖动
- v7 用渐进式

**反思 4**:内部 SLA
- 组件间 SLA 易忽略
- v7 用 SLO

---

> **下一篇**:[84_EVALUATION.md](./84_EVALUATION.md) — Evaluation