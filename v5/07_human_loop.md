# 07 · 人类在环（Human-in-the-Loop）

> 人类**不是** AI 系统的"客户"——是**root user**。
> 借鉴 Unix 哲学："Make each program do one thing well. Expect the output of every program to become the input to another."——人类是 **最权威的 component**，可以介入任意环节。
> v5 的人类通道：可观察、可中断、可编辑、可接管。

---

## 一、v5 的人类哲学

### 1.1 与 v3 的根本差异

v3 的人类角色：
- Permission Gate（被动、单点）
- 配置 LLM 调参数
- 看完结果给反馈

v5 的人类角色：
- 任意层级可观察（不仅是结果）
- 任意时刻可中断（包括 planning 中）
- 任意状态可编辑（包括 belief、plan、goal）
- 任意决策可 override（包括 LLM 推荐）
- 任意阶段可接管（包括 executor）

### 1.2 Unix 哲学对应

| Unix 概念 | v5 概念 | 含义 |
|---------|---------|------|
| root | Human Agent | 终极权限 |
| `cat /var/log/syslog` | `v5 log --follow` | 观察一切 |
| `kill -STOP <pid>` | `v5 pause` | 暂停 |
| `vi config.json` | `v5 belief edit` | 编辑状态 |
| `su root` | `v5 assume-control` | 接管 |

---

## 二、4 种介入方式

### 2.1 旁路观察（Sidecar Observation）

**默认行为**，不影响系统运行。

```bash
# 流式查看所有消息
$ v5 log --follow --filter "type:observation.*"

# 实时查看世界模型
$ v5 beliefs --topic "user.preferences"

# 实时查看 plan
$ v5 plan show --current

# 实时查看 skill library
$ v5 skills --recent
```

**借鉴 Unix**：`tail -f log` 不影响写入进程。

### 2.2 暂停编辑（Pause & Edit）

**发现问题时**——暂停、查看、修改、恢复。

```bash
# 暂停系统
$ v5 pause --reason "需要确认"

# 查看当前状态
$ v5 state show

# 编辑 belief
$ v5 belief edit --id belief-xyz --claim "用户实际偏好英文"

# 编辑 plan
$ v5 plan edit --id plan-abc --step step-3 --action "改为先备份"

# 恢复
$ v5 resume
```

**关键**：
- 暂停是**优雅**的（不是 SIGKILL）
- 编辑后状态完全改变
- 恢复时 planner 重新评估（不强制原 plan）

### 2.3 提示引导（Hint Injection）

**不暂停**，但提供引导。

```bash
# 在 planner 下一次决策时注入提示
$ v5 hint "用户其实想用 Python 而不是 JavaScript"

# 注入 skill 推荐
$ v5 hint "试试 skill: code.refactor.python"

# 注入 belief 修正
$ v5 hint --belief "项目用 uv 而不是 pip"
```

**实现**：
```python
# 提示是新的 message 进入 bus
bus.publish({
    type: 'human.hint',
    payload: {'text': "用户其实想用 Python"},
    threadId: current_thread,
})
# Planner 收到后影响下次决策
```

### 2.4 接管执行（Direct Control）

**当系统无法恢复时**——人类直接驱动。

```bash
# 人类接管
$ v5 assume-control

# 人类直接发 action
$ v5 action "Read /Users/me/.env"
$ v5 action "Bash: ls -la /tmp"
$ v5 action "Write ~/notes/todo.md: ..."

# 释放控制
$ v5 release-control
```

**关键**：
- 接管时，**所有**消息标注 from='human'
- 系统**不**做任何自主决策
- 人类操作**完全等同于** AI 操作（同样写日志、同等审计）

---

## 三、人类沟通协议（Human ↔ System）

### 3.1 双向协议

| 方向 | 协议 | 例子 |
|------|------|------|
| **Human → System** | 文字指令、按钮选择、emoji 反馈 | "清理下载文件夹" 👍 |
| **System → Human** | 进度报告、问题询问、决策请求 | "需要删除 X 吗？" |

### 3.2 System 主动询问的时机

