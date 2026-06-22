# 36 · 多 Agent 共识(Consensus)

> **v7 核心创新**——基于 Raft 改造的多 Agent 共识协议,保证多 Agent 决策的一致性。

---

## 一、为什么需要共识

### 1.1 多 Agent 决策问题

当多个 Agent 需要对同一决策达成一致时:
- 谁的决定最终生效?
- 如何保证一致性?
- 失败时如何恢复?

### 1.2 v7 选择:Raft-inspired

Paxos 太复杂,Raft 易理解且工业验证。v7 用 Raft-inspired 协议。

### 1.3 与 T-7 的关系

由 T-7(Consensus Liveness):
- Partial synchrony 下 O(message_delay × N) 达成
- v7 用 timeout + leader election 实现

---

## 二、Raft 核心概念

### 2.1 三角色

```
Follower ──election_timeout──→ Candidate ──votes──→ Leader
                                  ↑                   ↓
                                  └─────higher term───┘
```

| 角色 | 职责 |
|------|------|
| **Leader** | 处理所有 client 请求,复制 log |
| **Follower** | 被动响应 Leader / Candidate |
| **Candidate** | 选举中的过渡角色 |

### 2.2 任期(Term)

单调递增的逻辑时钟,每次选举 +1。

### 2.3 Log Replication

Leader 接收 entry,复制到多数 follower,committed 后 apply。

---

## 三、v7 改造:Raft for Multi-Agent

### 3.1 角色映射

| Raft | v7 Multi-Agent |
|------|---------------|
| Leader | Orchestrator Agent |
| Follower | Worker Agents |
| Candidate | 新 Orchestrator |
| Client | Supervisor / User |
| Log Entry | Decision Record |
| Committed | Decision Recorded |
| Applied | Decision Executed |

### 3.2 选举

```python
class AgentElection:
    """v7 Multi-Agent 选举(Raft-inspired)。"""
    
    async def start_election(self, candidate: AgentId) -> ElectionResult:
        """启动选举。"""
        
        # 1. 增加 term
        current_term += 1
        vote_count = 1  # 投自己
        votes_received = {candidate}
        
        # 2. 向所有 peer 发送 RequestVote
        peers = self.cluster.get_peers(exclude=[candidate])
        
        async def request_vote(peer: AgentId) -> VoteResponse:
            response = await bus.send(peer, RequestVoteMessage(
                term=current_term,
                candidate_id=candidate,
                last_log_index=self.log.last_index,
                last_log_term=self.log.last_term,
            ))
            return response
        
        responses = await asyncio.gather(*[request_vote(p) for p in peers])
        
        # 3. 统计 votes
        for resp in responses:
            if resp.vote_granted:
                vote_count += 1
                votes_received.add(resp.voter_id)
        
        # 4. 检查 majority
        if vote_count > len(self.cluster.members) / 2:
            return ElectionResult(
                success=True,
                leader=candidate,
                term=current_term,
            )
        
        return ElectionResult(success=False, term=current_term)
```

### 3.3 Log Replication

```python
class DecisionLog:
    """v7 决策 log(Raft-style)。"""
    
    def __init__(self):
        self.entries: list[LogEntry] = []
        self.commit_index = -1
    
    async def append_entry(
        self,
        leader: AgentId,
        entry: DecisionRecord,
    ) -> AppendResult:
        """Leader append entry to log。"""
        
        # 1. 本地 append
        log_index = len(self.entries)
        log_term = current_term
        self.entries.append(LogEntry(
            index=log_index,
            term=log_term,
            entry=entry,
        ))
        
        # 2. 复制到 followers
        peers = self.cluster.get_peers(exclude=[leader])
        
        async def replicate(peer: AgentId) -> AckResponse:
            response = await bus.send(peer, AppendEntriesMessage(
                term=current_term,
                leader_id=leader,
                prev_log_index=log_index - 1,
                prev_log_term=self.entries[log_index - 1].term if log_index > 0 else 0,
                entries=[entry],
                leader_commit=self.commit_index,
            ))
            return response
        
        responses = await asyncio.gather(*[replicate(p) for p in peers])
        
        # 3. 检查 majority replicated
        success_count = sum(1 for r in responses if r.success) + 1  # +1 for leader
        
        if success_count > len(self.cluster.members) / 2:
            # Committed!
            self.commit_index = log_index
            await self.apply_entry(entry)
            return AppendResult(success=True, index=log_index, committed=True)
        
        return AppendResult(success=False, index=log_index, committed=False)
```

