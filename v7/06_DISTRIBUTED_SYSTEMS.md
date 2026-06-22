# 06 · 分布式系统理论(Distributed Systems Theory)

> v7 多 Agent 协作本质是分布式系统。本章引入 CAP / FLP / 共识 / 矢量时钟 / Quorum 等核心概念。

---

## 一、CAP 定理

### 1.1 CAP 定理陈述

Eric Brewer (2000), Gilbert & Lynch (2002) 证明:

**任何分布式系统最多同时满足以下三项中的两项**:
- **C**onsistency(一致性):所有节点同时看到相同数据
- **A**vailability(可用性):每个请求都收到响应(非错误)
- **P**artition tolerance(分区容错):网络分区时系统继续运行

P 是必须(实际系统总有分区),所以实际是 CP vs AP 选择。

### 1.2 v7 多 Agent 选择

| 场景 | 选择 | 理由 |
|------|------|------|
| Belief Store 同步 | CP | 一致性优先,避免 belief 矛盾 |
| Dispatch Queue | AP | 可用性优先,消息不丢 |
| Session State | CP | 一致性优先,避免状态分裂 |
| Skill Library | AP | 可用性优先,本地缓存 |
| Multi-Agent 决策 | CP | 共识要求一致性 |

---

## 二、FLP 不可能性

### 2.1 FLP 不可能性陈述

Fischer, Lynch, Paterson (1985) 证明:

**在异步网络模型 + 至少一个节点可能故障的情况下,不存在确定性协议能保证共识达成。**

### 2.2 v7 应对

- v7 不假设纯异步,用 partial synchrony(DLS 1988)
- 用 T-7 共识定理保证活性
- 失败时切换 leader,提供工程化的"概率保证"

---

## 三、共识算法

### 3.1 三种主流算法

| 算法 | 假设 | 复杂度 | 适用 |
|------|------|--------|------|
| **Paxos** | partial synchrony | O(N) 消息 / 决策 | 高一致性 |
| **Raft** | partial synchrony | O(N) 消息 / 决策 | 易理解 |
| **PBFT** | 同步(假设) | O(N²) 消息 / 决策 | Byzantine 容错 |
| **DLS** | partial synchrony | O(N) 消息 / 决策 | 学术 |
| **HotStuff** | partial synchrony | O(N) 消息 / 决策 | 现代 |

### 3.2 v7 选择:Raft-inspired(易理解 + 实施)

```
Leader Election ──→ Log Replication ──→ Snapshot
        ↑                  ↓
        └─── Heartbeat ────┘
```

**v7 简化**:
- 每个 Agent 是 Raft node
- 关键决策 = Raft log entry
- Leader = 当前负责决策的 agent
- Heartbeat = periodic ping

详见 [36_CONSENSUS.md](./36_CONSENSUS.md)。

---

## 四、矢量时钟(Vector Clock)

### 4.1 矢量时钟定义

每个事件 e 有时间戳 V(e) = (V₁, V₂, ..., V_N):
- V_i = 节点 i 的本地逻辑时钟

**因果关系**:
- e → f:V(e) ≤ V(f) 且 V(e) ≠ V(f)(因 e 早于 f)
- e || f(并发):既不 V(e) ≤ V(f) 也不 V(f) ≤ V(e)

### 4.2 v7 因果追踪

```python
@dataclass
class CausalTimestamp:
    """v7 因果时间戳,基于矢量时钟。"""
    agent_clocks: dict[AgentId, int]    # 每个 agent 的逻辑时钟
    
    def happens_before(self, other: 'CausalTimestamp') -> bool:
        """self 是否因果先于 other?"""
        for agent_id, clock in self.agent_clocks.items():
            other_clock = other.agent_clocks.get(agent_id, 0)
            if clock > other_clock:
                return False
        return self != other
    
    def concurrent_with(self, other: 'CausalTimestamp') -> bool:
        return not self.happens_before(other) and not other.happens_before(self)
```

**应用**:
- 多 Agent 操作因果排序
- Belief 冲突解决(因果关系 vs 并发)
- Audit log 重放

---

## 五、Quorum 与读写一致性

