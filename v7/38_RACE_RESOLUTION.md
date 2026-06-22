# 38 · 竞争解决(Race Resolution)

> **v7 核心创新**——形式化保证不变量 I-11(Race-safe)。
> 用优先级继承(T-4)、资源仲裁、并发控制保证多 Agent 共享资源的正确性。

---

## 一、为什么需要 Race Resolution

### 1.1 多 Agent 共享资源的竞争

当多个 Agent 并发访问同一资源时:
- 文件被两个 Agent 同时写入
- 数据库被两个 Agent 同时更新
- 外部 API 被多次调用导致不一致

### 1.2 v7 不变量 I-11

∀ shared_resource: (access_serialized(r) ∨ causally_ordered(r))

即:访问必须序列化或因果排序。

---

## 二、竞争类型

### 2.1 4 种竞争

| 类型 | 描述 | 示例 |
|------|------|------|
| **Read-Write** | 读 vs 写 | 读文件时文件被改 |
| **Write-Write** | 同时写 | 两个 Agent 同时写文件 |
| **Lost Update** | 更新丢失 | DB 更新被覆盖 |
| **Dirty Read** | 读未提交 | 读到中间状态 |

### 2.2 检测

```python
class RaceDetector:
    """v7 竞争检测器。"""
    
    def detect(
        self,
        resource: ResourceId,
        accesses: list[Access],
    ) -> list[RaceCondition]:
        """检测竞争。"""
        
        races = []
        
        # 1. Read-Write Race
        for a1 in accesses:
            for a2 in accesses:
                if a1.id == a2.id:
                    continue
                
                if not happens_before(a1, a2) and not happens_before(a2, a1):
                    # 并发访问
                    if (a1.is_write or a2.is_write):
                        races.append(RaceCondition(
                            resource=resource,
                            access1=a1,
                            access2=a2,
                            kind='read_write' if (a1.is_write ^ a2.is_write) else 'write_write',
                        ))
        
        return races

def happens_before(a1: Access, a2: Access) -> bool:
    """a1 因果先于 a2?基于矢量时钟。"""
    return a1.causal_timestamp.happens_before(a2.causal_timestamp)
```

---

## 三、解决策略

### 3.1 串行化(最简单)

```python
class ResourceLock:
    """v7 资源锁。"""
    
    def __init__(self, resource: ResourceId):
        self.resource = resource
        self.holder: AgentId | None = None
        self.waiters: deque[AgentId] = deque()
        self.lock = asyncio.Lock()
    
    async def acquire(self, agent: AgentId) -> None:
        """获取锁。"""
        await self.lock.acquire()
        try:
            if self.holder is None:
                self.holder = agent
            else:
                self.waiters.append(agent)
                # 等待直到释放
                while self.holder != agent:
                    await asyncio.sleep(0.01)
        finally:
            self.lock.release()
    
    async def release(self, agent: AgentId) -> None:
        """释放锁。"""
        await self.lock.acquire()
        try:
            assert self.holder == agent
            if self.waiters:
                self.holder = self.waiters.popleft()
            else:
                self.holder = None
        finally:
            self.lock.release()
```

### 3.2 优先级继承(T-4)

```python
class PriorityInheritanceLock:
    """v7 优先级继承锁。"""
    
    async def acquire(self, agent: AgentId, priority: int) -> None:
        """获取锁,带优先级继承。"""
        await self.base_lock.acquire()
        
        if self.holder and self.holder != agent:
            # 等待
            # 关键:等待时,提升 holder 的优先级
            holder_priority = self.holder_priorities[self.holder]
            
            if priority > holder_priority:
                # 临时提升 holder 优先级
                self.holder_priorities[self.holder] = priority
                await self.holder.boost_priority(priority)
            
            await self._wait_until_released(agent)
        
        self.holder = agent
        self.holder_priorities[agent] = priority
    
    async def release(self, agent: AgentId) -> None:
        """释放锁,恢复原优先级。"""
        # 恢复原优先级
        original = self.original_priorities[agent]
        await agent.restore_priority(original)
        
        self.holder = None
        self.base_lock.release()
```

### 3.3 乐观并发控制(OCC)

