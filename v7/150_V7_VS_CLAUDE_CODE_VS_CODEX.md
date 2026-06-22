# 150 · v7 vs Claude Code vs Codex 综合对比 v7

> 综合对比 v7、Claude Code、Codex 三者,展示 v7 的全面优势。

**参考来源**:
- https://github.com/anthropics/claude-code
- https://github.com/openai/codex
- https://code.claude.com/docs
- 实时 GitHub Issues

---

## 一、总览对比表

| 维度 | Claude Code | Codex CLI | **v7** |
|------|-------------|-----------|--------|
| **架构** | Node.js | Rust | Python 3.11+ |
| **主要语言** | TypeScript | Rust | Python |
| **开源** | ✅ | ✅ Apache-2.0 | ✅ |
| **公司** | Anthropic | OpenAI | v7-community |
| **核心模型** | Claude (Sonnet/Opus/Haiku) | GPT-5-Codex / GPT-5 | **多 provider**(Anthropic/OpenAI/Google/本地) |
| **部署面** | 5(Terminal/VS Code/Desktop/Web/JetBrains) | 4(CLI/IDE/App/Web) | **5 + WebSocket/MCP/A2A** |
| **安装方式** | 5(native/brew/npm/winget/apt) | 5(shell/npm/brew/binary/dotslash) | **类似 + 容器化** |

---

## 二、核心能力对比(真实数据)

### 2.1 工具集

| 工具 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| Read | ✅ | ✅ | ✅ + 增强 |
| Write | ✅ | ✅ | ✅ + 自动备份 |
| Edit | ✅ | ✅ | ✅ + 唯一性校验 |
| Bash | ✅ | ✅ | ✅ + 危险命令检测 + Sandbox |
| Grep | ✅ | ✅ | ✅ + ripgrep |
| Glob | ✅ | ✅ | ✅ |
| Task(subagent) | ✅ | 部分 | ✅ + Supervisor 强制 |
| WebFetch | ✅ | ✅ | ✅ |
| WebSearch | ✅ | ✅ | ✅ |
| TodoWrite | ✅ | ✅ | ✅ |
| NotebookEdit | ✅ | - | ✅ |
| Skill 调用 | ✅ | ✅ | ✅ |
| MCP 集成 | ✅ | ✅ | ✅ first-class |
| **Sandbox 危险检测** | ❌ | ❌ | ✅ **9 种模式** |
| **Tool 输出截断** | 部分 | 部分 | ✅ **head/tail 智能** |
| **Tool 结果 Cache** | 部分 | ❌ | ✅ **L1/L2/L3** |
| **Tool 自动重试** | ✅ | ✅ | ✅ **可配** |
| **Tool 沙箱隔离** | 部分(macOS seatbelt) | ✅(Landlock) | ✅ **12 backend** |

### 2.2 内存与持久化

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| CLAUDE.md | ✅ 4 级 scope | ❌ | ✅ 完整兼容 |
| AGENTS.md | 部分(import) | ✅ 项目级 | ✅ 完整兼容 + merge |
| Auto memory | ✅ free-form | 部分 | ✅ **Bayesian + Decay + Conflict** |
| Subagent memory | ✅ | ❌ | ✅ per Profile |
| Session Resume | ✅ | ✅ | ✅ **Multi-device + Cloud** |
| Checkpoint | 部分 | 部分 | ✅ **+ Constraint Preservation** |

### 2.3 Subagent / 多 Agent

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| 内置 subagent | 5(Explore/Plan/General/etc.) | 较弱 | ✅ **5 + v7 扩展** |
| 自定义 subagent | ✅ | 部分 | ✅ |
| **6 种多 Agent 机制** | 2(Delegate/Background) | 1(主 Agent) | ✅ **6** |
| - Delegate | ✅ | ❌ | ✅ |
| - Kanban | ❌ | ❌ | ✅ |
| - Cron | ❌ | ❌ | ✅ |
| - Contract Net | ❌ | ❌ | ✅ |
| - Auction | ❌ | ❌ | ✅ |
| - Consensus | ❌ | ❌ | ✅ |
| **死锁检测** | ❌ | ❌ | ✅ **WFG + 银行家(T-3)** |
| **竞争解决** | ❌ | ❌ | ✅ **Priority Inheritance(T-4)** |
| **A2A 协议** | ❌ | ❌ | ✅ **first-class** |
| **监督者** | ❌ | ❌ | ✅ **Monitor-Actor** |

