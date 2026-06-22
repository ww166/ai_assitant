# 37 · 死锁检测与恢复(Deadlock Detection & Recovery)

> **v7 核心创新**——形式化保证不变量 I-10(Deadlock-free)。
> 多 Agent 共享资源时,用 Wait-For Graph + 银行家算法 + Wound-Wait 协议保证无死锁。

---

## 一、为什么需要形式化死锁检测

### 1.1 多 Agent 死锁场景

当多个 Agent 互相等待资源时:

```
Agent A holds R1, waits for R2
Agent B holds R2, waits for R1
→ 死锁!
```

### 1.2 v7 不变量 I-10

∀ system_state: (¬has_circular_wait(state) ∨ recovery_initiated(state, T_deadlock))

由 T-3 死锁检测定理:O(V+E) 检测。

---

## 二、Wait-For Graph (WFG)

### 2.1 定义

```
WFG G = (V, E)
- V = Agents (持有或等待资源的 Agent)
- E = { (a, b) | a waits for resource held by b }
```

### 2.2 维护 WFG

```python
class WaitForGraph:
    """v7 Wait-For Graph。"""
    
    def __init__(self):
        self.edges: dict[AgentId, set[AgentId]] = {}
        self.held: dict[AgentId, set[ResourceId]] = {}
        self.waiting: dict[AgentId, ResourceId | None] = {}
    
    def add_wait(self, agent: AgentId, resource: ResourceId) -> None:
        """Agent 等待资源。"""
        holder = self._find_holder(resource)
        if holder:
            self.edges.setdefault(agent, set()).add(holder)
        self.waiting[agent] = resource
    
    def remove_wait(self, agent: AgentId) -> None:
        """Agent 不再等待。"""
        self.edges.pop(agent, None)
        self.waiting.pop(agent, None)
    
    def add_hold(self, agent: AgentId, resource: ResourceId) -> None:
        """Agent 持有资源。"""
        self.held.setdefault(agent, set()).add(resource)
    
    def remove_hold(self, agent: AgentId, resource: ResourceId) -> None:
        """Agent 释放资源。"""
        self.held[agent].discard(resource)
        if not self.held[agent]:
            del self.held[agent]
```

### 2.3 死锁检测(T-3)

```python
def detect_deadlock(wfg: WaitForGraph) -> list[list[AgentId]]:
    """DFS 检测环。O(V+E)。"""
    visited = set()
    rec_stack = set()
    cycles = []
    
    def dfs(node: AgentId, path: list[AgentId]) -> None:
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for neighbor in wfg.edges.get(node, set()):
            if neighbor not in visited:
                dfs(neighbor, path)
            elif neighbor in rec_stack:
                # 找到环
                cycle_start = path.index(neighbor)
                cycles.append(path[cycle_start:] + [neighbor])
        
        path.pop()
        rec_stack.remove(node)
    
    for node in list(wfg.edges.keys()):
        if node not in visited:
            dfs(node, [])
    
    return cycles
```

---

## 三、死锁恢复策略

### 3.1 4 种策略对比

| 策略 | 描述 | 优点 | 缺点 |
|------|------|------|------|
| **Kill Agent** | 强制终止一个 Agent | 简单 | 数据丢失 |
| **Rollback** | 回滚到 checkpoint | 保留数据 | 慢 |
| **Preempt** | 抢占资源 | 优雅 | 可能 starvation |
| **Banker's** | 银行家算法 | 预防 | 资源限制 |

### 3.2 v7 默认策略:Preempt + Priority Inheritance

```python
class DeadlockRecovery:
    """v7 死锁恢复。"""
    
    async def recover(
        self,
        cycle: list[AgentId],
        state: SystemState,
    ) -> RecoveryResult:
        """恢复死锁。"""
        
        # 1. 选牺牲 Agent(优先级最低)
        victim = min(cycle, key=lambda a: state.agents[a].priority)
        
        # 2. 抢占 victim 持有的所有资源
        resources = list(state.agents[victim].held_resources)
        
        for resource in resources:
            await self.preempt(victim, resource)
        
        # 3. 通知 victim 暂停
        await state.agents[victim].pause(reason='deadlock_victim')
        
        # 4. 重新分配资源
        for resource in resources:
            next_waiter = self._find_next_waiter(resource, exclude=[victim])
            if next_waiter:
                await self.grant(next_waiter, resource)
        
        # 5. victim 重新尝试(可降级)
        await state.agents[victim].replan_with_backoff()
        
        return RecoveryResult(
            success=True,
            victim=victim,
            preempted_resources=resources,
        )
```

