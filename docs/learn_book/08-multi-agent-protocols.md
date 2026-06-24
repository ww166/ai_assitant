# 08 · 多 Agent 协议

> 路径:`packages/v7-services/src/v7_services/multiagent/`
> 6 个协议:Delegate / Kanban / Cron / Contract Net / Auction / Consensus
> + 38 个 Hook 事件

---

## 6 个协议

### 1. Delegate(单点委派)

最简单:Manager → Worker → Result。`multiagent/delegate.py`,同步 RPC 模式,带超时与重试。

### 2. Kanban(看板)

`multiagent/kanban.py` 实现 WIP 限制 + 列流转。3 个状态:`Todo` / `Doing` / `Done`,每列可配 max size,满了就 block 拉取。

### 3. Cron(定时)

`multiagent/cron.py` 基于 `croniter`,支持标准 cron 表达式 + 时区。任务定义在 `v7-services/orchestration/`,跟 TaskScheduler 联动。

### 4. Contract Net Protocol (CNP,Smith 1980)

`multiagent/cnp.py` —— 6 阶段:

```
1. Task Announcement  (Manager broadcast)
2. Bidding            (Workers reply with capability + cost)
3. Awarding           (Manager picks best bid)
4. Execution          (Winner does the work)
5. Confirmation       (Worker reports completion)
6. Termination        (Manager closes the contract)
```

**评分函数**(在 `cnp/auction.py`):

```python
def score(bid) -> float:
    # 加权:成本越低越好,历史成功率越高越好,延迟越低越好
    return (
        - bid.cost_usd * 0.5
        + bid.worker.success_rate * 0.3
        - bid.estimated_latency_s * 0.2
    )
```

### 5. Auction(拍卖)

`multiagent/auction.py` 支持 English / Dutch / Vickrey 三种拍卖模式。Vickrey(二价密封)最常用于"接单"场景,鼓励 Worker 按真实成本报价。

### 6. Consensus(Raft-inspired)

`multiagent/consensus.py` 实现 T-7 形式化算法:

```
1. Leader Election  (任期号 + 多数派)
2. Log Replication  (AppendEntries + 心跳)
3. Commit           (多数派 ACK 后提交)
```

**简化**:跟标准 Raft 比,不做 log compaction(状态由 v7-infra/persistence 持久化),不处理 membership change(节点数固定)。

**形式化测试** `tests/formal/test_T7_consensus.py`:
- 随机网络分区,断言多数派一定能 commit
- 5 节点允许 2 节点失败仍能推进

## 死锁检测 (T-3)

`multiagent/deadlock.py` 两层防护:

1. **WFG(Wait-For Graph)**:周期性扫,如果有环就报警
2. **Banker's Algorithm**:分配前模拟,确保 safe state 才放行

**形式化测试** `tests/formal/test_T3_deadlock.py`:随机生成 100 个并发请求,断言 WFG 检测器 0 漏报 + 0 误报。

## 38 个 Hook 事件

`hooks/events.py` 定义事件,`hooks/executor.py` 执行回调。分类:

| 类别 | 事件数 | 例子 |
|---|---|---|
| KernelLoop 阶段 | 11 | `PrePlanner`, `PostExecute`, `PreCheckpoint` |
| LLM 调用 | 6 | `PreLLMCall`, `PostLLMCall`, `LLMStreamChunk` |
| Tool/MCP | 5 | `PreToolUse`, `PostToolUse`, `MCPServerStart` |
| Agent 通信 | 4 | `CNPBidReceived`, `ConsensusVote` |
| 资源 | 4 | `CostThresholdReached`, `RateLimited` |
| 安全 | 4 | `PIIDetected`, `InjectionDetected` |
| 生命周期 | 4 | `GoalStart`, `GoalComplete`, `AgentSpawn`, `AgentDie` |

**注册方式** `.v7/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo pre-tool"}]}
    ]
  }
}
```

`type` 支持:`command`(shell) / `webhook`(HTTP) / `function`(Python 入口)。

## 加一个新协议

例:加一个 "Byzantine" 协议(适合不信任节点环境)。

1. `multiagent/byzantine.py` 实现 PBFT 3 阶段(PrePrepare / Prepare / Commit)
2. `multiagent/__init__.py` `__all__` 加上
3. `hooks/events.py` 加 `ByzantineVote`, `ByzantineCommit`
4. `tests/formal/test_T8_byzantine.py` 属性测试
5. CLI:`v7-cli/commands/extra.py` 加 `byzantine` 子命令
6. 文档:更新 `v7/40_MULTIAGENT.md`

## 加一个新 Hook 事件

1. `hooks/events.py` 在 `HookEvent` 枚举加新成员
2. 在 `multiagent/<protocol>.py` 触发的位置 `await hooks.emit(HookEvent.X, payload)`
3. CLI:`v7 hooks list` 应该能看到新事件
4. 文档:`v7/41_HOOKS.md`

## 选协议的决策表

| 场景 | 推荐协议 |
|---|---|
| 一个 Manager 找最便宜的 Worker | Auction (Vickrey) |
| 多个 Worker 协调一个长任务 | Kanban |
| 需要多数派共识 | Consensus (Raft) |
| Manager 临时把任务给一个 Worker | Delegate |
| 周期性任务 | Cron |
| 复杂多阶段(任务分解 + 选人 + 执行) | CNP |
| 节点不可信(对手可能撒谎) | Byzantine (未来) |

## 与 I-10/I-11 的关系

- **I-10 Deadlock-free** 由 WFG + Banker 保证,所有多 Agent 协议都走它
- **I-11 Race-safe** 共享状态走 asyncio.Lock,锁带 timeout,超时即视为 dead
