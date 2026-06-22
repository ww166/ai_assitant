# 132 · CLAUDE.md / AGENTS.md 内存兼容 v7

> v7 完整兼容 Claude Code 的 CLAUDE.md 和 AGENTS.md 体系,自动升级为 v7 Constraint。

**参考来源**:
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/skills
- AGENTS.md 标准

---

## 一、Claude Code 内存体系

### 1.1 CLAUDE.md 加载顺序(官方)

来源:https://code.claude.com/docs/en/memory

| 优先级 | 位置 | 用途 | 共享 |
|--------|------|------|------|
| 1(最高) | Managed policy(`/Library/Application Support/ClaudeCode/CLAUDE.md`、`/etc/claude-code/CLAUDE.md`、`C:\Program Files\ClaudeCode\CLAUDE.md`) | 组织级策略 | 全组织 |
| 2 | User instructions(`~/.claude/CLAUDE.md`) | 个人偏好 | 仅自己(所有项目) |
| 3 | Project instructions(`./CLAUDE.md` 或 `./.claude/CLAUDE.md`) | 团队规范 | 团队(版本控制) |
| 4(最低) | Local instructions(`./CLAUDE.local.md`) | 本地覆盖 | 仅自己(当前项目,gitignore) |

### 1.2 v7 完整兼容(加载顺序)

```python
class V7MemoryLoader:
    """v7 内存加载器(对齐 Claude Code 加载顺序)。"""
    
    # v7 路径(扩展 Claude Code,支持 AGENTS.md)
    SEARCH_PATHS = [
        # Managed policy(最高优先级)
        '/Library/Application Support/ClaudeCode/CLAUDE.md',         # macOS
        '/etc/claude-code/CLAUDE.md',                                 # Linux/WSL
        'C:/Program Files/ClaudeCode/CLAUDE.md',                     # Windows
        
        # AGENTS.md 标准(替代 OpenAI Codex)
        '/etc/agents.md',                                              # v7 扩展
        '~/.agents/AGENTS.md',
        
        # User
        '~/.claude/CLAUDE.md',
        '~/.v7/CLAUDE.md',                                            # v7 扩展
        '~/.v7/AGENTS.md',
        
        # Project
        './CLAUDE.md',
        './.claude/CLAUDE.md',
        './AGENTS.md',                                                 # v7 必读
        './.v7/CLAUDE.md',                                            # v7 扩展
        './.agents.md',                                                # v7 扩展
        
        # Local(最低优先级,gitignore)
        './CLAUDE.local.md',
        './.v7/CLAUDE.local.md',
    ]
    
    async def load_all(self, working_dir: str) -> LoadedMemory:
        """加载所有 CLAUDE.md + AGENTS.md(按 Claude Code 顺序)。"""
        
        loaded = LoadedMemory()
        
        for path_template in self.SEARCH_PATHS:
            # 解析路径(替换 ~ 等)
            path = self._resolve_path(path_template, working_dir)
            
            if path.exists():
                content = path.read_text(encoding='utf-8')
                
                # v7 增强:解析 @imports
                content = await self._expand_imports(content, working_dir)
                
                # 解析 frontmatter
                metadata, body = self._parse_frontmatter(content)
                
                loaded.add(
                    source_path=str(path),
                    scope=self._infer_scope(path),
                    metadata=metadata,
                    content=body,
                )
        
        return loaded
    
    def _infer_scope(self, path: str) -> MemoryScope:
        """推断 scope(对齐 Claude Code)。"""
        
        if 'Application Support' in path or '/etc/claude-code' in path or 'Program Files' in path:
            return MemoryScope.MANAGED
        
        if '/.claude/' in path and 'CLAUDE.md' in path and '/.claude/' in path.replace('CLAUDE.md', ''):
            return MemoryScope.PROJECT
        
        if 'CLAUDE.local.md' in path:
            return MemoryScope.LOCAL
        
        if path.startswith(str(Path.home())):
            return MemoryScope.USER
        
        return MemoryScope.PROJECT
```

---

## 二、AGENTS.md 标准

### 2.1 v7 原生支持

来源:Claude Code 文档(Claude Code reads CLAUDE.md, not AGENTS.md)和 Codex 标准

```python
AGENTS_MD_LOAD_POLICY = """
v7 自动检测并加载 AGENTS.md(优先级):

1. ./AGENTS.md(项目级)
2. ~/.agents/AGENTS.md(用户级)
3. /etc/agents.md(系统级)

如果同时存在 CLAUDE.md 和 AGENTS.md,v7 自动 merge:
- 优先 AGENTS.md 作为 v7 Constraint 来源(更严格)
- CLAUDE.md 作为 v7 Preference 来源(用户偏好)
"""
```

