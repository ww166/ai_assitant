# 02 · IO 抽象（IO Abstractions）

> v5 的层间通信协议：**纯文本/JSON 消息**、**单向流**、**可重建**。
> 借鉴 Unix 哲学："Text streams are the universal interface" (Eric Raymond, TAOUP)。
> 借鉴 Plan 9 from Bell Labs："Everything is a file"——所有资源（包括进程、网络、窗口）都通过文件接口暴露 <sup>[已验证·官方](https://en.wikipedia.org/wiki/Plan_9_from_Bell_Labs)</sup>。

---

## 一、为什么 IO 抽象是核心

### 1.1 Unix 的"管道"是伟大发明

Doug McIlroy（Unix 管道发明者）1964 年的核心洞见：

> "We should have some ways of coupling programs like garden hose — screw in another segment when it becomes necessary to massage data in another way."

| Unix 设计 | v5 对应 |
|----------|---------|
| 文件（一切皆是文件） | 5 个原语（一切皆是 Goal/Plan/Action/Observation/Belief/Value） |
| 进程（执行单元） | 智能体（planner/executor/critic/learner） |
| 管道（单向字节流） | 消息流（单向 JSON 消息） |
| 文件描述符（统一句柄） | Reference ID（`goal:abc123` / `plan:def456`） |

### 1.2 对 v5 的实际意义

**问题**：AI 系统有 N 个组件（planner、executor、记忆后端、工具集、人类），M 种交互。如果两两直接调用，复杂度 O(N²)。

**v5 方案**：所有组件通过**统一的消息协议**通信，复杂度 O(N)。

```
  planner ──┐
            ├──> message bus ──> executor
  critic  ──┤              │
            │              └──> belief store
  learner ──┘
```

---

## 二、消息协议（v5 Message Protocol, V5MP）

### 2.1 消息结构

```typescript
// 所有消息都是这个结构
interface V5Message {
  // 路由
  id: string;                          // UUID
  from: ComponentId;                   // 'planner' | 'executor' | 'critic' | 'learner' | 'human'
  to: ComponentId | 'bus';             // 目标
  timestamp: ISODate;
  
  // 类型
  type: MessageType;
  
  // 内容（按 type 不同）
  payload: Payload;
  
  // 因果
  parentId?: string;                   // 触发此消息的上一条
  threadId?: string;                   // 任务/会话 ID
  goalId?: GoalId;                     // 关联目标
  
  // 追踪
  traceId: string;                     // OTel trace ID
  spanId: string;                      // OTel span ID
}

type MessageType =
  | 'goal.create' | 'goal.update' | 'goal.achieve' | 'goal.fail'
  | 'plan.create' | 'plan.update' | 'plan.replan'
  | 'action.request' | 'action.grant' | 'action.deny' | 'action.execute' | 'action.complete'
  | 'observation.report'
  | 'belief.assert' | 'belief.update' | 'belief.retract'
  | 'value.evaluate' | 'value.recommend'
  | 'human.request' | 'human.respond' | 'human.interrupt'
  | 'learner.skill_extract' | 'learner.belief_update'
  | 'checkpoint.save' | 'checkpoint.load'
```

### 2.2 消息总线实现

```python
# bus.py —— 消息总线的最简实现
from collections import defaultdict
from typing import Callable

class MessageBus:
    def __init__(self):
        self.subscribers: dict[ComponentId, list[Callable]] = defaultdict(list)
        self.log: list[V5Message] = []  # 完整审计日志（append-only）
    
    def subscribe(self, component: ComponentId, handler: Callable):
        self.subscribers[component].append(handler)
    
    def publish(self, msg: V5Message):
        self.log.append(msg)             # 永久记录（可重建）
        for handler in self.subscribers[msg.to]:
            handler(msg)
    
    def replay_from(self, msg_id: str) -> Iterator[V5Message]:
        """重放历史（用于学习/调试）"""
        idx = next(i for i, m in enumerate(self.log) if m.id == msg_id)
        yield from self.log[idx:]
```

**关键属性**：
- **Append-only log**：所有消息永久记录（可重建状态）
- **可重放**：`replay_from(msg_id)` 重建任意时间点
- **单进程**即可，分布式只是把 log 同步

---

## 三、单向数据流（避免循环依赖）

### 3.1 流水线（Pipeline）

```
[Human] ──goal.create──> [Planner] ──plan.create──> [Executor] ──action.execute──> [Tools]
                              ▲                                                         │
                              │                                                         │
                              └────── observation.report ───── plan.update ────────────┘
```

**关键**：
- 每个组件只读**上一步**的输出
- 没有组件"反向调用"上一步
- 反馈通过**新消息**实现，不修改旧消息

### 3.2 反例：循环调用

```python
# ❌ 错误：planner 直接调用 executor
def planner():
    while not done:
        result = executor.run(...)      # 反向依赖
        if result.ok: ...

# ✅ 正确：planner 发消息，bus 路由
def planner(bus):
    while not done:
        bus.publish(action.request)     # 发消息
        # 等待 bus 路由 executor → observation
        obs = wait_for_observation()    # 异步等
```

---

## 四、组件契约（每个组件的 IO 规范）

### 4.1 Planner（规划器）

**输入**：
- `goal` （当前目标）
- `beliefs` （当前世界模型）
- `history` （已执行 observation 列表）

**输出**：
- `plan.update` 或 `plan.replan` 消息
- 内容是**修改后的 plan**，不是自由文本

**禁止**：
- 禁止直接调用工具（必须通过 executor）
- 禁止修改 belief（必须通过 learner）

### 4.2 Executor（执行器）

**输入**：
- `action.request` 消息

**输出**：
- `action.execute` → `action.complete` 或 `action.fail`
- `observation.report` 消息

**禁止**：
- 禁止决定"接下来做什么"（那是 planner）
- 禁止修改 plan 或 belief

### 4.3 Critic（评估器）

**输入**：
- 当前 state（goal + plan + beliefs + history）

**输出**：
- `value.evaluate` 消息（含 recommendation）
- 不修改任何状态

**禁止**：
- 禁止执行任何 action（只读）

### 4.4 Learner（学习器）

**输入**：
- 历史 trace（`replay_from`）
- 失败案例

**输出**：
- `belief.assert` / `belief.update` / `belief.retract`
- `learner.skill_extract` （新技能）

**禁止**：
- 禁止干预当前执行（异步后台运行）

---

## 五、人类通道（Human Channel）

### 5.1 人类不是"特殊组件"——是"特权组件"

```typescript
interface HumanChannel {
  // 人类可以发送任何消息
  send(msg: V5Message): void;
  
  // 人类可以"窥视"所有消息
  observe(): Iterator<V5Message>;
  
  // 人类可以"暂停"内核
  pause(): void;
  
  // 人类可以"修改"任何状态
  edit_state(state: KernelState): KernelState;
}
```

**Unix 类比**：人类 = root。**可以**做一切，但**应该**遵循最小特权原则。

### 5.2 人类的 3 种介入方式

| 介入方式 | 何时 | 如何 |
|---------|------|------|
| **旁路观察** | 默认 | 流式查看所有消息（`tail -f log`） |
| **暂停编辑** | 发现问题 | Ctrl-C → 暂停 → 编辑 state → 恢复 |
| **直接接管** | 系统无法恢复 | `assume control` → 人类直接发 action.request |

---

## 六、可重建性（Replay-ability）

### 6.1 给定 trace，重建状态

```python
def rebuild_state(thread_id: str) -> KernelState:
    """
    给定完整 message log，重建任意时刻的 KernelState。
    """
    state = KernelState.empty()
    for msg in bus.log:
        if msg.threadId != thread_id:
            continue
        apply_message(state, msg)  # 纯函数
    return state
```

**意义**：
- 任何时刻崩溃，重启即可（不需要事务日志）
- 学习循环可以离线"重放"历史找规律
- 假设分析："如果当时选 B 而不是 A，会怎样？"

### 6.2 增量快照（可选优化）

```python
# 每 N 步写一次快照，避免重放过长
class IncrementalSnapshot:
    def save_snapshot(self, state: KernelState):
        """压缩当前状态为快照"""
        self.snapshots[state.checkpoint_id] = state
    
    def rebuild_from(self, snapshot_id: str) -> KernelState:
        """从快照 + 之后的消息重建"""
        state = self.snapshots[snapshot_id]
        for msg in bus.log_after(snapshot_id):
            apply_message(state, msg)
        return state
```

---

## 七、IO 抽象的反模式（v5 明确禁止）

| 反模式 | 后果 | v5 替代 |
|--------|------|---------|
| 直接函数调用组件 | 循环依赖 | 消息总线 |
| 二进制私有协议 | 不可读 | 纯 JSON |
| 隐藏状态（不序列化） | 不可重建 | 所有状态是 JSON |
| 同步 RPC 调用 | 阻塞 + 紧耦合 | 异步消息 |
| 全局可变状态 | 不可测试 | 通过消息传递状态 |
| LLM 自由文本作为 IPC | 不可解析 | 严格 JSON schema |

---

## 八、借鉴 Plan 9："Everything is a File"

Plan 9 from Bell Labs（1992-2002）的核心哲学：**所有资源（包括进程、网络、窗口、认证）都通过文件系统接口暴露**。这让组合变得极其简单——`cat /proc/123/ctl` 可以向进程发控制消息，`mount -a` 可以挂载任何资源 <sup>[已验证·官方](https://en.wikipedia.org/wiki/Plan_9_from_Bell_Labs)</sup>。

**v5 借鉴**：
- 所有原语是 JSON 文件（`goals.jsonl`, `plans.jsonl`, `beliefs.jsonl`, ...）
- 所有消息是 append-only log 文件
- 组件通过读/写这些文件交互
- 人类可以直接 `cat beliefs.jsonl | jq` 查看世界模型

```bash
# 人类查看当前所有 belief
$ cat ~/.v5/state/beliefs.jsonl | jq -r '.claim'

# 人类中断当前任务
$ v5 pause --thread abc123

# 人类修改某个 belief
$ v5 belief retract --id belief-xyz "这是错误的"
```

---

## 九、IO 抽象与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 组件通信 | 直接函数调用 + LangGraph graph | 统一消息总线 + 严格 schema |
| 状态可读性 | SQLite + LanceDB（需要工具读） | JSONL 文件（`cat` 即可读） |
| 可重建 | checkpoint 重放 | message log 重放（更彻底） |
| 模型可替换 | 中（需要改 agent 配置） | 高（planner/executor 都是消息发卡） |
| 人类可介入 | 仅 Permission Gate | 任意层级（编辑 belief、修改 plan、暂停执行） |

---

> 下一篇：[03_task_planning.md](./03_task_planning.md) — 层次任务模型
