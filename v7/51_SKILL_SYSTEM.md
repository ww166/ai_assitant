# 51 · Skill 系统 v7(Skill System)

> v7 Skill 系统 = Skill 定义 + 生命周期 + Curator + agentskills.io 兼容。

---

## 一、Skill 定义

### 1.1 Skill Schema

```python
@dataclass
class Skill:
    """v7 Skill 定义。"""
    
    id: SkillId
    name: str
    description: str
    
    # 触发
    trigger: str                                    # 何时使用
    trigger_keywords: list[str]                     # 关键词匹配
    
    # 行动
    action: str                                     # 做什么
    procedure: list[Step]                          # 步骤
    
    # 示例
    examples: list[Example]
    
    # 加载级别
    load_level: Literal['L1', 'L2', 'L3']           # L1=always-on, L2=on-demand, L3=manual
    
    # 来源
    source: SkillSource
    provenance: Literal['user', 'agent', 'system']
    
    # 生命周期
    lifecycle: SkillLifecycle
    
    # 元数据
    version: int
    created_at: datetime
    last_modified: datetime
    author: ComponentId
    
    # 统计
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    last_used_at: datetime | None
    avg_effectiveness: float = 0.0
    
    # 嵌入
    embedding_id: str | None
    
    # 依赖
    required_skills: list[SkillId]
    required_tools: list[str]
    
    # v7 增强
    pinned: bool
    evidence: list[FileLineEvidence]               # 创建时的证据
```

### 1.2 Skill Lifecycle

```python
class SkillLifecycle(str, Enum):
    """v7 Skill 生命周期。"""
    
    EXPERIMENTAL = 'experimental'                  # 刚创建
    STABLE = 'stable'                              # 验证通过
    DEPRECATED = 'deprecated'                      # 不推荐
    ARCHIVED = 'archived'                          # 已归档
```

---

## 二、Skill Frontmatter(YAML 兼容 agentskills.io)

```yaml
---
name: input-validation
description: |
  Always validate and sanitize user input before processing.
  Use this skill when handling user input that will be processed by the system.
version: 1.2.0
author: agent_extracted
provenance: agent
lifecycle: stable
load_level: L2
trigger_keywords:
  - validate input
  - user input
  - sanitize
required_tools:
  - read
  - edit
required_skills: []
---

# Input Validation Skill

## When to Use
Use this skill whenever you encounter user input that will be processed by the system...

## Procedure
1. Identify all input fields
2. Check for SQL injection patterns
3. Check for XSS patterns
4. Validate against schema
5. Sanitize using appropriate method

## Examples

### Example 1
**Input**: "Add user: John'; DROP TABLE users;--"
**Action**: Detect SQL injection, reject input

### Example 2
...
```

---

## 三、Skill Library

### 3.1 Library Schema

```python
class SkillLibrary:
    """v7 Skill Library。"""
    
    def __init__(self, store: SkillStore, vector_index: VectorIndex):
        self.store = store
        self.vector_index = vector_index
        self.usage_stats: dict[SkillId, UsageStats] = {}
        self.provenance_index: dict[Literal['user', 'agent', 'system'], set[SkillId]] = {
            'user': set(),
            'agent': set(),
            'system': set(),
        }
    
    async def add(self, skill: Skill) -> None:
        """添加 skill。"""
        
        # 用户创建 → pinned,不可 Curator 修改
        if skill.source.kind == 'user':
            skill.pinned = True
        
        # 验证
        validate_skill(skill)
        
        # 保存
        await self.store.save(skill)
        
        # 索引
        await self._index(skill)
        
        # 记录 provenance
        self.provenance_index[skill.provenance].add(skill.id)
    
    async def search(
        self,
        query: str,
        k: int = 5,
        load_level: Literal['L1', 'L2', 'L3'] | None = None,
        lifecycle_filter: list[SkillLifecycle] | None = None,
    ) -> list[Skill]:
        """检索 skill。"""
        
        candidates = await self.vector_index.search(
            query_embedding=await embed(query),
            k=k * 3,
            filter=self._build_filter(load_level, lifecycle_filter),
        )
        
        # 加载完整 skill
        skill_ids = [c.id for c in candidates]
        skills = await self.store.get_many(skill_ids)
        
        # 重排
        reranked = await self.rerank(query, skills)
        
        return reranked[:k]
```