### 2.2 自动 merge 策略

```python
class AGENTSMDMerger:
    """v7 AGENTS.md + CLAUDE.md 自动 merge。"""
    
    async def merge(
        self,
        claude_md: MemoryFile,
        agents_md: MemoryFile,
    ) -> MergedMemory:
        """合并两个内存文件。"""
        
        merged = MergedMemory()
        
        # 1. AGENTS.md 规则 → v7 Constraint(强约束)
        for rule in self._parse_rules(agents_md.content):
            merged.constraints.append(Constraint(
                type=ConstraintType.from_text(rule),
                description=rule.text,
                scope=self._infer_scope(agents_md),
                source=ConstraintSource(kind='external_doc', reference=agents_md.path),
                provenance='system',                                 # AGENTS.md 是系统级
                pinned=True,                                          # 强制
            ))
        
        # 2. CLAUDE.md 规则 → v7 Preference(用户偏好)
        for rule in self._parse_rules(claude_md.content):
            merged.preferences.append(Constraint(
                type=ConstraintType.PREFERENCE,
                description=rule.text,
                scope=self._infer_scope(claude_md),
                source=ConstraintSource(kind='user_stated', speaker='user'),
                provenance='user',
                pinned=True,
            ))
        
        # 3. 引用关系(避免重复)
        # 4. 冲突检测(I-8)
        conflicts = detect_conflicts(merged.constraints)
        if conflicts:
            # 警告用户
            await notify_user(f'CLAUDE.md 与 AGENTS.md 冲突: {conflicts}')
        
        return merged
```

---

## 三、Claude Code Auto Memory 与 v7 Belief Store

### 3.1 对比

| 维度 | Claude Code Auto Memory | v7 Belief Store |
|------|------------------------|------------------|
| 写者 | Claude 自动 | Claude 自动 + 用户手动 |
| 内容 | 学习笔记 | Bayesian Belief(带 confidence) |
| 存储位置 | Per-repo,共享 worktree | BeliefStore(persistent) |
| 加载 | 每次 session(前 200 行/25KB) | 检索式(按相关性) |
| 类型 | Free-form notes | Typed Belief(Type / Provenance / Source) |
| Decay | 无 | ✅ 指数衰减 + I-12 传播 |
| Conflict | 无 | ✅ Bayesian 矛盾解决 |
| Pinned | 无 | ✅ 用户 pin 防自动衰减 |

### 3.2 v7 实现 Auto Memory 兼容

```python
class V7AutoMemoryAdapter:
    """v7 适配 Claude Code Auto Memory。"""
    
    AUTO_MEMORY_PATH = Path.home() / '.claude' / 'agent-memory'
    V7_MEMORY_PATH = Path.home() / '.v7' / 'auto_memory'
    
    async def load_claude_code_memory(self) -> list[Belief]:
        """加载 Claude Code 格式的 auto memory(转 v7 Belief)。"""
        
        beliefs = []
        
        for memory_file in self.AUTO_MEMORY_PATH.rglob('*.md'):
            content = memory_file.read_text()
            
            # 解析 frontmatter
            metadata, body = self._parse_frontmatter(content)
            
            # 转 v7 Belief
            belief = Belief(
                id=BeliefId(ulid()),
                claim=body.strip(),
                confidence=metadata.get('confidence', 0.7),
                source=BeliefSource(
                    kind='inferred',
                    speaker='agent',
                    reference=str(memory_file),
                ),
                provenance='agent',
                pinned=False,
                created_at=metadata.get('created_at', utcnow()),
            )
            beliefs.append(belief)
        
        return beliefs
    
    async def save_v7_memory_to_claude_format(self, belief: Belief) -> None:
        """保存 v7 Belief 到 Claude Code 格式(双向兼容)。"""
        
        # 选目录
        target_dir = self.AUTO_MEMORY_PATH / belief.tags[0] if belief.tags else self.AUTO_MEMORY_PATH
        
        # 转 frontmatter
        content = self._belief_to_claude_markdown(belief)
        
        # 写文件
        path = target_dir / f'{belief.id}.md'
        path.write_text(content)
    
    def _belief_to_claude_markdown(self, belief: Belief) -> str:
        """v7 Belief → Claude Code Markdown。"""
        
        return f"""---
created_at: {belief.created_at.isoformat()}
confidence: {belief.confidence}
provenance: {belief.provenance}
---

{belief.claim}
"""
```

