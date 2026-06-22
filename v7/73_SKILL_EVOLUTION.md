# 73 · Skill Evolution 详细 v7

> v7 Skill 生命周期 + 自动改进 + 防止 Skill 爆炸 + Curator。

---

## 一、Skill 演化循环

```
Experience → Pattern Recognition → Skill Proposal → Validation → Deployment → Tracking → Refinement
                                                                                              ↓
                                                                                         Archive/Deprecate
```

---

## 二、Skill 提取

### 2.1 从 Episode 提取

详见 [70_LEARNING_LOOP.md §2.1](./70_LEARNING_LOOP.md)。

### 2.2 从失败中提取(避免反模式)

```python
class AntiPatternExtractor:
    """v7 Anti-Pattern Skill 提取(从失败)。"""
    
    async def extract_from_failure(
        self,
        failed_episode: Episode,
    ) -> Skill | None:
        """从失败中提取 anti-pattern skill。"""
        
        # 1. 验证是反模式(可重复的失败)
        if not self._is_antipattern(failed_episode):
            return None
        
        # 2. 提取反模式
        skill_data = await self._llm_extract_antipattern(failed_episode)
        
        # 3. 创建 skill(trigger = 反模式描述)
        skill = Skill(
            name=skill_data.name,
            description=f'AVOID: {skill_data.description}',
            trigger=skill_data.trigger,
            action=f'DO NOT {skill_data.wrong_action}',
            procedure=skill_data.procedure,
            examples=skill_data.examples,
            lifecycle=SkillLifecycle.EXPERIMENTAL,
            provenance='agent',
            evidence=failed_episode.evidence,
        )
        
        return skill
    
    def _is_antipattern(self, episode: Episode) -> bool:
        """检查 episode 是否是反模式(多次失败)。"""
        
        # 必须失败
        if episode.success:
            return False
        
        # 必须多次发生(否则是偶发)
        similar_failures = self.find_similar_failures(episode)
        if len(similar_failures) < 2:
            return False
        
        return True
```

---

## 三、Skill 改进

### 3.1 A/B 测试

```python
class SkillABTester:
    """v7 Skill A/B 测试。"""
    
    async def setup_ab_test(
        self,
        skill_a: Skill,
        skill_b: Skill,
        traffic_split: tuple[float, float],         # e.g., (0.5, 0.5)
    ) -> ABTestConfig:
        """设置 A/B 测试。"""
        
        return ABTestConfig(
            id=ABTestId(ulid()),
            skill_a=skill_a,
            skill_b=skill_b,
            traffic_split=traffic_split,
            started_at=utcnow(),
            min_sample_size=100,
        )
    
    async def select_variant(
        self,
        config: ABTestConfig,
        request_id: str,
    ) -> Skill:
        """选择 variant。"""
        
        # 哈希 request_id → 一致性
        hash_val = hash(request_id) % 100
        cumulative = 0
        
        for skill, split in [(config.skill_a, config.traffic_split[0]), 
                              (config.skill_b, config.traffic_split[1])]:
            cumulative += split * 100
            if hash_val < cumulative:
                return skill
        
        return config.skill_a
    
    async def analyze(self, config: ABTestConfig) -> ABTestResult:
        """分析 A/B 测试结果。"""
        
        # 收集结果
        results_a = await self.get_results(config.skill_a.id)
        results_b = await self.get_results(config.skill_b.id)
        
        # 统计显著性
        p_value = compute_p_value(results_a.success_rate, results_b.success_rate)
        
        winner = (
            config.skill_a if results_a.success_rate > results_b.success_rate
            else config.skill_b
        )
        
        return ABTestResult(
            winner=winner,
            confidence=1 - p_value,
            sample_size=results_a.count + results_b.count,
            significant=p_value < 0.05,
        )
```

### 3.2 Skill 合并

```python
class SkillMerger:
    """v7 Skill 合并器。"""
    
    async def merge_similar(
        self,
        skill_a: Skill,
        skill_b: Skill,
    ) -> Skill:
        """合并两个相似 skill。"""
        
        # 1. 验证可合并
        if not self._can_merge(skill_a, skill_b):
            raise CannotMergeError(...)
        
        # 2. LLM 综合
        prompt = SKILL_MERGE_PROMPT.format(
            skill_a=skill_a,
            skill_b=skill_b,
        )
        
        merged_data = await llm.generate(prompt, schema=SkillMergeSchema)
        
        # 3. 创建合并版
        merged = Skill(
            id=skill_a.id,                            # 保留 a 的 ID
            version=max(skill_a.version, skill_b.version) + 1,
            name=merged_data.name,
            description=merged_data.description,
            trigger=merged_data.trigger,
            action=merged_data.action,
            procedure=merged_data.procedure,
            examples=merged_data.examples + skill_a.examples + skill_b.examples,
            evidence=merged_data.evidence,
            lifecycle=SkillLifecycle.EXPERIMENTAL,     # 重新验证
            provenance='agent',
            created_at=utcnow(),
        )
        
        # 4. 归档旧版本
        skill_a.lifecycle = SkillLifecycle.ARCHIVED
        skill_b.lifecycle = SkillLifecycle.ARCHIVED
        
        return merged
```