### 3.4 Apply(决策执行)

```python
async def apply_entry(self, entry: DecisionRecord) -> None:
    """Apply 已 committed 决策。"""
    
    if entry.kind == 'goal_assignment':
        # 分配 goal 给 worker
        await bus.send(entry.assigned_to, ExecuteGoalMessage(goal_id=entry.goal_id))
    
    elif entry.kind == 'resource_allocation':
        # 资源分配
        await resource_manager.allocate(entry.resource_id, entry.agent_id)
    
    elif entry.kind == 'policy_change':
        # 策略变更
        await policy_engine.update_policy(entry.policy_id, entry.new_value)
    
    elif entry.kind == 'abort_decision':
        # 中止决定
        await bus.send(entry.target_agent, AbortMessage(reason=entry.reason))
```

---

## 四、v7 改造点

### 4.1 与标准 Raft 的差异

| 维度 | 标准 Raft | v7 Raft |
|------|----------|---------|
| 节点 | 服务器进程 | LLM Agent |
| 心跳 | 网络消息 | OTel span + message |
| 选举超时 | 150-300ms | 5-30s(LLM 慢) |
| Log entry | 二进制 | JSON(Decision Record) |
| 失败检测 | TCP timeout | LLM 自检 + supervisor |
| Snapshot | 完整状态 | Belief Store dump |

### 4.2 LLM-specific 挑战

- **慢**:LLM 调用秒级,不能用 Raft 默认 timeout
- **不一致**:LLM 输出不确定(温度参数)
- **幻觉**:LLM 可能"撒谎"投票

### 4.3 v7 应对

```python
class LLMConsensusConfig:
    """v7 LLM 共识配置。"""
    
    # 选举超时(LLM 慢)
    election_timeout_ms: int = 30_000        # 30s(vs Raft 150ms)
    
    # 心跳间隔
    heartbeat_interval_ms: int = 5_000       # 5s
    
    # LLM temperature(投票要 deterministic)
    vote_temperature: float = 0.0            # 必须 0
    
    # 重试
    max_retries: int = 3
    
    # Byzantine 容错(LLM 幻觉)
    byzantine_tolerance: bool = False        # 默认关闭(v7 P2)
```

---

## 五、共识的应用场景

### 5.1 决策冲突

多个 Agent 对同一目标有不同意见:

```python
# Agent A: "用 Python"
# Agent B: "用 Go"
# Agent C: "用 Rust"

# 走共识
decision = await consensus.decide(
    proposal=DecisionRecord(
        kind='language_choice',
        options=['python', 'go', 'rust'],
    ),
    voters=[agent_a, agent_b, agent_c],
)
# → 'go'(多数票)
```

### 5.2 资源分配

```python
# Agent A 和 B 都想要 GPU
# 走共识分配

allocation = await consensus.decide(
    proposal=DecisionRecord(
        kind='resource_allocation',
        resource_id='gpu_01',
        requesters=[agent_a, agent_b],
        allocations={'agent_a': 0.5, 'agent_b': 0.5},  # 提议方案
    ),
    voters=[agent_a, agent_b, supervisor],
)
```

### 5.3 Policy 变更

```python
# 提议修改 cost budget
await consensus.propose(
    DecisionRecord(
        kind='policy_change',
        policy_id='cost_limit',
        new_value=200.0,
    ),
)
```

---

## 六、共识失败处理

### 6.1 选举失败

```
Term 5: Candidate A → 2 votes, not majority → 选举失败
Term 5: Candidate B → 3 votes, majority → B is leader
```

### 6.2 Leader 失败

```python
class LeaderFailureDetector:
    """v7 Leader 失败检测。"""
    
    async def detect_failure(self, leader: AgentId) -> bool:
        """检测 leader 是否失败。"""
        
        # 1. 心跳超时
        last_heartbeat = self.last_heartbeat[leader]
        if utcnow() - last_heartbeat > self.election_timeout:
            return True
        
        # 2. 任务卡住
        leader_status = await self.check_leader_status(leader)
        if leader_status.stuck:
            return True
        
        # 3. 资源耗尽
        if leader_status.cost_exceeded:
            return True
        
        return False
```