---

## 四、Subagent Memory(对齐 Claude Code)

来源:Claude Code 文档 - subagent persistent memory

```python
class V7SubagentMemoryManager:
    """v7 Subagent Memory(对齐 Claude Code 行为)。"""
    
    def __init__(self):
        self.subagent_memory: dict[SubagentType, MemoryStore] = {}
    
    def get_memory_dir(self, subagent_type: SubagentType, scope: MemoryScope) -> Path:
        """获取 subagent memory 目录(对齐 Claude Code 路径)。"""
        
        if scope == MemoryScope.USER:
            return Path.home() / '.claude' / 'agent-memory' / subagent_type.value
        elif scope == MemoryScope.PROJECT:
            return Path.cwd() / '.claude' / 'agent-memory' / subagent_type.value
    
    async def load_subagent_memory(
        self,
        subagent_type: SubagentType,
        scope: MemoryScope,
    ) -> list[Belief]:
        """加载 subagent 的 memory(自动适配 Claude Code 格式)。"""
        
        memory_dir = self.get_memory_dir(subagent_type, scope)
        
        if not memory_dir.exists():
            return []
        
        beliefs = []
        for memory_file in memory_dir.rglob('*.md'):
            beliefs.extend(await self.load_claude_code_memory_file(memory_file))
        
        return beliefs
```

---

## 五、@imports 兼容

来源:Claude Code 文档 - `@path/to/file` 语法

```python
class V7ImportsExpander:
    """v7 @imports 展开器(对齐 Claude Code)。"""
    
    MAX_DEPTH = 4                                      # Claude Code 限制
    
    async def expand(self, content: str, base_dir: str) -> str:
        """递归展开 @imports。"""
        
        return await self._expand_recursive(content, base_dir, depth=0)
    
    async def _expand_recursive(
        self,
        content: str,
        base_dir: str,
        depth: int,
    ) -> str:
        if depth >= self.MAX_DEPTH:
            raise ImportDepthExceededError(f'Max import depth {self.MAX_DEPTH} exceeded')
        
        # 跳过 code span 和 code block
        # 简化:正则匹配 `@path/to/file`(不在 backtick 内)
        pattern = re.compile(r'(?<!`)(?<!`)@([^\s`]+)(?<!`)(?!`)')
        
        async def replace_import(match):
            path = match.group(1)
            
            # 解析路径(相对 / 绝对 / home)
            if path.startswith('~'):
                full_path = Path.home() / path[2:]
            elif path.startswith('/'):
                full_path = Path(path)
            else:
                full_path = Path(base_dir) / path
            
            # 读取 + 递归展开
            if full_path.exists():
                imported = full_path.read_text(encoding='utf-8')
                return await self._expand_recursive(imported, str(full_path.parent), depth + 1)
            
            return match.group(0)         # 保留原样(让 Claude 看到错误)
        
        # 使用 asyncio.gather 并行展开
        matches = list(pattern.finditer(content))
        results = await asyncio.gather(*[replace_import(m) for m in matches])
        
        result = content
        for m, r in zip(matches, results):
            result = result[:m.start()] + r + result[m.end():]
        
        return result
```

---

## 六、.claude/rules/ 路径作用域规则

来源:Claude Code 文档

```python
class V7PathScopedRules:
    """v7 .claude/rules/ 兼容。"""
    
    async def load_rules(self, working_dir: str) -> list[PathRule]:
        """加载 .claude/rules/ 下的规则。"""
        
        rules = []
        rules_dir = Path(working_dir) / '.claude' / 'rules'
        
        if not rules_dir.exists():
            return rules
        
        for rule_file in rules_dir.rglob('*.md'):
            content = rule_file.read_text()
            metadata, body = self._parse_frontmatter(content)
            
            rules.append(PathRule(
                id=PathRuleId(ulid()),
                path_pattern=metadata.get('paths', '**/*'),         # glob pattern
                content=body,
                scope=PathRuleScope.PROJECT,
                source_file=str(rule_file),
            ))
        
        return rules
    
    def matches(self, rule: PathRule, file_path: str) -> bool:
        """检查 rule 是否匹配 file_path。"""
        
        import fnmatch
        return fnmatch.fnmatch(file_path, rule.path_pattern)
    
    def get_applicable_rules(self, file_path: str, rules: list[PathRule]) -> list[PathRule]:
        """获取适用于 file_path 的所有 rules。"""
        return [r for r in rules if self.matches(r, file_path)]