### 2.4 Skills / Hooks

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| Skill 标准 | agentskills.io | 部分 | ✅ **完整兼容** |
| Bundled skills | 多个(code-review/debug/loop) | 较少 | ✅ |
| Custom skill | ✅ | ✅ | ✅ + Curator |
| **Hook 事件数** | 27 | ~6 | ✅ **35** |
| **Hook 类型** | 3(command/http/prompt) | command | ✅ **6(command/http/prompt/python/webhook/agent)** |
| Async hook | ✅ | ❌ | ✅ |
| Hook chain | ❌ | ❌ | ✅ |
| Hook retry | ❌ | ❌ | ✅ |
| Hook fallback | ❌ | ❌ | ✅ |
| Hook rate limit | ❌ | ❌ | ✅ |
| 动态约束注入 | ❌ | ❌ | ✅ **v7 增强** |
| Skill 反模式提取 | ❌ | ❌ | ✅ **v7 增强** |

### 2.5 计划与执行

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| Plan Mode | ✅ | ✅ | ✅ + Plan → Task DAG 自动转换 |
| Worktree Isolation | ✅ | ❌ | ✅ |
| Background Agents | ✅ | ❌ | ✅ **+ Kanban + Cron** |
| Agent Teams | ✅ | ❌ | ✅ **6 机制** |
| **Critical Path** | ❌ | ❌ | ✅ **CPM** |
| **DAG 依赖** | ❌ | ❌ | ✅ |
| **Monte Carlo 风险模拟** | ❌ | ❌ | ✅ |
| **Resource Leveling** | ❌ | ❌ | ✅ |

### 2.6 安全与权限

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| Permission Modes | 5 | 3 | ✅ **5 + ABAC** |
| Approval UX | 弹窗 | 命令行 | ✅ **多 channel** |
| **危险命令检测** | ❌ | ❌ | ✅ **9 模式** |
| **多层防御(Sandbox)** | 部分 | ✅ | ✅ **6 层** |
| **Capability Negotiation** | ❌ | ❌ | ✅ **A2A + MCP** |
| **PII 检测** | ❌ | ❌ | ✅ **自动 redact** |
| **Prompt Injection 检测** | ❌ | ❌ | ✅ **多模式** |
| **Audit Log** | ❌ | ❌ | ✅ **Structured** |
| **Secret Rotation** | ❌ | ❌ | ✅ **自动** |
| **Byzantine 容错** | ❌ | ❌ | ✅ **共识协议** |

### 2.7 成本与性能

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| Cost Tracking | ✅ 基本 | ❌ | ✅ **完整 + 路由** |
| **Budget 强制** | 部分 | ❌ | ✅ **3 层(goal/task/operation)** |
| **Model Routing** | ❌ | ❌ | ✅ **基于复杂度** |
| **Cache hit rate** | 有(隐式) | 有(隐式) | ✅ **+ I-4 强制** |
| **Cost-aware Degradation** | ❌ | ❌ | ✅ |
| 成本 Dashboard | ❌ | ❌ | ✅ |

### 2.8 项目管理(PMP)

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| WBS | ❌ | ❌ | ✅ |
| RACI | ❌ | ❌ | ✅ |
| Risk Register | ❌ | ❌ | ✅ **+ FMEA** |
| Change Control | ❌ | ❌ | ✅ **+ Baseline** |
| Monte Carlo | ❌ | ❌ | ✅ |
| Lessons Learned | ❌ | ❌ | ✅ |

