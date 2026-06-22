# 112 · Recovery 策略 v7

> v7 Recovery = 检查点恢复 + Saga 回滚 + 状态重建 + 自我修复。

---

## 一、Recovery 框架

### 1.1 恢复级别

```
L0: Session 内 recovery
   - Re-execute current operation
   - Use cached state
L1: Checkpoint recovery
   - Restore from last checkpoint
   - Replay from msg_id
L2: Goal recovery
   - Restore from goal-level checkpoint
   - Reset all sub-operations
L3: System recovery
   - Full system restart
   - Rebuild from log
```

---

## 二、Checkpoint Recovery

### 2.1 自动 Checkpoint

```python
class CheckpointManager:
    """v7 Checkpoint 管理器。"""
    
    DEFAULT_CHECKPOINT_INTERVAL = 300              # 5 分钟
    
    async def auto_checkpoint_loop(self, session: Session) -> None:
        """自动 checkpoint 循环。"""
        
        while True:
            await asyncio.sleep(self.DEFAULT_CHECKPOINT_INTERVAL)
            await self.checkpoint(session)
    
    async def checkpoint(
        self,
        session: Session,
    ) -> CheckpointResult:
        """保存 checkpoint。"""
        
        state = await session.get_full_state()
        
        checkpoint = Checkpoint(
            id=CheckpointId(ulid()),
            thread_id=session.thread_id,
            msg_id_at=session.last_msg_id,
            state_snapshot=gzip_json(state),
            created_at=utcnow(),
            schema_version=CURRENT_SCHEMA_VERSION,
        )
        
        await self.store.save(checkpoint)
        
        # 清理旧 checkpoint(保留最近 10)
        await self._cleanup_old_checkpoints(session.session_id, keep=10)
        
        return CheckpointResult(
            checkpoint_id=checkpoint.id,
            size_bytes=len(checkpoint.state_snapshot),
        )
```

### 2.2 恢复

```python
class RecoveryEngine:
    """v7 Recovery Engine。"""
    
    async def recover_to_checkpoint(
        self,
        session: Session,
        checkpoint_id: CheckpointId,
    ) -> Session:
        """恢复到指定 checkpoint。"""
        
        # 1. 加载 checkpoint
        checkpoint = await self.store.load(checkpoint_id)
        
        # 2. 解压 + 验证
        state = gunzip_json(checkpoint.state_snapshot)
        state = self._validate_state(state)
        
        # 3. 重建 session
        new_state = await self._rebuild_session(session, state)
        
        # 4. 重放后续 messages
        async for msg in self.bus.read_after(checkpoint.msg_id):
            new_state = await self._replay_message(new_state, msg)
        
        return new_state
    
    async def _replay_message(
        self,
        state: KernelState,
        msg: Message,
    ) -> KernelState:
        """重放单条 message。"""
        
        if msg.type == MessageType.GOAL_ACHIEVE:
            state.task.status = TaskStatus.COMPLETED
        elif msg.type == MessageType.BELIEF_ASSERT:
            state.beliefs.append(msg.payload.belief)
        # ... 其他消息类型
        
        return state
```

---

## 三、Saga 回滚

详见 [15_TASK_LIFECYCLE.md §8](./15_TASK_LIFECYCLE.md)。

### 3.1 Saga 实现

```python
class SagaManager:
    """v7 Saga 管理器。"""
    
    async def execute_with_compensation(
        self,
        saga: Saga,
    ) -> SagaResult:
        """执行 saga,失败时反向补偿。"""
        
        completed = []
        compensation_log = []
        
        try:
            for step in saga.steps:
                result = await step.execute()
                completed.append(step)
                compensation_log.append(result.compensation)
            
            return SagaResult(success=True, completed=completed)
        
        except Exception as e:
            # 反向补偿
            for step, compensation in zip(reversed(completed), reversed(compensation_log)):
                try:
                    await compensation.execute()
                except Exception as comp_e:
                    log.error(f'Compensation for {step.name} failed: {comp_e}')
                    # 记录但继续补偿
            
            return SagaResult(success=False, error=e, compensated=True)
```

### 3.2 Saga 模式

```python
# 例:用户注册
registration_saga = Saga(
    name='user_registration',
    steps=[
        SagaStep(
            name='create_user',
            execute=create_user_in_db,
            compensation=delete_user_from_db,
        ),
        SagaStep(
            name='create_wallet',
            execute=create_user_wallet,
            compensation=delete_user_wallet,
        ),
        SagaStep(
            name='send_welcome_email',
            execute=send_welcome_email,
            compensation=send_apology_email,
        ),
    ],
)
```

---

## 四、自我修复(Self-healing)

### 4.1 自我修复分类