---

## 四、Skill 加载(I-4 友好)

### 4.1 三级加载(继承 v6)

```python
class SkillLoader:
    """v7 Skill 三级加载。"""
    
    async def load_for_session(
        self,
        session: Session,
    ) -> LoadedSkills:
        """为 session 加载 skills。"""
        
        loaded = LoadedSkills()
        
        # L1: always-on(进 system prompt)
        l1_skills = await self.library.search(
            query='',                        # 不基于 query
            load_level='L1',
        )
        loaded.always_on = l1_skills
        
        # L2: model-invocable(description 进 system prompt)
        l2_skills = await self.library.search(
            query='',
            load_level='L2',
        )
        loaded.model_invocable = l2_skills
        
        # L3: manual-only(不进 prompt,用户触发)
        # 不自动加载
        
        return loaded
    
    async def build_skill_section(self, skills: LoadedSkills) -> str:
        """构造 skill section(进 system prompt)。"""
        
        lines = []
        
        if skills.always_on:
            lines.append('## Always Active Skills')
            for s in skills.always_on:
                lines.append(f"- {s.name}: {s.description}")
        
        if skills.model_invocable:
            lines.append('\n## Available Skills (use when relevant)')
            for s in skills.model_invocable:
                lines.append(f"- {s.name}: {s.description}")
                lines.append(f"  trigger: {s.trigger}")
        
        return '\n'.join(lines)
```

### 4.2 Skill 触发匹配

```python
class SkillMatcher:
    """v7 Skill 触发匹配。"""
    
    async def should_trigger(
        self,
        skill: Skill,
        context: dict,
    ) -> tuple[bool, float]:
        """决定是否触发 skill。"""
        
        # 1. 关键词匹配
        if any(kw.lower() in context.get('query', '').lower() for kw in skill.trigger_keywords):
            return True, 0.9
        
        # 2. 语义匹配
        similarity = await self.semantic_match(skill, context)
        if similarity > 0.7:
            return True, similarity
        
        # 3. LLM 决策
        decision = await self.llm_decide(skill, context)
        return decision.trigger, decision.confidence
```

---

## 五、Skill 提取(学习闭环)

详见 [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md)。

```python
class SkillExtractor:
    """v7 Skill 提取器。"""
    
    async def extract_from_success(
        self,
        episode: Episode,
    ) -> Skill | None:
        """从成功 episode 提取 skill。"""
        
        # 1. 检查可重复性
        if not self._is_repeatable(episode):
            return None
        
        # 2. LLM 提取
        skill_data = await self._llm_extract(episode)
        
        # 3. 验证
        if not self._validate_skill_data(skill_data):
            return None
        
        # 4. 反理性化检查
        if await self._is_rationalization(skill_data, episode):
            return None
        
        # 5. 创建 skill
        skill = Skill(
            id=SkillId(ulid()),
            name=skill_data.name,
            description=skill_data.description,
            trigger=skill_data.trigger,
            procedure=skill_data.procedure,
            examples=skill_data.examples,
            source=SkillSource.from_episode(episode),
            provenance='agent',
            lifecycle=SkillLifecycle.EXPERIMENTAL,
            evidence=skill_data.evidence,                  # file:line
            created_at=utcnow(),
        )
        
        await self.library.add(skill)
        return skill
```

---

## 六、Curator(继承 Hermes)

### 6.1 Curator 职责

```python
class SkillCurator:
    """v7 Skill Curator。"""
    
    async def review_cycle(self) -> list[CuratorAction]:
        """定期审核。"""
        
        actions = []
        
        for skill in await self.library.all():
            stats = self.library.usage_stats.get(skill.id)
            if not stats:
                continue
            
            # 1. 长期未用 → archive
            if (stats.days_since_use > 90 and 
                stats.total_uses < 5 and 
                skill.lifecycle != SkillLifecycle.ARCHIVED):
                actions.append(CuratorAction(
                    action='archive',
                    skill_id=skill.id,
                    reason='unused',
                ))
            
            # 2. 高失败率 → deprecate
            if stats.total_uses > 10 and stats.failure_rate > 0.5:
                actions.append(CuratorAction(
                    action='deprecate',
                    skill_id=skill.id,
                    reason='high_failure_rate',
                ))
            
            # 3. 高使用 + 低失败 → promote
            if (stats.total_uses > 50 and 
                stats.failure_rate < 0.1 and 
                skill.lifecycle == SkillLifecycle.EXPERIMENTAL):
                actions.append(CuratorAction(
                    action='promote',
                    skill_id=skill.id,
                    reason='high_success',
                ))
            
            # 4. user-authored → NEVER modify
            if skill.provenance == 'user':
                actions.append(CuratorAction(
                    action='protect',
                    skill_id=skill.id,
                ))
        
        return actions
```