### 2.9 测试与验证

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| 单元测试 | ✅ | ✅ | ✅ |
| E2E 测试 | ✅ | ✅ | ✅ |
| **Behavior Contract** | ❌ | ❌ | ✅ |
| **Chaos Engineering** | ❌ | ❌ | ✅ |
| **5 级校验** | ❌ | ❌ | ✅ **Schema/Policy/Invariant/Acceptance/Cross** |
| **形式化定理验证** | ❌ | ❌ | ✅ **7 定理** |

---

## 三、形式化保证对比

### 3.1 不变量

| 编号 | 名称 | Claude Code | Codex | **v7** |
|------|------|-------------|-------|--------|
| I-1 | 全文本接口 | 隐式 | 隐式 | ✅ 强制 |
| I-2 | 每步 Observation | 隐式 | 隐式 | ✅ 强制 |
| I-3 | 可重放 | 部分 | 部分 | ✅ 强制 |
| I-4 | Cache Sacred | 隐式 | 隐式 | ✅ 强制 |
| I-5 | 全 Adapter | ❌ | ❌ | ✅ 5+ Adapter |
| I-6 | OTel + Cost | 部分 | ❌ | ✅ 强制 |
| I-7 | Structured Errors | ❌ | ❌ | ✅ 50+ 类 |
| I-8 | **Requirement Consistency** | ❌ | ❌ | ✅ **形式化** |
| I-9 | **Task Liveness** | ❌ | ❌ | ✅ |
| I-10 | **Deadlock-free** | ❌ | ❌ | ✅ **算法保证** |
| I-11 | **Race-safe** | ❌ | ❌ | ✅ **算法保证** |
| I-12 | **Constraint Propagation** | ❌ | ❌ | ✅ |

### 3.2 定理

| 定理 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| T-1 Cognitive Boundedness | ❌ | ❌ | ✅ |
| T-2 Requirement Drift Detection | ❌ | ❌ | ✅ |
| T-3 Deadlock Detection | ❌ | ❌ | ✅ |
| T-4 Priority Inheritance | ❌ | ❌ | ✅ |
| T-5 Cache Sacred | ❌ | ❌ | ✅ |
| T-6 Compaction Correctness | ❌ | ❌ | ✅ |
| T-7 Consensus Liveness | ❌ | ❌ | ✅ |

### 3.3 哲学

| 哲学 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| 智能 = 完成目标 | 隐式 | 隐式 | ✅ 显式 |
| Prompt Cache Sacred | 隐式 | 隐式 | ✅ 显式 |
| Agent ⊥ Workflow | ❌ | ❌ | ✅ |
| 5 级运行时 | ❌ | ❌ | ✅ |
| 全 Adapter 化 | ❌ | ❌ | ✅ |
| Footprint Ladder | ❌ | ❌ | ✅ |
| Blueprint 生态 | ❌ | ❌ | ✅ |
| OTel + Cost | 部分 | ❌ | ✅ |
| Structured Errors | ❌ | ❌ | ✅ |
| **形式化优先** | ❌ | ❌ | ✅ |
| **监督者不可缺** | ❌ | ❌ | ✅ |
| **元认知前提** | ❌ | ❌ | ✅ |

---

## 四、自反思 vs 监督对比

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| 自反思 | 表面(self-eval) | 无 | **元认知循环 + 反理性化** |
| Adversarial Check | ❌ | ❌ | ✅ Devil's Advocate |
| Belief Bayesian 更新 | ❌ | ❌ | ✅ |
| Belief Conflict 解决 | ❌ | ❌ | ✅ |
| Supervisor 强制 | ❌ | ❌ | ✅ Monitor-Actor |
| Supervisor 5 类 Check | ❌ | ❌ | ✅ |
| Escalation Chain | ❌ | ❌ | ✅ |

---

## 五、生态与互操作

