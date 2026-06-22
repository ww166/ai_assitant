# 04 · Context、Memory、Belief

> v6 把 v5 §04 的"3 层记忆 + Belief"**重做** —— 引入 Flue Compaction(I-4 关键)+ Hermes MemoryProvider ABC + FTS5 全文搜索 + agentskills.io 兼容。
> Belief 仍是 first-class 认知层(v5 独立价值),但**不再直接进 system prompt**(I-4)。

---

## 一、架构总览

```
                    Session Context (per session, capped)
                    ┌──────────────────────────────────────┐
                    │ L0: system prompt (byte-stable, I-4) │
                    │ L1: 最近 N tokens 消息(keep_recent) │
                    │ L2: Compaction summary(老消息合并)  │
                    └──────────────────────────────────────┘
                                ↑
                                │ (访问时)
                ┌───────────────┴──────────────┐
                ↓                              ↓
            MemoryProvider ABC          Belief Store
            ──────────────────         ──────────────
            sync_turn(messages)         L3: Working Memory(进出快)
            prefetch(query)             L4: Episodic Memory(SQL+vector)
            shutdown()                  L5: World Model(显式 Belief)
            post_setup(...)
                ↑
                │ 多 backend(adapter)
                ┌─────┴────┬─────────┬──────────┐
                ↓           ↓         ↓          ↓
            Honcho      mem0     local v6     supermemory
```

---

## 二、Belief 不再进 system prompt(I-4)

### 2.1 v5 的错误

v5 §04 设计:每次 plan 之前,把 top-k belief 注入 system prompt,作为 planner 的 context。

**问题**:每次 plan 改变 top-k 选择 → system prompt 变 → cache invalidate → 成本飙升。

### 2.2 v6 修正

**3 种 belief 使用模式**:

| 模式 | 何时 | 怎么进 context |
|------|------|----------------|
| **Mode A: 静态注入**(Profile 级) | Profile 创建时,长期 belief(用户偏好等) | 进 system prompt,**session 期间不变** |
| **Mode B: 动态注入**(Operation 级) | 每个 `session.prompt()` 调用 | 进 user message 前缀,**不影响 cache** |
| **Mode C: Compaction 合并** | Compaction 时,相关 belief 合并到 summary | 进 Compaction summary message |

### 2.3 Mode A(profile-static)

```python
# v6/agents/triage.py
@agent_module
def triage():
    return create_agent(
        instructions="...",
        # ⚠️ profile_beliefs 是 session 启动一次性,session 内不变
        profile_beliefs=[
            "User prefers concise responses.",
            "Project uses Python 3.11+.",
        ],
    )

# 内部:
def build_system_prompt(config: AgentConfig) -> str:
    parts = [config.instructions]
    if config.profile_beliefs:
        parts.append("\n\n<persistent_context>")
        for b in config.profile_beliefs:
            parts.append(f"  {b}")
        parts.append("</persistent_context>")
    return "\n".join(parts)
```

### 2.4 Mode B(operation-dynamic)

```python
async def session_prompt(session: Session, user_text: str) -> Operation:
    # 1. 检索相关 belief
    relevant_beliefs = await session.memory.prefetch(query=user_text)
    
    # 2. 注入 user message 前缀(不动 system prompt)
    user_msg = build_user_message_with_belief_prefix(user_text, relevant_beliefs)
    
    # 3. 走标准 LLM 调用
    return await execute_turn(session, user_msg)
```

### 2.5 Mode C(compaction)

```python
async def compact(session: Session, messages: list[Message]) -> list[Message]:
    # ... 见 §02/§3 ...
    
    # 新增:合并相关 belief 到 summary
    relevant_beliefs = await session.memory.snapshot_for_summary()
    summary = await summarize_with_belief(messages, relevant_beliefs)
    
    return new_messages  # summary 进入 user message 而非 system
```

---

## 三、Compaction 完整设计(I-4 唯一例外)

详见 [02_protocol_io.md](./02_protocol_io.md) §3。本节补充关键点:

### 3.1 配置在 agent profile 上

```python
# v6/agents/triage.py
@agent_module
def triage():
    return create_agent(
        compaction=CompactionSettings(
            enabled=True,
            reserve_tokens=20000,
            keep_recent_tokens=8000,
            summarizer_model=None,           # None = 用 session 自己的 model
            # v6 新增:
            preserve_belief_in_summary=True, # Mode C 合并 belief
            preserve_skill_results=True,     # skill 调用结果保留
        ),
    )
```

### 3.2 Compaction 后的 schema

