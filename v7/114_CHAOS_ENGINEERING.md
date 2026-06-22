# 114 · Chaos Engineering v7

> v7 Chaos Engineering = 故障注入 + 恢复验证 + 韧性提升。

---

## 一、Chaos Engineering 原则

### 1.1 核心思想

- 在生产环境主动注入故障
- 观察系统响应
- 改进韧性
- 验证 SLA / SLO

### 1.2 v7 Chaos 原则

- **安全第一**:用 blast radius 控制
- **假设驱动**:基于假设设计实验
- **可观测**:实时监控
- **快速回滚**:实验可立即停止

---

## 二、Chaos 实验设计

### 2.1 实验模板

```python
class ChaosExperiment(BaseModel):
    """v7 Chaos 实验。"""
    
    id: ExperimentId
    name: str
    description: str
    
    # 假设
    hypothesis: str
    
    # 实验参数
    blast_radius: BlastRadius
    fault_type: FaultType
    fault_params: dict
    
    # 持续
    duration_minutes: int
    
    # 监控
    metrics_to_monitor: list[str]
    success_criteria: list[AcceptanceCriterion]
    
    # 回滚
    rollback_strategy: RollbackStrategy
    
    # 元数据
    created_at: datetime
    created_by: ComponentId
    last_run: datetime | None
```

### 2.2 故障类型

```python
class FaultType(str, Enum):
    """v7 故障类型。"""
    
    # LLM 相关
    LLM_LATENCY = 'llm_latency'                    # 增加延迟
    LLM_ERROR_RATE = 'llm_error_rate'              # 增加错误
    LLM_HALLUCINATION = 'llm_hallucination'        # 注入幻觉
    LLM_RATE_LIMIT = 'llm_rate_limit'              # 限流
    
    # 服务相关
    SERVICE_DOWN = 'service_down'                  # 服务宕机
    SERVICE_SLOW = 'service_slow'                  # 服务变慢
    SERVICE_WRONG_RESPONSE = 'service_wrong_response'  # 错误响应
    
    # 资源相关
    CPU_PRESSURE = 'cpu_pressure'                  # CPU 高负载
    MEMORY_PRESSURE = 'memory_pressure'            # 内存高负载
    DISK_FULL = 'disk_full'                        # 磁盘满
    NETWORK_LATENCY = 'network_latency'            # 网络延迟
    NETWORK_PARTITION = 'network_partition'        # 网络分区
    
    # 数据相关
    DATA_CORRUPTION = 'data_corruption'            # 数据损坏
    DATA_LOSS = 'data_loss'                       # 数据丢失
    
    # 安全相关
    PERMISSION_DENIED = 'permission_denied'        # 权限被拒
    SECURITY_BREACH = 'security_breach'            # 安全漏洞
```

---

## 三、Chaos 工具

### 3.1 故障注入器

```python
class FaultInjector:
    """v7 故障注入器。"""
    
    def __init__(self):
        self.active_faults: dict[FaultType, ActiveFault] = {}
    
    async def inject(
        self,
        fault_type: FaultType,
        params: dict,
        duration_seconds: int,
        blast_radius: BlastRadius,
    ) -> FaultInjection:
        """注入故障。"""
        
        # 1. 创建 fault
        fault = ActiveFault(
            id=FaultId(ulid()),
            type=fault_type,
            params=params,
            started_at=utcnow(),
            expires_at=utcnow() + timedelta(seconds=duration_seconds),
            blast_radius=blast_radius,
        )
        
        # 2. 应用
        await self._apply_fault(fault)
        
        # 3. 记录
        self.active_faults[fault.id] = fault
        
        # 4. 调度自动恢复
        asyncio.create_task(self._auto_recover(fault))
        
        return FaultInjection(fault_id=fault.id, fault=fault)
    
    async def _apply_fault(self, fault: ActiveFault) -> None:
        """应用故障。"""
        
        if fault.type == FaultType.LLM_LATENCY:
            # 增加 LLM 延迟
            await self.llm_client.inject_latency(fault.params['delay_ms'])
        
        elif fault.type == FaultType.LLM_ERROR_RATE:
            # 增加错误率
            await self.llm_client.inject_error_rate(fault.params['rate'])
        
        elif fault.type == FaultType.SERVICE_DOWN:
            # 服务宕机
            service_name = fault.params['service']
            await self.service_registry.stop(service_name)
        
        elif fault.type == FaultType.CPU_PRESSURE:
            # CPU 高负载
            await self.load_generator.start_cpu_load(
                duration_seconds=fault.duration_seconds,
                target_load=fault.params['load'],
            )
        
        # ... 其他
    
    async def _auto_recover(self, fault: ActiveFault) -> None:
        """自动恢复。"""
        
        await asyncio.sleep((fault.expires_at - utcnow()).total_seconds())
        
        await self._revert_fault(fault)
        del self.active_faults[fault.id]
```