### 3.3 银行家算法(预防)

Banker's Algorithm(Dijkstra 1965):

```python
class BankersAlgorithm:
    """v7 银行家算法(死锁预防)。"""
    
    def __init__(
        self,
        total_resources: dict[ResourceId, int],
    ):
        self.total = total_resources
        self.available = dict(total_resources)
        self.max_need: dict[AgentId, dict[ResourceId, int]] = {}
        self.allocated: dict[AgentId, dict[ResourceId, int]] = {}
    
    def request(
        self,
        agent: AgentId,
        request: dict[ResourceId, int],
    ) -> bool:
        """Agent 请求资源。"""
        
        # 1. 检查请求不超过 max_need
        for r, n in request.items():
            if self.allocated[agent][r] + n > self.max_need[agent][r]:
                return False  # 超额请求
        
        # 2. 检查可用资源
        for r, n in request.items():
            if self.available[r] < n:
                return False  # 资源不够,等待
        
        # 3. 试探分配
        for r, n in request.items():
            self.available[r] -= n
            self.allocated[agent][r] += n
        
        # 4. 检查是否仍 safe
        if not self._is_safe():
            # 回滚
            for r, n in request.items():
                self.available[r] += n
                self.allocated[agent][r] -= n
            return False
        
        return True
    
    def _is_safe(self) -> bool:
        """检查系统是否仍处于 safe state。"""
        work = dict(self.available)
        finish = {a: False for a in self.allocated}
        
        while True:
            found = False
            for agent in self.allocated:
                if finish[agent]:
                    continue
                
                # 假设 agent 释放所有资源
                can_finish = all(
                    work[r] >= self.max_need[agent][r] - self.allocated[agent][r]
                    for r in self.total
                )
                
                if can_finish:
                    for r in self.total:
                        work[r] += self.allocated[agent][r]
                    finish[agent] = True
                    found = True
            
            if not found:
                break
        
        return all(finish.values())
```

---

## 四、Wound-Wait 协议(预防)

### 4.1 Wound-Wait 协议

Wound-Wait Protocol(T-4 变种):
- 当低优先级 Agent 请求高优先级 Agent 持有的资源 → 高优先级 Wound 低优先级(抢占)
- 当高优先级 Agent 请求低优先级 Agent 持有的资源 → 高优先级 Wait

```python
class WoundWaitProtocol:
    """v7 Wound-Wait 协议。"""
    
    async def request_resource(
        self,
        requester: AgentId,
        holder: AgentId,
        resource: ResourceId,
        requester_priority: int,
        holder_priority: int,
    ) -> ResourceResponse:
        """请求资源。"""
        
        if requester_priority > holder_priority:
            # 高优先级请求低优先级持有的资源 → Wound
            await self._wound(holder, resource)
            return ResourceResponse(action='wound', granted=False)
        
        else:
            # 低优先级请求高优先级持有的资源 → Wait
            await self._wait(requester, resource, holder)
            return ResourceResponse(action='wait', granted=False)
    
    async def _wound(self, holder: AgentId, resource: ResourceId) -> None:
        """Wound holder:抢占资源。"""
        # 1. holder 释放资源
        await self.release(holder, resource)
        
        # 2. holder rollback 到 checkpoint
        checkpoint = await find_last_checkpoint(holder)
        await rollback(holder, checkpoint)
        
        # 3. 资源给 requester(将在下次重试时获得)
```

### 4.2 Wait-Die 协议(另一种选择)

```python
class WaitDieProtocol:
    """v7 Wait-Die 协议。"""
    
    async def request_resource(
        self,
        requester: AgentId,
        holder: AgentId,
        resource: ResourceId,
        requester_priority: int,
        holder_priority: int,
        requester_age: int,  # timestamp
    ) -> ResourceResponse:
        """请求资源。"""
        
        if requester_priority < holder_priority or \
           (requester_priority == holder_priority and requester_age < holder.age):
            # Wait
            await self._wait(requester, resource, holder)
            return ResourceResponse(action='wait', granted=False)
        else:
            # Die:requester 回滚并以更小 timestamp 重启
            await self._die(requester)
            return ResourceResponse(action='die', granted=False)
```