```python
class CompactedSegment(pydantic.BaseModel, frozen=True):
    """Compaction 产生的结构化 summary,放在 user message 内。"""
    schema_version: Literal['v6.0']
    original_message_count: int
    original_tokens: int
    compacted_tokens: int
    
    # 内容(从 message 中提取)
    user_goals_discussed: list[str]
    files_read: list[str]                   # 借 Flue context.ts isWorkspaceSkill 思路
    decisions_made: list[str]
    outstanding_questions: list[str]
    
    # 合并的 belief(Mode C)
    belief_snapshot: list[BeliefSummary] | None
    
    # 显式标注 boundary
    boundary_msg_id_start: str
    boundary_msg_id_end: str
```

### 3.3 Summarizer Prompt 模板(借 Hermes context_compressor.py 思路)

```python
SUMMARIZER_PROMPT_TEMPLATE = """
You are summarizing a conversation segment for context compaction.

<original_messages>
{messages}
</original_messages>

Produce a structured summary preserving:
1. User's stated goals
2. Files read or modified (with paths)
3. Decisions made and rationale
4. Outstanding questions
5. Tool results that may matter later

Do NOT include:
- Pleasantries
- Self-corrections that were resolved
- Intermediate scratch work

Output JSON matching the CompactedSegment schema.
"""
```

---

## 四、MemoryProvider ABC(借 Hermes [CMP-3/H-LEARN-6](../v5/compired_0619_3.md))

### 4.1 接口

```python
# v6/memory/provider.py
class MemoryProvider(Protocol):
    """统一 Memory ABC,可接多种 backend。"""
    
    name: str
    
    async def post_setup(self, hermes_home: Path, config: dict) -> None:
        """setup-wizard 集成时调用,可询问用户配置。"""
    
    async def sync_turn(self, turn_messages: list[Message]) -> None:
        """每个 turn 后调用,把 messages 同步到 memory backend。"""
    
    async def prefetch(self, query: str) -> list[MemoryFragment]:
        """检索相关 memory 片段,用于 Mode B(operation-dynamic)。"""
    
    async def snapshot_for_summary(self) -> list[BeliefSummary]:
        """Compaction 时调用,返回当前相关 belief snapshot。"""
    
    async def shutdown(self) -> None:
        """session 关闭时调用,持久化、释放资源。"""
```

### 4.2 内置 backend(v6 起步 3 个)