### 5.1 Quorum 定理

设 N = 总节点数,W = 写 quorum,R = 读 quorum:
- 若 W + R > N:强一致性(必须重叠节点)
- 若 W + R ≤ N:可能读到旧值

### 5.2 v7 Belief Store 配置

| 一致性需求 | W | R | N | 适用 |
|-----------|---|---|---|------|
| 强一致(关键 Belief) | N | 1 | N | system constraint |
| 中等(普通 Belief) | N/2+1 | N/2+1 | N | 用户偏好 |
| 最终一致(Skill Library) | 1 | 1 | N | 技能统计 |

---

## 六、Gossip 协议

### 6.1 Gossip 简介

每个节点定期与随机节点交换状态,最终所有节点达成一致:
- 时间复杂度:O(log N) 轮
- 消息复杂度:O(N log N)
- 适用:大集群最终一致

### 6.2 v7 应用:Skill Library 同步

- Skill 更新通过 Gossip 传播
- Curator 节点是 seed
- 新节点加入自动 sync

---

## 七、消息顺序保证

### 7.1 三种顺序

| 顺序 | 保证 | 实现成本 |
|------|------|---------|
| FIFO | 同一发送者顺序 | 低 |
| Causal | 因果关系 | 中 |
| Total | 全局顺序 | 高 |

### 7.2 v7 消息总线

```python
class MessageBus(Protocol):
    """v7 消息总线,支持 FIFO + Causal order。"""
    
    async def publish_fifo(self, msg: Message) -> None:
        """FIFO 顺序保证(单 sender)。"""
        ...
    
    async def publish_causal(self, msg: Message, deps: list[MessageId]) -> None:
        """因果顺序(等所有 deps 送达)。"""
        ...
    
    async def publish_total(self, msg: Message, seq: int) -> None:
        """全局顺序(用 Raft seq)。"""
        ...
```

详见 [24_MESSAGE_PROTOCOL.md](./24_MESSAGE_PROTOCOL.md)。

---

## 八、分布式事务与 Saga

### 8.1 两阶段提交(2PC)的问题

- 协调者单点
- 阻塞(等所有参与者)
- 不适合 v7 长时间运行

### 8.2 Saga 模式

Garcia-Molina & Salem (1987):

```
S = T₁, T₂, ..., Tₙ
S = T₁, T₂, ..., Tⱼ, Cⱼ, ..., C₂, C₁   (Tⱼ 失败后反向补偿)
```

**v7 应用**:
- 长任务分解为 Saga 步骤
- 每步有补偿 action
- 失败时按 Saga 反向回滚

详见 [15_TASK_LIFECYCLE.md §8](./15_TASK_LIFECYCLE.md)。

---

## 九、Byzantine 容错

### 9.1 LLM 的 Byzantine 问题

LLM 输出有 hallucination / 偏见 / 不确定性 → 实质是 Byzantine fault。

### 9.2 v7 应对

- **多 Agent 投票**:多 Agent 决策,多数胜
- **LLM-as-judge**:用另一个 LLM 评判
- **Source citation**:每个 Belief 引用来源
- **Confidence calibration**:每个输出附 confidence

详见 [80_QUALITY_ASSURANCE.md](./80_QUALITY_ASSURANCE.md)。

---

## 十、反思

**反思 1**:v7 是分布式系统吗?
- ✅ 多 Agent 本质是分布式
- 但 v7 Agent 通常数量少(< 100),不是 hyperscale
- 多数理论简化为 single-leader + few followers

**反思 2**:FLP 不可能性是否让 v7 共识不可能?
- FLP 在异步网络 + 故障节点下不可能
- v7 用 partial synchrony + Raft-like 绕过
- 工程上是"概率保证"(timeout 后切换 leader)

**反思 3**:CAP 选择与用户体验矛盾?
- 用户期待强一致 + 高可用 + 低延迟
- v7 分层:关键数据 CP,次要 AP,提供降级路径

---

> **下一篇**:[07_DECISION_THEORY.md](./07_DECISION_THEORY.md) — 期望效用 / 前景理论 / 多臂赌博机