```python
class OptimisticConcurrencyControl:
    """v7 乐观并发控制(适合低冲突场景)。"""
    
    async def update(
        self,
        resource: ResourceId,
        new_value: Any,
        expected_version: int,
        agent: AgentId,
    ) -> bool:
        """乐观更新。"""
        
        # 1. 读取当前版本
        current = await resource.read()
        
        # 2. 检查版本
        if current.version != expected_version:
            # 冲突
            await self._handle_conflict(agent, resource, expected_version)
            return False
        
        # 3. 写新值(带版本检查)
        new_obj = current.copy(update={'value': new_value, 'version': expected_version + 1})
        
        success = await resource.compare_and_set(new_obj, expected_version)
        
        if not success:
            # CAS 失败,重试
            await self._handle_conflict(agent, resource, expected_version)
        
        return success
    
    async def _handle_conflict(
        self,
        agent: AgentId,
        resource: ResourceId,
        expected_version: int,
    ) -> None:
        """冲突处理。"""
        # 1. 通知 agent
        await agent.notify(RaceConditionEvent(resource, expected_version))
        
        # 2. Agent 决定:重试 / 放弃 / 重新读取
        decision = await agent.decide_conflict_response(resource)
        
        if decision.action == 'retry':
            await agent.retry_with_backoff()
        elif decision.action == 'abort':
            await agent.abort()
```

### 3.4 因果排序(矢量时钟)

```python
class CausalOrderingManager:
    """v7 因果排序(适合分布式场景)。"""
    
    async def deliver(
        self,
        msg: Message,
        deps: list[MessageId],
    ) -> None:
        """投递消息(等依赖送达)。"""
        
        # 1. 等所有 deps 送达
        for dep_id in deps:
            await self.message_buffer.wait_for(dep_id)
        
        # 2. 投递
        await self.deliver_to(msg.recipient, msg)
    
    async def check_order(
        self,
        a1: Access,
        a2: Access,
    ) -> bool:
        """检查 a1, a2 是否因果排序。"""
        return (
            a1.causal_timestamp.happens_before(a2.causal_timestamp) or
            a2.causal_timestamp.happens_before(a1.causal_timestamp)
        )
```

---

## 四、共享资源类型与策略

### 4.1 资源类型

| 类型 | 描述 | 策略 |
|------|------|------|
| **File** | 文件 | 文件锁(flock) |
| **DB Record** | 数据库记录 | OCC / 悲观锁 |
| **API Endpoint** | 外部 API | Rate limit + Token bucket |
| **Memory Slot** | 内存槽 | 互斥锁 |
| **Sandbox** | 沙箱 | 排他占用 |
| **Tool Instance** | 工具实例 | 序列化调用 |

### 4.2 资源描述符

```python
@dataclass
class ResourceDescriptor:
    """v7 资源描述符。"""
    
    id: ResourceId
    type: ResourceType
    
    # 锁策略
    lock_strategy: Literal['exclusive', 'shared', 'optimistic', 'rate_limited']
    
    # 并发限制
    max_concurrent_reads: int | None
    max_concurrent_writes: int = 1
    
    # 优先级策略
    priority_inheritance: bool = True
    
    # 超时
    acquire_timeout_seconds: float = 30.0
    
    # 监控
    access_history: list[Access]
```

### 4.3 资源管理器

```python
class ResourceManager:
    """v7 资源管理器。"""
    
    def __init__(self):
        self.resources: dict[ResourceId, ResourceDescriptor] = {}
        self.locks: dict[ResourceId, Lock] = {}
    
    def register(self, resource: ResourceDescriptor) -> None:
        self.resources[resource.id] = resource
        self.locks[resource.id] = self._create_lock(resource)
    
    async def acquire(
        self,
        resource_id: ResourceId,
        agent: AgentId,
        priority: int,
        mode: Literal['read', 'write'],
    ) -> ResourceHandle:
        """获取资源。"""
        
        resource = self.resources[resource_id]
        
        # 1. 检查并发限制
        if mode == 'read':
            current_reads = self._count_current_readers(resource_id)
            if current_reads >= resource.max_concurrent_reads:
                await asyncio.sleep(0.1)
                # 继续尝试
        
        # 2. 获取锁
        lock = self.locks[resource_id]
        await lock.acquire(agent, priority)
        
        # 3. 记录访问
        access = Access(
            id=AccessId(ulid()),
            resource_id=resource_id,
            agent_id=agent,
            mode=mode,
            timestamp=utcnow(),
            causal_timestamp=self._get_causal_clock(agent),
        )
        resource.access_history.append(access)
        
        return ResourceHandle(access, lock)
    
    async def release(self, handle: ResourceHandle) -> None:
        """释放资源。"""
        await handle.lock.release(handle.access.agent_id)
```