### 6.2 Curator 不变量

```python
# Curator 约束(借 Hermes)
CURATOR_CONSTRAINTS = [
    'user_authored_skills_are_immutable',            # 用户创建 → 不可 Curator 修改
    'agent_authored_can_be_deprecated',               # Agent 创建 → 可弃用
    'archive_keeps_history',                          # 归档保留历史
    'deprecation_keeps_examples',                     # 弃用保留示例
    'promotion_requires_n_uses',                      # 提升需要 N 次使用
    'rollback_supported',                             # 支持回滚
]
```

---

## 七、Skill 演化

### 7.1 版本管理

```python
class SkillVersionManager:
    """v7 Skill 版本管理。"""
    
    async def create_version(
        self,
        skill_id: SkillId,
        new_data: dict,
        author: ComponentId,
    ) -> Skill:
        """创建新版本。"""
        
        old = await self.library.get(skill_id)
        
        new = Skill(
            id=skill_id,                                # 同 ID
            version=old.version + 1,
            **new_data,
            created_at=utcnow(),
        )
        
        # 保存(新版本,旧版本保留)
        await self.save_version(old)
        await self.save_version(new)
        
        return new
    
    async def rollback(self, skill_id: SkillId, target_version: int) -> Skill:
        """回滚。"""
        
        target = await self.get_version(skill_id, target_version)
        return await self.create_version(skill_id, target.model_dump(), author='rollback')
```

### 7.2 Skill 性能追踪

```python
class SkillPerformanceTracker:
    """v7 Skill 性能追踪。"""
    
    async def record_use(
        self,
        skill: Skill,
        success: bool,
        duration_seconds: float,
    ) -> None:
        """记录 skill 使用。"""
        
        stats = self.library.usage_stats.setdefault(
            skill.id,
            UsageStats(),
        )
        
        stats.total_uses += 1
        stats.last_used_at = utcnow()
        
        if success:
            stats.success_count += 1
        else:
            stats.failure_count += 1
        
        stats.avg_duration_seconds = (
            (stats.avg_duration_seconds * (stats.total_uses - 1) + duration_seconds)
            / stats.total_uses
        )
        
        # 更新 skill 的统计
        skill.usage_count = stats.total_uses
        skill.success_count = stats.success_count
        skill.failure_count = stats.failure_count
        skill.avg_effectiveness = (
            stats.success_count / max(stats.total_uses, 1)
        )
```

---

## 八、Skill 持久化

```python
class SkillStore:
    """v7 Skill 存储(文件系统)。"""
    
    BASE_PATH = Path.home() / '.v7' / 'skills'
    
    async def save(self, skill: Skill) -> None:
        """保存 skill。"""
        
        # 用 frontmatter + Markdown
        path = self._get_path(skill)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        content = self._serialize(skill)
        path.write_text(content)
    
    def _serialize(self, skill: Skill) -> str:
        """序列化为 YAML frontmatter + Markdown。"""
        
        # Frontmatter
        fm = yaml.dump(skill_to_dict(skill), default_flow_style=False)
        
        # Body
        body = skill.description  # 或更详细的 description
        
        return f"---\n{fm}---\n\n{body}"
    
    async def load_all(self) -> list[Skill]:
        """加载所有 skill。"""
        
        skills = []
        for path in self.BASE_PATH.rglob('SKILL.md'):
            skill = self._parse(path.read_text())
            skills.append(skill)
        
        return skills
```

---

## 九、Skill 测试