### 3.2 Blast Radius 控制

```python
class BlastRadius(BaseModel):
    """v7 Chaos Blast Radius。"""
    
    # 影响范围
    scope: Literal['single_session', 'single_user', 'single_region', 'all']
    percentage: float = 1.0                          # 影响百分比
    
    # 安全限制
    max_cost_usd: float = 100.0
    max_duration_minutes: int = 60
    require_approval: bool = True
    
    # 自动回滚
    auto_rollback_on_breach: bool = True

BLAST_RADIUS_PRESETS = {
    'low': BlastRadius(scope='single_session', percentage=1.0, max_cost_usd=10),
    'medium': BlastRadius(scope='single_user', percentage=10.0, max_cost_usd=50),
    'high': BlastRadius(scope='single_region', percentage=25.0, max_cost_usd=200),
    'critical': BlastRadius(scope='all', percentage=100.0, max_cost_usd=1000, require_approval=True),
}
```

---

## 四、Chaos 实验运行

### 4.1 实验 Runner

```python
class ChaosExperimentRunner:
    """v7 Chaos Experiment Runner。"""
    
    async def run(
        self,
        experiment: ChaosExperiment,
    ) -> ExperimentResult:
        """运行实验。"""
        
        # 1. 安全检查
        if not await self._safety_check(experiment):
            raise UnsafeExperimentError(...)
        
        # 2. 基线测量
        baseline = await self._measure_baseline(experiment.metrics_to_monitor)
        
        # 3. 启动监控
        monitor_task = asyncio.create_task(
            self._monitor(experiment.metrics_to_monitor, experiment.success_criteria)
        )
        
        # 4. 注入故障
        injection = await self.fault_injector.inject(
            fault_type=experiment.fault_type,
            params=experiment.fault_params,
            duration_seconds=experiment.duration_minutes * 60,
            blast_radius=experiment.blast_radius,
        )
        
        # 5. 等待 + 监控
        await asyncio.sleep(experiment.duration_minutes * 60)
        
        # 6. 停止监控
        monitor_result = await monitor_task
        
        # 7. 恢复
        await self.fault_injector._revert_fault(injection.fault)
        
        # 8. 验证假设
        hypothesis_validated = self._evaluate_hypothesis(baseline, monitor_result)
        
        return ExperimentResult(
            experiment_id=experiment.id,
            success=experiment.success_criteria == monitor_result.criteria_passed,
            hypothesis_validated=hypothesis_validated,
            baseline=baseline,
            during_fault=monitor_result,
            observations=monitor_result.observations,
        )
```

### 4.2 实验报告

```python
class ExperimentReport(BaseModel):
    """v7 Chaos Experiment Report。"""
    
    experiment: ChaosExperiment
    timestamp: datetime
    
    # 结果
    success: bool
    hypothesis_validated: bool
    
    # 数据
    baseline_metrics: dict[str, float]
    during_fault_metrics: dict[str, float]
    
    # 观察
    observations: list[str]
    
    # 改进建议
    improvements: list[ImprovementSuggestion]
    
    # 后续行动
    follow_up_actions: list[Action]
```

---

## 五、典型实验

### 5.1 实验:LLM API 故障

```python
exp_llm_failure = ChaosExperiment(
    name='LLM API Failure',
    description='Simulate Anthropic API outage',
    hypothesis='System should gracefully degrade to fallback model within 30s',
    
    blast_radius=BLAST_RADIUS_PRESETS['low'],
    fault_type=FaultType.LLM_ERROR_RATE,
    fault_params={'rate': 1.0, 'provider': 'anthropic'},
    duration_minutes=10,
    
    metrics_to_monitor=[
        'error_rate',
        'avg_response_time',
        'fallback_model_used',
        'user_satisfaction',
    ],
    
    success_criteria=[
        Criterion(metric='error_rate', threshold=0.01, comparator='<'),
        Criterion(metric='avg_response_time', threshold=10, comparator='<'),
        Criterion(metric='fallback_used', threshold=1.0, comparator='=='),
    ],
)
```

### 5.2 实验:Database 故障