```python
class SelfHealingLevel(str, Enum):
    """v7 自修复级别。"""
    
    AUTO = 'auto'                                  # 自动修复
    SEMI_AUTO = 'semi_auto'                        # 半自动(确认后修)
    MANUAL = 'manual'                              # 需人工

class SelfHealer:
    """v7 自修复器。"""
    
    async def diagnose_and_heal(
        self,
        state: SystemState,
    ) -> HealingResult:
        """诊断并修复。"""
        
        # 1. 诊断
        diagnosis = await self.diagnose(state)
        
        # 2. 找修复方案
        healing_plan = await self._plan_healing(diagnosis)
        
        # 3. 应用
        if healing_plan.level == SelfHealingLevel.AUTO:
            await self._apply_healing(healing_plan)
        elif healing_plan.level == SelfHealingLevel.SEMI_AUTO:
            confirmed = await ask_user(f'Apply healing: {healing_plan}?')
            if confirmed:
                await self._apply_healing(healing_plan)
        
        return HealingResult(
            diagnosis=diagnosis,
            plan=healing_plan,
            applied=healing_plan.level != SelfHealingLevel.MANUAL,
        )
    
    async def diagnose(self, state: SystemState) -> Diagnosis:
        """诊断系统。"""
        
        issues = []
        
        # 检查 cache hit rate
        if state.metrics.cache_hit_rate < 0.5:
            issues.append(Issue(
                kind='cache_miss_high',
                recommendation='review_cache_strategy',
            ))
        
        # 检查 error rate
        if state.metrics.error_rate > 0.05:
            issues.append(Issue(
                kind='high_error_rate',
                recommendation='investigate_errors',
            ))
        
        # 检查 cost
        if state.metrics.cost_per_task > state.baseline_cost * 2:
            issues.append(Issue(
                kind='cost_overrun',
                recommendation='optimize_prompts',
            ))
        
        return Diagnosis(issues=issues)
```

---

## 五、LLM 输出修复

```python
class LLMOutputRepairer:
    """v7 LLM 输出修复器。"""
    
    async def repair(
        self,
        raw_output: str,
        expected_schema: type,
    ) -> Any:
        """修复 LLM 输出。"""
        
        # 1. 直接解析
        try:
            return expected_schema.model_validate_json(raw_output)
        except ValidationError:
            pass
        
        # 2. 提取 JSON 子串
        extracted = self._extract_json(raw_output)
        if extracted:
            try:
                return expected_schema.model_validate_json(extracted)
            except ValidationError:
                pass
        
        # 3. 用 LLM 修复
        repaired = await self._llm_repair(raw_output, expected_schema)
        try:
            return expected_schema.model_validate_json(repaired)
        except ValidationError:
            pass
        
        # 4. 失败
        raise LLMOutputRepairFailedError(...)
    
    async def _llm_repair(
        self,
        raw_output: str,
        expected_schema: type,
    ) -> str:
        """用 LLM 修复输出。"""
        
        prompt = REPAIR_PROMPT.format(
            output=raw_output,
            schema=expected_schema.model_json_schema(),
        )
        
        response = await llm.generate(prompt, schema=RepairSchema)
        return response.repaired_output
```

---

## 六、State Corruption 恢复

```python
class StateCorruptionRecoverer:
    """v7 状态损坏恢复器。"""
    
    async def detect_and_recover(
        self,
        session: Session,
    ) -> RecoveryResult:
        """检测状态损坏并恢复。"""
        
        # 1. 校验
        is_valid = await self._validate_state_integrity(session)
        
        if is_valid:
            return RecoveryResult(action='no_recovery_needed')
        
        # 2. 检测损坏级别
        if await self._is_minor_corruption(session):
            # 轻微 → 尝试自动修复
            fixed = await self._auto_repair(session)
            if fixed:
                return RecoveryResult(action='auto_repaired')
        
        # 3. 严重 → 恢复到 checkpoint
        checkpoint = await self._find_last_valid_checkpoint(session)
        
        if checkpoint:
            await self._restore_from_checkpoint(session, checkpoint)
            return RecoveryResult(action='checkpoint_restored', checkpoint_id=checkpoint.id)
        
        # 4. 没有 checkpoint → 重建
        await self._rebuild_from_log(session)
        return RecoveryResult(action='rebuilt_from_log')
```

---

## 七、LLM 提供商切换

```python
class ProviderSwitcher:
    """v7 LLM Provider 自动切换。"""
    
    HEALTH_CHECK_INTERVAL = 60                     # 秒
    
    async def monitor_and_switch(self) -> None:
        """监控 + 自动切换。"""
        
        while True:
            await asyncio.sleep(self.HEALTH_CHECK_INTERVAL)
            
            for provider in self.providers:
                health = await self._check_health(provider)
                
                if not health.healthy:
                    log.warning(f'Provider {provider.name} unhealthy: {health.reason}')
                    
                    # 切流量
                    await self._redirect_traffic_away_from(provider)
                    
                    # 通知
                    await self.notify_admin(ProviderIssue(provider.name))
                    
                    # 定期重试
                    asyncio.create_task(self._try_recover_provider(provider))
```

---

## 八、案例研究

### 8.1 案例:Saga 回滚

```
任务: 用户注册
1. 创建用户 → 成功
2. 创建钱包 → 失败(余额不足?)
3. 反向补偿:
   a. 删除用户 → 成功
最终: 用户不存在,无副作用
```

### 8.2 案例:自我修复

```
检测: cache hit rate 持续低于 50%
诊断: System prompt 不稳定(经常变)
修复: 锁定 system prompt,所有动态内容走 user message
效果: cache hit rate → 92%
```

---

## 九、与其他组件集成

| 组件 | Recovery 集成 |
|------|--------------|
| Failure Modes | 失败检测 |
| Resilience | 多层恢复 |
| Safety | 紧急停止 |

---

## 十、反思

**反思 1**:Checkpoint 开销
- 频繁 checkpoint 慢
- v7 用 adaptive interval

**反思 2**:Saga 复杂度
- 补偿逻辑难写
- v7 提供框架

**反思 3**:自动修复风险
- 自动修复可能引入新问题
- v7 用 self-healing level

**反思 4**:恢复测试
- 必须测试恢复路径
- v7 chaos engineering

---

> **下一篇**:[113_DISASTER_RECOVERY.md](./113_DISASTER_RECOVERY.md) — Disaster Recovery