### 6.3 Split Brain 预防

```python
class SplitBrainPreventer:
    """v7 Split Brain 预防。"""
    
    async def acquire_leadership_lock(self, agent: AgentId) -> bool:
        """获取 leadership lock(用外部协调服务)。"""
        
        # 用 Redis/Zookeeper 锁
        lock = await distributed_lock.acquire(
            name='v7_leadership',
            holder=str(agent),
            ttl=30,
        )
        
        return lock.success
```

---

## 七、Consensus + Contract 集成

```python
class ConsensusBackedContract:
    """v7 共识背书的契约。"""
    
    async def create(
        self,
        terms: list[ContractTerm],
        parties: list[AgentId],
    ) -> Contract:
        """通过共识创建 contract。"""
        
        # 1. 提议
        proposal = DecisionRecord(
            kind='contract_creation',
            terms=terms,
            parties=parties,
        )
        
        # 2. 共识决策
        result = await self.consensus.propose(proposal)
        
        if not result.committed:
            raise ConsensusFailedError()
        
        # 3. 创建 Contract(committed 后才能创建)
        contract = Contract(
            id=ContractId(ulid()),
            parties=parties,
            terms=terms,
            status=ContractStatus.ACTIVE,
            consensus_log_index=result.index,
            consensus_term=result.term,
        )
        
        return contract
```

---

## 八、Consensus 复杂度与性能

### 8.1 复杂度

| 操作 | 复杂度 |
|------|--------|
| 选举 | O(N) 消息 + 1 轮 |
| Log append | O(N) 消息 + 1 轮 |
| Commit | O(N) 消息确认 |
| Snapshot | O(N) 消息 |

### 8.2 延迟

- LLM 调用慢,选举通常 5-30s
- Log replication 通常 1-5s
- 总决策延迟 < 10s(典型)

### 8.3 优化

```python
class OptimizedConsensus:
    """v7 优化共识。"""
    
    # 1. Batch proposals
    async def propose_batch(self, proposals: list[DecisionRecord]) -> list[DecisionResult]:
        """批量提议(一次共识多个决策)。"""
        ...
    
    # 2. Read optimization
    async def read_local(self, key: str) -> Any:
        """本地读(跳过共识)。"""
        ...
    
    # 3. Lease-based leadership
    async def acquire_lease(self, agent: AgentId) -> Lease:
        """租约(避免频繁心跳)。"""
        ...
```

---

## 九、不变量与共识

| 不变量 | 共识如何保证 |
|--------|------------|
| 决策一致性 | majority 同意 |
| 决策可追溯 | log entry 持久 |
| 失败恢复 | 新 leader 重新应用 log |
| 单调 term | 拒绝旧 term 请求 |

---

## 十、案例研究

### 10.1 案例:多 Agent 选语言

```python
# 场景:3 个 agent 选实现语言

orchestrator = OrchestratorAgent(...)

# 提议
proposal = DecisionRecord(
    kind='language_choice',
    options=['python', 'go', 'rust'],
    reasoning='基于项目需求和团队技能',
)

# 走共识
result = await consensus.propose(proposal, voters=[a, b, c])
# → 投票后多数选 'python'
# → log entry committed
# → apply:所有 agent 用 python
```

### 10.2 案例:故障转移

```
1. Leader A 正常运转
2. A 突然崩溃(LLM API 故障)
3. 心跳超时 → Candidate B 启动选举
4. B 获 2/3 票 → 成为新 leader
5. B 从 log 重建状态
6. 继续服务
```

---

## 十一、反思

**反思 1**:LLM 慢导致共识慢
- v7 用长 timeout(30s)
- 但牺牲了 responsiveness

**反思 2**:Byzantine 容错
- LLM 可能幻觉,需 PBFT-like 算法
- v7 P2 实现

**反思 3**:集群规模
- Raft 推荐 ≤ 7 节点
- v7 支持 3-5 个 Agent

**反思 4**:与 Contract Net 关系
- Consensus 是决策机制
- CNP 是任务分配机制
- 互补

---

> **下一篇**:[35_AUCTION.md](./35_AUCTION.md) — 拍卖式任务分配