```

---

## 七、init 命令兼容

来源:Claude Code `/init` 命令

```python
class V7InitCommand:
    """v7 init 命令(对齐 Claude Code /init)。"""
    
    async def run(self, project_dir: str, interactive: bool = False) -> InitResult:
        """初始化 v7 项目(类似 Claude Code /init)。"""
        
        # 1. 检查现有 CLAUDE.md / AGENTS.md
        existing = self._find_existing(project_dir)
        
        if existing:
            # 已有 → 提议改进(不覆盖)
            suggestions = await self._suggest_improvements(existing)
            return InitResult(
                action='suggestions',
                suggestions=suggestions,
            )
        
        # 2. 用 Explore subagent 探索代码库
        explore_result = await self.explore_subagent.explore(project_dir)
        
        # 3. 用 LLM 生成 CLAUDE.md + AGENTS.md
        if interactive:
            # 交互式(分阶段)
            return await self._interactive_init(project_dir, explore_result)
        else:
            # 自动
            return await self._auto_init(project_dir, explore_result)
    
    async def _auto_init(self, project_dir: str, explore: ExploreResult) -> InitResult:
        """自动生成 CLAUDE.md + AGENTS.md。"""
        
        prompt = INIT_GENERATION_PROMPT.format(
            project_name=Path(project_dir).name,
            languages=explore.languages,
            frameworks=explore.frameworks,
            build_commands=explore.build_commands,
            test_commands=explore.test_commands,
            conventions=explore.conventions,
        )
        
        claude_md, agents_md = await llm.generate(prompt, schema=InitOutputSchema)
        
        # 写文件
        (Path(project_dir) / 'CLAUDE.md').write_text(claude_md)
        (Path(project_dir) / 'AGENTS.md').write_text(agents_md)
        
        return InitResult(action='created', claude_md=claude_md, agents_md=agents_md)
```

---

## 八、与 Claude Code 完整兼容的迁移

### 8.1 迁移命令

```bash
# v7 import-claude-code-project
$ v7 import /path/to/claude-code-project

Detected:
  - 3 CLAUDE.md files
  - 8 subagents in .claude/agents/
  - 12 skills in .claude/skills/
  - 27 hooks in .claude/settings.json
  - 1 plugin in .claude/plugins/

Converting to v7:
  - CLAUDE.md → AGENTS.md (constraints) + CLAUDE.md (preferences)
  - Subagents → v7 Profile (with Supervisor)
  - Skills → v7 Skill Library
  - Hooks → v7 Hook System
  - Plugin → v7 Blueprint

Done. v7 project ready.
Run: v7 run
```

### 8.2 迁移实现

```python
class ClaudeCodeMigrator:
    """Claude Code → v7 迁移器。"""
    
    async def migrate_project(self, project_dir: str) -> MigrationReport:
        """迁移整个项目。"""
        
        report = MigrationReport()
        
        # 1. CLAUDE.md + AGENTS.md
        claude_md = await self._migrate_claude_md(project_dir)
        agents_md = await self._migrate_agents_md(project_dir)
        report.add('CLAUDE.md → AGENTS.md', claude_md)
        
        # 2. Subagents → v7 Profile
        for agent_file in Path(project_dir, '.claude/agents').rglob('*.md'):
            profile = await self._migrate_subagent(agent_file)
            report.add(f'Subagent {agent_file.name} → Profile', profile)
        
        # 3. Skills → v7 Skill
        for skill_dir in Path(project_dir, '.claude/skills').iterdir():
            skill = await self._migrate_skill(skill_dir)
            report.add(f'Skill {skill_dir.name}', skill)
        
        # 4. Settings → v7 Settings
        settings = await self._migrate_settings(Path(project_dir, '.claude/settings.json'))
        report.add('Settings', settings)
        
        # 5. Plugins → v7 Blueprint
        for plugin_dir in Path(project_dir, '.claude/plugins').iterdir():
            blueprint = await self._migrate_plugin(plugin_dir)
            report.add(f'Plugin {plugin_dir.name}', blueprint)
        
        return report
    
    async def _migrate_subagent(self, agent_file: Path) -> AgentProfile:
        """Claude Code subagent → v7 Profile。"""
        
        content = agent_file.read_text()
        metadata, body = self._parse_frontmatter(content)
        
        # v7 增强:自动挂 Supervisor
        profile = AgentProfile(
            name=metadata['name'],
            description=metadata['description'],
            system_prompt=body,
            tools=self._convert_tools(metadata.get('tools', [])),
            model=metadata.get('model', 'sonnet'),
            
            # v7 增强:Supervisor 强制
            supervisor=SupervisorConfig(
                monitoring_strategy='active',
                checks=[
                    InvariantCheck(['I-8', 'I-12']),
                    CostCheck(),
                    ProgressCheck(),
                ],
            ),
        )
        
        return profile