```python
def test_skill_extraction():
    """测试 skill 提取。"""
    
    episode = create_test_episode(success=True, observations_count=5)
    
    extractor = SkillExtractor(library)
    skill = await extractor.extract_from_success(episode)
    
    assert skill is not None
    assert skill.evidence  # 必有证据
    assert skill.lifecycle == SkillLifecycle.EXPERIMENTAL

def test_skill_curator_promote():
    """测试 curator 提升。"""
    
    skill = create_test_skill(
        usage_count=100,
        success_count=98,
        lifecycle=SkillLifecycle.EXPERIMENTAL,
    )
    
    curator = SkillCurator(library)
    actions = await curator.review_cycle()
    
    assert any(a.action == 'promote' and a.skill_id == skill.id for a in actions)

def test_user_skill_immutable():
    """测试 user-authored skill 不可被 curator 修改。"""
    
    user_skill = create_test_skill(provenance='user', pinned=True)
    
    curator = SkillCurator(library)
    # 尝试弃用,应被保护
    actions = await curator.review_cycle()
    
    assert not any(a.action in ('deprecate', 'archive') for a in actions if a.skill_id == user_skill.id)
```

---

## 十、Skill Dashboard

```python
class SkillDashboard:
    """v7 Skill 仪表板。"""
    
    async def metrics(self) -> SkillMetrics:
        return SkillMetrics(
            total_skills=len(self.library),
            by_lifecycle={
                'experimental': self.library.count_by_lifecycle(SkillLifecycle.EXPERIMENTAL),
                'stable': self.library.count_by_lifecycle(SkillLifecycle.STABLE),
                'deprecated': self.library.count_by_lifecycle(SkillLifecycle.DEPRECATED),
                'archived': self.library.count_by_lifecycle(SkillLifecycle.ARCHIVED),
            },
            top_used=await self.top_used(k=10),
            failure_rate_distribution=await self.failure_distribution(),
            curator_actions_pending=await self.curator.pending_actions(),
        )
```

---

## 十一、与其他组件集成

| 组件 | 集成 |
|------|------|
| Tool System | skill 可调用 tool |
| Learning Loop | 提取 skill |
| Context Retriever | 检索相关 skill |
| Vector Store | skill 向量索引 |

---

## 十二、agentskills.io 兼容

v7 skill 格式与 agentskills.io 兼容:

```
~/.v7/skills/
├── input-validation/
│   └── SKILL.md          # YAML frontmatter + Markdown
├── code-review/
│   └── SKILL.md
└── deploy-staging/
    └── SKILL.md
```

每个目录包含一个 SKILL.md,前面是 YAML frontmatter,后面是 Markdown body。

---

## 十三、案例研究

### 13.1 案例:Code Review Skill

```yaml
name: code-review-checklist
description: Perform thorough code review following team standards
trigger_keywords:
  - review code
  - code review
  - pull request
  - PR review
procedure:
  - step: "Check code style (PEP 8 for Python)"
  - step: "Verify type hints"
  - step: "Check test coverage"
  - step: "Review for security issues"
  - step: "Verify documentation"
examples:
  - input: "Review this PR: ..."
    output: "Found 3 issues: ..."
```

### 13.2 案例:从 Episode 提取 Skill

```python
# Episode: 用户多次问"如何处理日期",Agent 用了 moment.js
episode = Episode(
    summary='Help user format dates using moment.js',
    success=True,
    observations_count=8,
)

extracted = await skill_extractor.extract_from_success(episode)

# Result:
# Skill(name='date-formatting-moment',
#       description='Format dates using moment.js library',
#       trigger_keywords=['date', 'format', 'moment'],
#       procedure=['Import moment', 'Use moment().format()', ...],
#       evidence=[file:line references])
```

---

## 十四、反思

**反思 1**:Skill 数量
- 太多 = 难选,太少 = 不够
- v7 默认 7 + dynamic

**反思 2**:Skill 质量
- LLM 提取可能不准
- v7 用反理性化 + Curator

**反思 3**:Skill vs Prompt
- Skill 是程序化(可调用)
- Prompt 是上下文(描述)
- v7 两者结合

**反思 4**:跨项目 Skill
- Skill 库多大合适?
- v7 默认 1000(可配)

---

> **下一篇**:[61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) — Harness 12-factor