---

## 四、Skill 拆分

```python
class SkillSplitter:
    """v7 Skill 拆分器(过大的 skill 拆分)。"""
    
    async def split_if_too_large(
        self,
        skill: Skill,
        max_procedure_steps: int = 7,
    ) -> list[Skill] | None:
        """如果 skill 太大,拆分为多个。"""
        
        if len(skill.procedure) <= max_procedure_steps:
            return None
        
        # LLM 拆分
        prompt = SKILL_SPLIT_PROMPT.format(
            skill=skill,
            max_steps=max_procedure_steps,
        )
        
        split_data = await llm.generate(prompt, schema=SkillSplitSchema)
        
        # 创建拆分后的 skills
        new_skills = []
        for sub_skill_data in split_data.sub_skills:
            new_skills.append(Skill(
                name=sub_skill_data.name,
                description=sub_skill_data.description,
                procedure=sub_skill_data.procedure,
                # 继承原 skill 的元数据
                lifecycle=SkillLifecycle.EXPERIMENTAL,
                provenance=skill.provenance,
                required_skills=[skill.id] + sub_skill_data.required_skills,
                evidence=sub_skill_data.evidence,
            ))
        
        # 归档原 skill
        skill.lifecycle = SkillLifecycle.ARCHIVED
        
        return new_skills
```

---

## 五、Skill 推荐

```python
class SkillRecommender:
    """v7 Skill 推荐器。"""
    
    async def recommend(
        self,
        context: dict,
        k: int = 3,
    ) -> list[SkillRecommendation]:
        """根据上下文推荐 skills。"""
        
        # 1. 向量检索
        candidates = await self.skill_library.search(
            query=context.get('query', ''),
            k=k * 3,
        )
        
        # 2. 评分
        recommendations = []
        for skill in candidates:
            score = await self._compute_recommendation_score(skill, context)
            recommendations.append(SkillRecommendation(
                skill=skill,
                score=score,
                reason=await self._explain_recommendation(skill, context),
            ))
        
        # 3. 排序
        recommendations.sort(key=lambda r: r.score, reverse=True)
        
        return recommendations[:k]
    
    async def _compute_recommendation_score(
        self,
        skill: Skill,
        context: dict,
    ) -> float:
        """v7 Skill 推荐评分。"""
        
        # 1. 语义相似度
        relevance = await self.semantic_match(skill, context)
        
        # 2. 历史成功率
        stats = self.skill_library.usage_stats.get(skill.id)
        success_rate = stats.success_count / max(stats.total_uses, 1) if stats else 0.5
        
        # 3. Recency
        recency = self._recency_score(skill)
        
        # 加权
        return (
            0.5 * relevance +
            0.3 * success_rate +
            0.2 * recency
        )
```

---

## 六、Skill 性能分析

### 6.1 Effectiveness Metrics

```python
class SkillEffectivenessAnalyzer:
    """v7 Skill 效果分析。"""
    
    async def analyze(self, skill: Skill) -> EffectivenessReport:
        """分析单个 skill 的效果。"""
        
        uses = await self.get_all_uses(skill.id)
        
        if not uses:
            return EffectivenessReport(skill_id=skill.id, insufficient_data=True)
        
        # 1. 成功率
        success_rate = sum(1 for u in uses if u.success) / len(uses)
        
        # 2. 平均耗时
        avg_duration = sum(u.duration for u in uses) / len(uses)
        
        # 3. 失败模式
        failure_modes = await self._analyze_failures(uses)
        
        # 4. 用户反馈
        feedback = await self._collect_user_feedback(skill)
        
        # 5. 与替代 skills 的对比
        alternatives = await self._compare_with_alternatives(skill)
        
        return EffectivenessReport(
            skill_id=skill.id,
            total_uses=len(uses),
            success_rate=success_rate,
            avg_duration_seconds=avg_duration,
            failure_modes=failure_modes,
            user_feedback=feedback,
            alternatives=alternatives,
            recommendation=self._generate_recommendation(success_rate, failure_modes),
        )
    
    def _generate_recommendation(self, success_rate: float, failure_modes: list) -> str:
        """生成建议。"""
        
        if success_rate < 0.5:
            return 'consider_deprecation'
        
        if success_rate > 0.9 and failure_modes:
            return 'improve_to_address_failure_modes'
        
        if success_rate > 0.95:
            return 'promote_to_stable'
        
        return 'keep'
```