```

---

## 九、v7 完整兼容 vs 增强

### 9.1 兼容部分

| Claude Code | v7 | 状态 |
|-------------|-----|------|
| CLAUDE.md 4 级 scope | ✅ 完全兼容 | - |
| AGENTS.md import | ✅ 完全兼容 | - |
| 27 个 hook 事件 | ✅ 完全兼容 | - |
| 7 个 core tools | ✅ 完全兼容 | - |
| Subagent 配置 | ✅ 完全兼容 | - |
| Skill 标准(agentskills.io) | ✅ 完全兼容 | - |
| Settings.json | ✅ 兼容(.v7/settings.yaml) | - |
| Auto memory | ✅ 兼容 + 增强 | - |
| Subagent memory | ✅ 兼容 + 增强 | - |

### 9.2 v7 增强(超出 Claude Code)

| 维度 | Claude Code | v7 |
|------|-------------|-----|
| 需求一致性 | 无 | **I-8 形式化保证** |
| 约束传播 | 无 | **I-12 自动传播** |
| 监督 | 无 | **Supervisor 强制挂载** |
| Belief 类型 | Free-form | **Typed + Bayesian** |
| Decay | 无 | **指数衰减** |
| Conflict | 无 | **Bayesian 矛盾解决** |
| 审计 | 无 | **Structured Audit Log** |
| Memory Scope | 4 | **4 + Profile + Project + Global** |
| I-9 Liveness | 无 | **任务活性监控** |
| Compaction | 简单 | **+ Constraint Preservation** |

---

## 十、与其他文档集成

| 文档 | 集成 |
|------|------|
| [10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md) | CLAUDE.md → Constraint |
| [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md) | Constraint 存储 |
| [13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md) | 状态机 |
| [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) | 5 层记忆 |
| [42_BELIEF_STORE.md](./42_BELIEF_STORE.md) | Bayesian Belief |

---

## 十一、案例研究

### 11.1 案例:迁移 Claude Code 项目

```
原项目: /home/dev/my-project/
├── CLAUDE.md
├── .claude/
│   ├── settings.json
│   ├── agents/
│   │   ├── code-reviewer.md
│   │   └── security-auditor.md
│   ├── skills/
│   │   ├── code-review/SKILL.md
│   │   └── deploy-staging/SKILL.md
│   └── plugins/
│       └── custom-tool/

迁移后:
├── AGENTS.md (从 CLAUDE.md 提取硬约束)
├── CLAUDE.md (保留为偏好)
├── .v7/
│   ├── settings.yaml
│   ├── profiles/
│   │   ├── code-reviewer.yaml (含 Supervisor)
│   │   └── security-auditor.yaml
│   ├── skills/
│   │   ├── code-review/SKILL.md
│   │   └── deploy-staging/SKILL.md
│   └── blueprints/
│       └── custom-tool.md
```

### 11.2 案例:CLAUDE.md + AGENTS.md 冲突解决

```
AGENTS.md: "Python tests MUST pass before commit"
CLAUDE.md: "User prefers no tests"

v7 自动检测冲突(I-8):
- Conflict: AGENTS.md (system) vs CLAUDE.md (user)
- Resolution: AGENTS.md 优先(系统级 > 用户级)
- Action: 通知用户 + 询问澄清
```

---

## 十二、反思

**反思 1**:完全兼容的必要性
- 用户已有 Claude Code 工作流
- 必须支持平滑迁移

**反思 2**:约束 vs 偏好
- AGENTS.md → 约束(强制)
- CLAUDE.md → 偏好(用户)
- 这是 v7 关键创新

**反思 3**:Auto Memory 双向
- v7 用户能加载 Claude Code memory
- Claude Code 用户能用 v7 output

**反思 4**:生态互操作
- Blueprint 与 Plugin
- Skill 与 Skill
- Subagent 与 Profile

---

> **下一篇**:[133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) — Hooks 兼容