```python
exp_db_failure = ChaosExperiment(
    name='Database Connection Failure',
    description='Simulate database unreachable',
    hypothesis='System should switch to read-only mode and serve cached data',
    
    blast_radius=BLAST_RADIUS_PRESETS['medium'],
    fault_type=FaultType.SERVICE_DOWN,
    fault_params={'service': 'postgres'},
    duration_minutes=5,
    
    metrics_to_monitor=[
        'request_failure_rate',
        'cached_data_served_pct',
        'user_facing_errors',
    ],
    
    success_criteria=[
        Criterion(metric='cached_served_pct', threshold=0.9, comparator='>'),
        Criterion(metric='user_facing_errors', threshold=0.1, comparator='<'),
    ],
)
```

### 5.3 实验:Network Partition

```python
exp_network_partition = ChaosExperiment(
    name='Network Partition',
    description='Simulate network partition between v7 instances',
    hypothesis='Split-brain detection should prevent inconsistent state',
    
    blast_radius=BLAST_RADIUS_PRESETS['high'],
    fault_type=FaultType.NETWORK_PARTITION,
    fault_params={
        'partition_groups': [['instance-1'], ['instance-2', 'instance-3']],
        'duration_seconds': 300,
    },
    
    success_criteria=[
        Criterion(metric='split_brain_detected', threshold=1.0, comparator='=='),
        Criterion(metric='data_inconsistency', threshold=0.0, comparator='=='),
    ],
)
```

---

## 六、Game Day

### 6.1 Game Day 组织

```python
class GameDay:
    """v7 Game Day(全员 chaos day)。"""
    
    async def run(self) -> GameDayResult:
        """运行 Game Day。"""
        
        # 1. 准备
        # 通知团队
        # 准备回滚
        # 监控系统就绪
        
        # 2. 多个 chaos 实验
        experiments = [
            exp_llm_failure,
            exp_db_failure,
            exp_cache_failure,
            exp_network_partition,
        ]
        
        results = []
        for exp in experiments:
            result = await self.runner.run(exp)
            results.append(result)
            
            # 每个实验后恢复
        
        # 3. 总结
        # - 哪些假设被验证
        # - 哪些失败
        # - 改进建议
        
        return GameDayResult(
            experiments=results,
            summary=self._summarize(results),
            action_items=self._generate_action_items(results),
        )
```

---

## 七、混沌 + 韧性

```python
class ResilienceScore:
    """v7 韧性评分。"""
    
    async def compute(self) -> ResilienceMetrics:
        """计算韧性指标。"""
        
        # 最近 chaos 实验结果
        recent_experiments = await self.experiment_store.recent(days=90)
        
        # 韧性评分
        score = (
            recent_experiments.success_rate * 0.4 +
            recent_experiments.hypothesis_validation_rate * 0.3 +
            recent_experiments.recovery_time_score * 0.3
        )
        
        return ResilienceMetrics(
            score=score,
            recent_experiments=len(recent_experiments),
            weakest_components=self._identify_weak_components(recent_experiments),
            improvement_suggestions=self._suggest_improvements(recent_experiments),
        )
```

---

## 八、案例研究

### 8.1 案例:LLM Failure Chaos Test

```
实验: 注入 100% LLM error rate
预期: 系统切到 fallback model
实际:
- 0-5s: 系统检测到主 model 失败
- 5-10s: 自动切到 fallback
- 10s+: 所有请求正常处理
结果: 假设验证 ✓
改进: fallback 切得太慢(应该 < 5s)
```

### 8.2 案例:Database Slow

```
实验: 注入数据库 5s 延迟
预期: 系统应优雅降级
实际:
- 慢查询超时,但用户请求不超时
- 但用户感觉"卡"
改进: 增加 client-side timeout + 显示进度
```

---

## 九、与其他组件集成

| 组件 | 集成 |
|------|------|
| Reliability | 验证 SLA |
| Recovery | 验证恢复 |
| Safety | 安全测试 |

---

## 十、反思

**反思 1**:生产实验风险
- 可能影响真实用户
- v7 用 blast radius

**反思 2**:假设驱动 vs 随机
- 随机注入效率低
- v7 用假设驱动

**反思 3**:实验频率
- 太频繁 = 干扰
- v7 每月 1-2 次

**反思 4**:文化
- Chaos 需要团队支持
- v7 用 Game Day

---

> **下一篇**:[122_PHASE_DELIVERABLES.md](./122_PHASE_DELIVERABLES.md) — Phase 交付物