| Provider | 实现 | 优先级 |
|----------|------|--------|
| `v6-local` | SQLite + FTS5 + 简单向量(自实现) | **P0**(Phase 2) |
| `honcho` | Honcho dialectic user modeling([plastic-labs/honcho](https://github.com/plastic-labs/honcho)) | **P1**(借 Hermes 已成熟) |
| `mem0` | mem0 platform adapter | **P1**(借 Hermes 已成熟) |

Phase 3 起加:supermemory / byterover / hindsight / openviking / retaindb(全部 Hermes 已有)。

### 4.3 配置切换

```yaml
# config.yaml
memory:
  provider: v6-local      # 或 honcho / mem0
  config:
    sqlite_path: ~/.v6/memory.db
    fts5_enabled: true
    vector_backend: lancedb   # 可选
```

### 4.4 与 v5 §04 三层记忆的关系

v5 §04 的 L1/L2/L3 仍在,但**改名 + 落到 MemoryProvider 之下**:

| v5 名 | v6 名 | 实现 |
|-------|------|------|
| L1 Working Memory | Session 内存 working set | `session.attention_focus` |
| L2 Episodic Memory | MemoryProvider 之下的 episode store | `provider.sync_turn` 写入,`provider.prefetch` 读 |
| L3 World Model | **Belief Store(独立模块)** | 见 §5 |

**v5 的 Miller 7±2 working memory 约束保留** —— 但是 session 级,不是认知层约束。

---

## 五、Belief Store(v5 独立价值,保留)

### 5.1 数据库 schema

```sql
-- v6/persistence/migrations/0001_belief.sql
CREATE TABLE belief (
    id              TEXT PRIMARY KEY,           -- ULID
    claim           TEXT NOT NULL,
    confidence      REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    source          TEXT NOT NULL,              -- user_stated|observed|inferred|external_doc|project_file
    provenance      TEXT NOT NULL,              -- user|agent|system
    importance      REAL NOT NULL DEFAULT 0.5,
    access_count    INTEGER NOT NULL DEFAULT 0,
    pinned          INTEGER NOT NULL DEFAULT 0, -- 0/1
    
    created_at      INTEGER NOT NULL,           -- unix ts
    last_confirmed_at INTEGER NOT NULL,
    expires_at      INTEGER,
    
    embedded_vector_id TEXT                     -- 引用向量,不内嵌
);

CREATE TABLE belief_evidence (
    belief_id       TEXT NOT NULL,
    observation_id  TEXT NOT NULL,
    PRIMARY KEY (belief_id, observation_id),
    FOREIGN KEY (belief_id) REFERENCES belief(id) ON DELETE CASCADE
);

CREATE TABLE belief_supersedes (
    new_id          TEXT NOT NULL,
    old_id          TEXT NOT NULL,
    PRIMARY KEY (new_id, old_id),
    FOREIGN KEY (new_id) REFERENCES belief(id),
    FOREIGN KEY (old_id) REFERENCES belief(id)
);

CREATE TABLE belief_contradicts (
    a_id            TEXT NOT NULL,
    b_id            TEXT NOT NULL,
    PRIMARY KEY (a_id, b_id)
);

-- FTS5 全文索引(借 Hermes [CMP-3/H-LEARN-5])
CREATE VIRTUAL TABLE belief_fts USING fts5(
    claim,
    content='belief',
    content_rowid='rowid'
);
CREATE TRIGGER belief_fts_insert AFTER INSERT ON belief BEGIN
    INSERT INTO belief_fts(rowid, claim) VALUES (new.rowid, new.claim);
END;
```

### 5.2 Bayesian-like 更新(保留 v5 §04.3)

```python
def update_confidence(old: Belief, evidence: Evidence) -> float:
    """log-odds 更新:
    - 支持证据:confidence 上升
    - 反对证据:confidence 下降
    """
    eps = 1e-10
    log_odds_old = math.log(old.confidence / (1 - old.confidence + eps))
    log_odds_new = log_odds_old + evidence.support_strength
    return 1.0 / (1.0 + math.exp(-log_odds_new))
```

### 5.3 Source 优先级(保留 v5)

```python
SOURCE_PRIORITY = {
    'user_stated': 100,           # 用户亲口
    'project_file': 80,           # CLAUDE.md / AGENTS.md 等(借 Hermes H-HE-2)
    'human_corrected': 90,
    'external_doc': 50,
    'observed': 30,
    'inferred': 10,
}
```

### 5.4 Pinned 免疫(借 Hermes [CMP-3/H-LEARN-4])

```python
def can_auto_expire(belief: Belief) -> bool:
    """Curator 自动衰减时,pinned belief 免疫。"""
    return not belief.pinned and belief.provenance != 'user'
```

### 5.5 Agent-only provenance 治理(借 Hermes [CMP-3/H-LEARN-3])

```python
def can_auto_modify(belief: Belief) -> bool:
    """系统自动 archive / 修改时,只动 agent 来源。"""
    return belief.provenance == 'agent' and not belief.pinned
```

### 5.6 冲突解决(保留 v5 §04.3.3)

```python
def resolve_contradiction(a: Belief, b: Belief) -> Belief | tuple[Belief, Belief]:
    # 1. evidence 强度
    # 2. source 优先级
    # 3. 时效
    # 4. pinned 优先
    # 都不胜 → 标 conflict,保留两条
    ...
```

---

## 六、Skill Library(借鉴 Hermes Curator + Flue SKILL.md)

### 6.1 SKILL.md 格式(与 Flue / Anthropic / agentskills.io 兼容)

```markdown
---
name: triage
description: Triage a bug report end-to-end
version: 1.0.0
author: v6-team
license: Apache-2.0
platforms: [linux, macos]
metadata:
  v6:
    tags: [debugging, github]
    category: software-development
    related_skills: [verify, reproduce]
    config:
      github_token: { type: secret, prompt: "GitHub PAT?" }
  hermes:
    # 同时兼容 Hermes 字段
    tags: [debugging, github]
provenance: agent       # agent | user | bundle | hub
created_at: 2026-06-20T00:00:00Z
---

# Triage Skill

When invoked, follow these steps:

1. Reproduce the bug
2. Diagnose root cause
3. Verify behavior is intentional
4. Attempt a fix
```

**关键**:JSON-incompatible YAML frontmatter 也支持,但**v6 内部存为 JSON**。

### 6.2 Curator(借 Hermes [CMP-3/H-LEARN-1](../v5/compired_0619_3.md))

```python
# v6/learning/curator.py
@dataclass
class CuratorSettings:
    enabled: bool = True
    interval_hours: int = 24
    min_idle_hours: int = 72
    stale_after_days: int = 30
    archive_after_days: int = 90
    backup_enabled: bool = True

class Curator:
    """后台 skill 维护。
    
    不变量:
    - 只动 provenance='agent' 的 skill(用户写的不动)
    - 永不删除,最大动作 = archive
    - Pinned 全免疫
    - 每次 review 前 tar.gz 备份
    """
    
    async def run_periodic(self) -> None:
        skills = await self.skill_store.list(provenance='agent', pinned=False)
        for skill in skills:
            telemetry = await self.skill_usage.get(skill.id)
            
            if telemetry.idle_hours >= self.settings.stale_after_days * 24:
                await self.archive(skill, reason="stale")
            elif telemetry.use_count == 0 and telemetry.created_days_ago > 30:
                await self.archive(skill, reason="never_used")
    
    async def archive(self, skill: Skill, *, reason: str) -> None:
        if self.settings.backup_enabled:
            await self.backup_to_archive(skill)
        await self.skill_store.move_to_archive(skill.id, reason=reason)
    
    async def restore(self, skill_id: str) -> None:
        await self.skill_store.restore_from_archive(skill_id)
```

### 6.3 Sidecar telemetry(借 Hermes [CMP-3/H-LEARN-2])

```python
# ~/.v6/skills/.usage.json
{
    "skills": {
        "skill-01h2x3...": {
            "name": "triage",
            "use_count": 42,
            "view_count": 15,
            "patch_count": 3,
            "last_activity_at": "2026-06-20T03:21:00Z",
            "state": "active",            # active | stale | archived
            "pinned": false,
            "provenance": "agent",
            "created_at": "2026-04-01T00:00:00Z"
        }
    }
}
```

### 6.4 CLI(借 Hermes)

```bash
v6 skill list
v6 skill status
v6 skill pin <name>
v6 skill unpin <name>
v6 skill archive <name>
v6 skill restore <name>
v6 curator status
v6 curator pause
v6 curator resume
v6 curator run        # 立即跑一次
v6 curator backup     # 立即备份
v6 curator rollback <backup_id>
```

---

## 七、CLAUDE.md / V6.md 等价物(借 Hermes [CMP-3/H-HE-2])

### 7.1 设计

`~/.v6/V6.md` 是用户写的**持久指令文件**:
- Session 启动时**自动加载到 system prompt 的指令部分**(I-4 友好,session 期间不变)
- 多级:home(`~/.v6/V6.md`)+ project(`./V6.md`)+ profile(`~/.v6/profiles/<name>/V6.md`)
- 4 级合并:home → parent → project → profile

### 7.2 vs Belief 关系

```python
# V6.md 的内容**也**成为 Belief,但 source = 'project_file',pinned = True
async def load_v6_md_as_beliefs(path: Path) -> list[Belief]:
    content = path.read_text()
    facts = await extract_facts(content)  # LLM 提取
    return [
        Belief(
            claim=f,
            confidence=0.95,
            source='project_file',
            provenance='user',
            pinned=True,
            ...
        )
        for f in facts
    ]
```

### 7.3 与 Hermes / agentskills.io 兼容

v6 同时识别(向后兼容):
- `~/.v6/V6.md`(v6 原生)
- `~/.hermes/CLAUDE.md`(Hermes 兼容)
- `./CLAUDE.md`(Claude Code 兼容)
- `./AGENTS.md`(广泛兼容)

---

## 八、Context Engine(借 Flue context.ts + 整合)

### 8.1 职责

```python
class ContextEngine:
    """Session 启动 / Operation 开始时,构造 context payload。"""
    
    async def discover_session_context(self, session: Session) -> SessionContext:
        """1. 加载 system prompt(byte-stable)
        2. 加载 profile beliefs(Mode A)
        3. 发现可用 workspace skills(只列描述,内容 on-demand)
        4. 发现可用 tools(toolset 锁定)
        """
    
    async def build_operation_context(
        self,
        session: Session,
        user_input: str,
    ) -> list[Message]:
        """1. 检索相关 belief(Mode B)
        2. 检索相关 episodic memory
        3. 组装 messages(I-4 alternation)
        """
```

---

## 九、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Belief 进 system prompt? | 进 / 不进 / 折中 | **不进**(只在 Mode A profile-static) | I-4 cache sacred |
| Memory backend 选哪个 | 自实现 / 用 Honcho / 用 mem0 / 多 backend | **多 backend ABC + 自实现起步** | I-5 全 adapter 化 |
| Skill 格式 | 自创 / Hermes / Flue / agentskills.io | **多兼容(主用 agentskills.io)** | 生态接入 |
| Curator 跑 LLM review | 跑 / 不跑 | **跑**(但只在 stale / 失败模式) | 借 Hermes 证明有效 |
| 用户写的 skill 自动改 | 自动 / 永不 | **永不**(provenance=user 免疫) | 信任 |
| V6.md 同时是 belief? | 是 / 否 | **是**(source=project_file) | 统一治理 |
| Working memory 7±2 | 强制 / 软建议 | **软建议**(Session 级 attention_focus 列表) | v5 概念保留 |

---

> 下一篇:[05_sandbox_runtime.md](./05_sandbox_runtime.md) — Sandbox 抽象 + 多 deploy target