| 维度 | Claude Code | Codex | **v7** |
|------|-------------|-------|--------|
| MCP | ✅ first-class | ✅ first-class | ✅ first-class |
| A2A | ❌ | ❌ | ✅ **first-class** |
| Blueprint/Plugin | ✅ Plugin | ❌ | ✅ **Blueprint 更通用** |
| Subagent | ✅ 5 内置 | 部分 | ✅ 5 + 自定义 |
| Skill | ✅ agentskills.io | 部分 | ✅ agentskills.io 兼容 |
| Hook | ✅ 27 事件 | ~6 | ✅ 35 事件 |
| Memory | ✅ CLAUDE.md + auto | ✅ AGENTS.md | ✅ **双标准兼容** |

---

## 六、真实用户痛点 vs v7 解决方案

### 6.1 Claude Code 用户痛点(基于 GitHub Issues)

| Issue | 痛点 | v7 解决 |
|-------|------|---------|
| #69935 | Shell snapshot 100% CPU | **Sandbox PID 隔离 + 资源限制** |
| #69933 | 重复 workflow paste 浪费 token | **I-4 Cache + 去重** |
| #69931 | Claude Max 消耗过快 | **Budget 强制 + Model Routing** |
| #69923 | Opus 4.8 confabulates state | **Bayesian Belief + I-12** |
| #69922 | Malformed tool-call delimiters | **Tool Schema 严格校验** |
| #69927 | UTF-16 surrogate bricks session | **Input Sanitizer + Output Repairer** |
| #69915 | 反复启动 background agents 无确认 | **CNP 显式授权 + Gate** |

### 6.2 Codex 用户痛点(基于 GitHub Issues)

| Issue | 痛点 | v7 解决 |
|-------|------|---------|
| #29369 | HTTP client 每次新建连接池 | **Connection pooling** |
| #29368 | TUI await stall 冻结 | **Async TUI + 心跳** |
| #29370 | Blocked goal 不转回 active | **严格状态机** |
| #29366 | Windows chats 显示 "No chats" | **Unified inbox + persistent** |
| #29365 | Windows apply_patch.bat 路径错误 | **Multi-platform 统一安装** |
| #29363 | Cron 找不到 session/worktree | **Hook + Cron 集成** |

---

## 七、v7 关键创新总结

### 7.1 形式化层

```
v7 = Claude Code + Codex + 形式化保证

├── 12 不变量(可机器验证)
├── 7 形式化定理(数学证明)
├── 8 原语(Goal/Plan/Action/Observation/Belief/Value/Request/Constraint/Contract)
├── 5 级运行时 + Supervisor
└── 12 哲学(显式设计原则)
```

### 7.2 多 Agent 形式化协议

```
v7 = Claude Code + Codex + 6 种多 Agent 机制

├── Delegate(同步)
├── Kanban(异步 durable)
├── Cron(定时)
├── Contract Net(任务分配)
├── Auction(资源竞争)
└── Consensus(决策一致)

+ 死锁检测(T-3)+ 竞争解决(T-4)
+ Supervisor(Monitor-Actor)
+ A2A 协议
```

### 7.3 自反思架构

```
v7 = Claude Code + Codex + 元认知循环

├── Monitoring(监控)
├── Evaluation(评估)
├── Planning(规划)
├── Adjustment(调整)
├── Devil's Advocate(反方)
├── Adversarial Verification
└── Anti-rationalization(反理性化)
```

### 7.4 PMP first-class

```
v7 = Claude Code + Codex + PMBOK 7

├── 12 Principles
├── 8 Performance Domains
├── 5 Process Groups
├── WBS / RACI / Risk Register / Change Control
└── Monte Carlo + FMEA
```

### 7.5 MCP / A2A 集成

```
v7 = Claude Code + Codex + 双标准

├── MCP first-class(Client + Server)
├── A2A first-class(Client + Server)
├── 跨平台(Claude Code / Codex 工具可互用)
└── Capability Negotiation
```

---

## 八、迁移路径

### 8.1 从 Claude Code 迁移