---

## 五、不变量 I-11 验证

```python
async def assert_race_safe(
    resource: ResourceId,
    accesses: list[Access],
) -> None:
    """I-11 验证:共享资源访问序列化或因果排序。"""
    
    races = RaceDetector.detect(resource, accesses)
    
    if races:
        for race in races:
            raise InvariantViolation(
                'I-11: race condition on shared resource',
                resource_id=resource,
                access1=race.access1.id,
                access2=race.access2.id,
            )
```

---

## 六、Rate Limiting(API 竞争)

### 6.1 Token Bucket

```python
class TokenBucket:
    """v7 Token Bucket rate limiter。"""
    
    def __init__(self, rate: float, capacity: int):
        self.rate = rate                                  # tokens per second
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.monotonic()
        self.lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1) -> bool:
        """尝试获取 tokens。"""
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            
            return False
    
    async def wait_for_tokens(self, tokens: int = 1) -> None:
        """等待直到获取 tokens。"""
        while not await self.acquire(tokens):
            await asyncio.sleep(1.0 / self.rate)
```

### 6.2 API Rate Limit 应用

```python
# GitHub API:5000 req/hour
github_bucket = TokenBucket(rate=5000/3600, capacity=100)

@tool(name='github_api')
async def github_api(...):
    await github_bucket.wait_for_tokens()
    return await http.get(...)
```

---

## 七、案例研究

### 7.1 案例:并发文件写入

```python
# Agent A 和 B 同时写 /tmp/output.txt

# 解决方案:文件锁
async def write_file(agent: AgentId, content: str):
    handle = await resource_manager.acquire(
        '/tmp/output.txt',
        agent,
        priority=agent.priority,
        mode='write',
    )
    
    try:
        with open('/tmp/output.txt', 'a') as f:
            f.write(content)
    finally:
        await resource_manager.release(handle)
```

### 7.2 案例:数据库并发更新

```python
# 两个 Agent 同时更新同一 DB 记录

# 解决方案:乐观并发控制
async def update_user_score(user_id: str, new_score: int, agent: AgentId):
    while True:
        user = await db.get(user_id)
        
        success = await occ.update(
            resource=f'user:{user_id}',
            new_value={'score': new_score},
            expected_version=user.version,
            agent=agent,
        )
        
        if success:
            break
        
        # 重试
```

### 7.3 案例:外部 API 限流

```python
# 多个 Agent 调 GitHub API

# 解决方案:Token Bucket
github_bucket = TokenBucket(rate=1.4, capacity=10)  # 1.4 req/s

# 所有调用走同一个 bucket
@tool(name='github_search')
async def github_search(query: str):
    await github_bucket.wait_for_tokens()
    return await http.get(f'https://api.github.com/search?q={query}')
```

---

## 八、与其他不变量集成

| 不变量 | 与 race-safe 关系 |
|--------|------------------|
| I-10 Deadlock-free | 资源锁可能死锁 |
| I-11 Race-safe | 主体(本文) |
| I-9 Liveness | 长期等待 = stalled |
| T-4 Priority Inheritance | 资源分配算法 |

---

## 九、反思

**反思 1**:锁的开销
- 频繁获取/释放锁有开销
- v7 用 lock coarsening(粗化锁)

**反思 2**:分布式 race
- 跨机器的 race 难检测
- v7 P1 实现,本期聚焦单机

**反思 3**:误判
- 假竞争(实际可序列化)
- v7 用静态分析减少误判

**反思 4**:LLM 决策的并发
- LLM 自身是 sequential,但调用间可并发
- v7 不并发调 LLM(保护 context)

---

> **下一篇**:[39_SUPERVISION.md](./39_SUPERVISION.md) — Monitor-Actor 监督模式