---

## 五、死锁监控

### 5.1 实时监控

```python
class DeadlockMonitor:
    """v7 死锁监控器。"""
    
    def __init__(self, kernel: Kernel):
        self.kernel = kernel
        self.wfg = WaitForGraph()
        self.last_check = utcnow()
    
    def on_resource_change(self, change: ResourceChange) -> None:
        """资源变更回调。"""
        if change.kind == 'acquire':
            self.wfg.add_hold(change.agent, change.resource)
        elif change.kind == 'release':
            self.wfg.remove_hold(change.agent, change.resource)
        elif change.kind == 'wait':
            self.wfg.add_wait(change.agent, change.resource)
    
    async def check_periodically(self) -> None:
        """定期检测。"""
        while True:
            await asyncio.sleep(self.kernel.config.deadlock_check_interval)
            
            cycles = detect_deadlock(self.wfg)
            
            if cycles:
                # 启动恢复
                recovery = DeadlockRecovery(self.kernel)
                for cycle in cycles:
                    await recovery.recover(cycle, self.kernel.state)
                    
                    # 通知 supervisor
                    await self.notify_supervisor(DeadlockEvent(
                        cycles=cycles,
                        detected_at=utcnow(),
                    ))
```

### 5.2 性能开销

- WFG 更新:O(1) per resource change
- 检测:O(V+E) per check
- 检测频率:默认 1 Hz(可配置)

---

## 六、不变量 I-10 验证

```python
async def assert_deadlock_free(state: SystemState) -> None:
    """I-10 验证:无死锁,或恢复已启动。"""
    
    wfg = build_wfg(state)
    cycles = detect_deadlock(wfg)
    
    if cycles:
        for cycle in cycles:
            # 检查是否已启动恢复
            recovery = get_recovery(cycle, state)
            if recovery and recovery.initiated_at and \
               (utcnow() - recovery.initiated_at) < timedelta(milliseconds=T_deadlock):
                return  # 恢复已启动,合规
            
            # 启动恢复
            await initiate_recovery(cycle, state)
            raise InvariantViolation(
                'I-10: deadlock detected, recovery initiated',
                cycle=cycle,
            )
```

---

## 七、案例研究

### 7.1 案例:两 Agent 死锁

```python
# Agent A 持有 R1,等 R2
# Agent B 持有 R2,等 R1

wfg = WaitForGraph()
wfg.add_hold(agent_a, R1)
wfg.add_hold(agent_b, R2)
wfg.add_wait(agent_a, R2)  # → edge A → B
wfg.add_wait(agent_b, R1)  # → edge B → A

cycles = detect_deadlock(wfg)
# cycles = [[A, B, A]]

recovery = DeadlockRecovery()
victim = min(cycle, key=lambda a: state.priorities[a])  # B(低优先级)
await recovery.recover(cycle, state)
# B 释放 R2, A 获得 R2, A 完成, A 释放 R1, B 重试
```

### 7.2 案例:多 Agent 复杂死锁

```
A → B → C → A  (环)
D → E (无环)

解决:取环 [A, B, C] 中最低优先级,假设 C
C 被 wound,释放资源,B 继续,B 完成,资源释放,A 完成
```

---

## 八、与其他不变量集成

| 不变量 | 与死锁关系 |
|--------|-----------|
| I-10 | 主体(本文) |
| I-11 Race-safe | 共享资源的访问序列化 |
| I-9 Liveness | 死锁是 stalled 的一种 |
| T-3 Deadlock Detection | 检测算法 |

---

## 九、反思

**反思 1**:死锁检测开销
- 每秒检查开销 < 1ms(典型规模)
- v7 默认 1 Hz,可调

**反思 2**:Wound 的破坏性
- Wound = 回滚,可能丢失进度
- v7 用 checkpoint 恢复

**反思 3**:预防 vs 检测
- Banker 预防更优雅但限制资源利用
- Wound-Wait 适合动态场景
- v7 默认 Wound-Wait,可切换

**反思 4**:分布式死锁
- 跨机器的死锁需 Phade 等算法
- v7 P1 实现,本期聚焦单机

---

> **下一篇**:[38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md) — 优先级继承 + 资源仲裁