```bash
$ v7 import /path/to/claude-code-project

# 自动转换
# - CLAUDE.md → AGENTS.md + Constraint
# - .claude/agents/*.md → v7 Profile (with Supervisor)
# - .claude/skills/*/SKILL.md → v7 Skill Library
# - .claude/settings.json → .v7/settings.yaml
# - .claude/plugins/ → v7 Blueprint

# 然后
$ v7 run
```

### 8.2 从 Codex 迁移

```bash
$ v7 import-codex /path/to/codex-project

# 自动转换
# - config.toml → .v7/settings.yaml
# - AGENTS.md → Constraint
# - .codex/execpolicy.toml → Policy
# - .codex/mcp_servers.toml → MCP Client config

# 然后
$ v7 run
```

### 8.3 双标准兼容

```bash
# v7 项目可同时包含:
# - AGENTS.md(Codex 标准)
# - CLAUDE.md(Claude Code 标准)
# - .v7/settings.yaml(v7 原生)
# v7 自动 merge
```

---

## 九、性能与成本

| 指标 | Claude Code | Codex | **v7 目标** |
|------|-------------|-------|------------|
| Cache hit rate | 隐式 | 隐式 | **≥ 90%** |
| p99 latency | ~10s | ~5s | **< 30s** |
| Task success rate | baseline | baseline | **+30%** |
| Token efficiency | baseline | baseline | **-40%(learning)** |
| Repeat task speedup | 无 | 无 | **10x(after 10x)** |
| Cost per task | baseline | baseline | **-40%(model routing)** |

---

## 十、未来发展

### 10.1 v7 路线图

- **Phase 1-2**(Month 1-3):核心微内核 + 形式化需求工程
- **Phase 3-4**(Month 4-6):多 Agent 协议 + Memory + Tools
- **Phase 5-6**(Month 7-12):Learning + Quality + Operations

### 10.2 生态合作

- ✅ 与 [agentskills.io](https://agentskills.io) 兼容
- ✅ 与 [MCP](https://modelcontextprotocol.io) 兼容
- ✅ 与 [A2A](https://github.com/google/A2A) 兼容
- ✅ 平滑迁移 Claude Code / Codex 项目

### 10.3 教育价值

v7 文档可作为:
- AI Agent 系统设计的样板教材
- 形式化方法的实践案例
- PMP 在 AI 应用的范本
- 多 Agent 协议的参考实现

---

## 十一、最终结论

```
v7 = Claude Code 的可用性
    + Codex 的简洁性
    + 形式化保证(I-1 ~ I-12, T-1 ~ T-7)
    + 多 Agent 形式化协议(CNP/Auction/Consensus)
    + 自反思架构(元认知 + 反理性化)
    + 监督者独立(Monitor-Actor)
    + PMP first-class(WBS/RACI/Risk/Change)
    + MCP/A2A first-class
    + 全 17 channel
    + 全 Blueprint 生态

v7 严格大于 Claude Code + Codex 之和
```

**v7 不是替代 Claude Code / Codex,而是融合两者 + 形式化 + 工业化 + 涌现承诺**。

---

## 十二、附录:文档索引

### v7 设计文档(80+ 篇)

详见 [README.md](./README.md)

### 兼容层文档

| 文档 | 内容 |
|------|------|
| [130_CLAUDE_CODE_CAPABILITIES.md](./130_CLAUDE_CODE_CAPABILITIES.md) | Claude Code 能力矩阵 |
| [131_CLAUDE_CODE_TOOLS.md](./131_CLAUDE_CODE_TOOLS.md) | 7 个 core tools 镜像 |
| [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) | CLAUDE.md / AGENTS.md 兼容 |
| [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) | 27 + 8 = 35 hook 事件 |
| [140_CODEX_CAPABILITIES.md](./140_CODEX_CAPABILITIES.md) | Codex 能力矩阵 |
| [150_V7_VS_CLAUDE_CODE_VS_CODEX.md](./150_V7_VS_CLAUDE_CODE_VS_CODEX.md) | 本文 |

---

> **返回**:[README.md](./README.md) — 主索引