---

## 七、Skill 治理(Curator)

详见 [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md)。

### 7.1 自动 Curator 规则

```python
CURATOR_RULES = [
    {
        'name': 'archive_unused',
        'condition': lambda skill, stats: (
            stats.days_since_use > 90 and
            stats.total_uses < 5 and
            skill.provenance != 'user'
        ),
        'action': 'archive',
    },
    {
        'name': 'deprecate_high_failure',
        'condition': lambda skill, stats: (
            stats.total_uses > 10 and
            stats.failure_rate > 0.5 and
            skill.provenance != 'user'
        ),
        'action': 'deprecate',
    },
    {
        'name': 'promote_high_success',
        'condition': lambda skill, stats: (
            stats.total_uses > 50 and
            stats.failure_rate < 0.1 and
            skill.lifecycle == 'experimental'
        ),
        'action': 'promote',
    },
    {
        'name': 'merge_duplicates',
        'condition': lambda skill, skills: (
            self._find_duplicates(skill, skills)
        ),
        'action': 'merge',
    },
    {
        'name': 'split_if_too_large',
        'condition': lambda skill: len(skill.procedure) > 10,
        'action': 'split',
    },
]
```

---

## 八、Skill 反馈循环

```python
class SkillFeedbackCollector:
    """v7 Skill 反馈收集器。"""
    
    async def collect_after_use(
        self,
        skill: Skill,
        context: dict,
        result: SkillUseResult,
    ) -> None:
        """使用后收集反馈。"""
        
        feedback = SkillFeedback(
            skill_id=skill.id,
            timestamp=utcnow(),
            success=result.success,
            user_satisfaction=await self._infer_satisfaction(context, result),
            issues=await self._identify_issues(context, result),
        )
        
        await self.feedback_store.add(feedback)
        
        # 触发自动改进(若频繁失败)
        recent_failures = await self.feedback_store.recent_failures(skill.id, days=7)
        if len(recent_failures) > 5:
            await self._trigger_skill_review(skill)
```

---

## 九、案例研究

### 9.1 案例:Skill 提取 + 改进

```python
# 1. 多次成功 → 提取 skill
episodes = [
    Episode(success=True, summary='Fix auth bug', actions=[...]),
    Episode(success=True, summary='Fix auth bug again', actions=[...]),
    Episode(success=True, summary='Fix auth bug again', actions=[...]),
]

extracted_skill = await skill_extractor.extract_from_episodes(episodes)

# 2. A/B 测试
ab_test = await ab_tester.setup_ab_test(
    extracted_skill,
    existing_approach,
    traffic_split=(0.5, 0.5),
)

# 3. 收集结果
# 4. 分析:新 skill 显著更好 → promote
# 5. 自动提升
```

### 9.2 案例:Skill 反模式提取

```python
# Agent 多次错误处理日期
failed_episodes = [
    Episode(success=False, summary='Used strftime wrongly'),
    Episode(success=False, summary='Used strftime wrongly again'),
]

anti_pattern = await antipattern_extractor.extract_from_failure(failed_episodes[0])

# 创建反模式 skill
# Skill(name='avoid-strftime', description='AVOID: Using strftime for date formatting')
```

---

## 十、与其他组件集成

| 组件 | 集成 |
|------|------|
| Learning Loop | Skill 自动提取 |
| Curator | Skill 治理 |
| Vector Store | Skill 索引 |
| Effect Tracker | Skill 性能追踪 |

---

## 十一、反思

**反思 1**:Skill 爆炸
- 长期任务可能积累数百 skill
- Curator + 分层(按 domain)

**反思 2**:Skill 质量
- LLM 提取可能不准
- 反理性化 + Curator

**反思 3**:A/B 测试开销
- 每个 skill 都需要验证
- v7 用 traffic split 减少风险

**反思 4**:与 user skill 区分
- user skill 不可修改
- v7 严格隔离

---

> **下一篇**:[74_META_LEARNING.md](./74_META_LEARNING.md) — Meta Learning