借鉴 Claude Code 官方设计 <sup>[已验证·官方](https://code.claude.com/docs/en/permissions.md)</sup>：

| 情况 | 询问方式 |
|------|---------|
| **危险操作**（不可逆） | 显示完整 action + 显式 confirm |
| **规划不确定** | 给 2-3 个方案 + 推荐 |
| **多目标冲突** | 显示 trade-off + 让用户选优先级 |
| **失败恢复** | 显示 3 个 fallback 选项 |
| **新领域** | 询问偏好（不假设） |

### 3.3 不询问的（自主决策）

| 情况 | 自主 |
|------|------|
| 只读操作 | ✅ |
| 工作区内写 | ✅（除非是 .git/.ssh） |
| 网络请求（低风险） | ✅ |
| 已知模式的任务 | ✅ |
| Skill Library 内有现成方案的 | ✅ |

**关键**：**默认自主**，**高风险时询问**——与 v3 相反。v3 默认问，高风险 deny。

---

## 四、人类在环的 3 种模式

### 4.1 Supervised（监督模式）

**适用**：学习阶段、高价值任务。

```
System: 执行 goal
Human: 旁路观察（不干预）
System: 完成后报告
Human: 反馈（thumbs up/down）
System: 学习
```

### 4.2 Collaborative（协作模式）

**适用**：复杂任务、不确定领域。

```
System: 提议 plan
Human: 审查 + 修改
System: 执行
Human: 关键节点 confirm
System: 反思 + 继续
```

### 4.3 Autonomous（自主模式）

**适用**：成熟 skill 库、低风险任务。

```
System: 独立完成 goal
Human: 仅看结果报告
```

**模式可动态切换**——同一次 goal 中可从 autonomous 切到 collaborative。

---

## 五、人类 Agent 的具体实现

### 5.1 通道设计

```python
# v5/agents/human.py
class HumanAgent:
    """
    人类是特权 component。
    - 看到所有消息
    - 可以发任何消息
    - 可以编辑任何状态
    - 永久 veto
    """
    
    def __init__(self, ui: HumanUI, bus: MessageBus):
        self.ui = ui
        self.bus = bus
        # 订阅所有消息类型
        for msg_type in ALL_MESSAGE_TYPES:
            self.bus.subscribe(self, msg_type)
    
    def receive(self, msg: V5Message):
        """显示给人类（不阻断）"""
        self.ui.display(msg)
    
    def send(self, msg: V5Message):
        """人类发送消息"""
        msg.from = 'human'
        msg.timestamp = now()
        self.bus.publish(msg)
    
    def edit_state(self, state: KernelState, edits: StateEdit) -> KernelState:
        """人类直接修改状态"""
        # 任何 edit 必须 log
        audit_log.record(
            action='human.edit',
            before=state.snapshot(),
            after=edits,
            timestamp=now(),
        )
        return edits.apply(state)
```

### 5.2 UI 模式

v5 的人类 UI 应该是**统一的多通道**：

| 通道 | 适用 |
|------|------|
| **TUI (Textual)** | 主交互、查看日志 |
| **Web (Tauri/Electron)** | 图形化、可视化 plan/belief |
| **Voice (Realtime API)** | 移动场景 |
| **Notification Center** | 后台完成通知 |
| **File system** | 高级用户直接编辑 JSONL |

**Unix 哲学**：所有 UI 都是**对 message bus 的视图**。更换 UI 不影响系统。

---

## 六、安全与信任

### 6.1 人类的"误操作"风险

v5 默认自主，但人类操作可能错。

**对策**：
- 人类 edit 也走 audit log（与 AI 操作同等记录）
- 关键操作（删 belief、强制 override）有二次确认
- "撤销"机制：保留 5 分钟内所有编辑的 undo 信息

### 6.2 系统的"不可信"风险

v5 系统可能有 bug 或被攻击。

**对策**：
- 人类是**最终信任根**——任何"看起来不对"的行为可以立即 pause
- 所有 action 可审计（人类可重看历史）
- 系统永远不会"拒绝人类指令"（但可以**警告**）

### 6.3 双向 override

```
System: "我不建议这么做，因为 X"
Human:  "我知道，但还是要"
System:  执行（带 warning log）
```

**关键**：人类是 root，但系统保留**表达意见**的权利（不强制执行）。

---

## 七、人类与 Belief 的特殊关系

### 7.1 人类是 Belief 的最高 source

```python
SOURCE_PRIORITY = {
    'user_stated': 100,      # 用户亲口说
    'human_corrected': 90,   # 人类显式编辑
    'external_doc': 50,      # 文档
    'observed': 30,          # 系统观察
    'inferred': 10,          # 系统推断
}
```

**任何 human_corrected belief 默认 confidence=0.95**（除非人类显式标低）。

### 7.2 系统的"反驳权"

```python
def check_belief_contradiction(new_belief: Belief) -> Optional[Belief]:
    """检测人类编辑的 belief 是否与既有冲突"""
    existing = belief_store.find_similar(new_belief)
    if existing and existing.confidence > 0.8:
        # 既有强 belief 与新的冲突
        return warn_user(f"新 belief 与既有冲突: {existing.claim}")
```

**关键**：系统**不**沉默接受错误的人类编辑——会**警告**。

### 7.3 人类可以"否决警告"

```
System: "警告：你说的 X 与已有 belief Y 冲突"
Human:  "我知道，删了 Y"
System:  执行 retract(Y) + assert(X)
```

---

## 八、关键场景的预期行为

### 8.1 系统做出"危险"动作

```
Planner: 决定删除 ~/Downloads/old-files/
Executor: action.execute
[v5: 此 action 风险等级 = 'irreversible' → 自动 pause]
System: 发送 human.request："确认删除 ~/Downloads/old-files/?"
Human:  "确认"
System: 执行
[审计日志: 完整记录人类确认]
```

### 8.2 系统陷入循环

```
[第 5 次重试同一 action 失败]
Critic: 评估 utility → 0.1
Critic: 建议 = 'escalate'
System: 发送 human.request："我连续 5 次重试都失败，可能需要换策略"
Human:  "试试 Y"
System: 接收 hint → Planner 重新规划
```

### 8.3 系统学到了"坏习惯"

```
Episode N: 系统成功完成 X（用了方法 A）
Episode N+1: 系统用方法 A 完成 X（但实际 Y 是用户的真实意图）
Reflection: 自动提取
  → "方法 A 在某些场景下不合适，因为 ..."
Belief: 更新 + 加新 belief
下次: Planner 检索 → 看到 reflection → 不再盲用方法 A
```

### 8.4 用户给"含糊"指令

```
User: "帮我整理一下"
Planner: 看到 goal.description 模糊
Planner: 生成 ask_user："整理什么？下载？项目？照片？"
[不浪费 token 猜]
```

---

## 九、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 人类角色 | 客户（被动） | root（特权） |
| 默认行为 | 询问（permission gate） | 自主（高风险才询问） |
| 介入粒度 | 工具级 | 任意层级 |
| 编辑能力 | 不能编辑 agent state | 可编辑所有 state |
| 接管 | 不能 | 可 assume-control |
| Audit | 仅 AI 行为 | AI + 人类行为同等 |
| override | 否 | 是（人类永远胜出） |

---

> 下一篇：[08_evaluation.md](./08_evaluation.md) — 评估：如何知道 v5 在涌现
