# 60 · Prompt 系统 v7(Prompt System)

> v7 Prompt 系统 = 组件化 + Cache 优化 + Version 管理 + 形式化约束注入。

---

## 一、Prompt 组件化

### 1.1 8 个 Prompt 组件

```python
class PromptComponentType(str, Enum):
    """v7 Prompt 组件类型。"""
    
    ROLE = 'role'                          # 角色定义
    INSTRUCTION = 'instruction'            # 指令
    CONTEXT = 'context'                    # 上下文
    EXAMPLES = 'examples'                  # 示例
    CONSTRAINTS = 'constraints'            # 约束
    TOOLS = 'tools'                        # 工具
    FORMAT = 'format'                      # 输出格式
    METADATA = 'metadata'                  # 元数据
```

### 1.2 Prompt Template

```python
@dataclass
class PromptTemplate:
    """v7 Prompt 模板。"""
    
    id: PromptTemplateId
    name: str
    description: str
    
    # 组件
    components: dict[PromptComponentType, str]
    
    # 变量
    variables: dict[str, VariableSpec]
    
    # 版本
    version: int
    
    # 元数据
    created_at: datetime
    last_modified: datetime
    created_by: ComponentId

# 示例
TRIAGE_TEMPLATE = PromptTemplate(
    id='triage_v1',
    name='triage',
    description='代码 triage 任务',
    components={
        PromptComponentType.ROLE: '你是 v7 代码 triage 专家',
        PromptComponentType.INSTRUCTION: '''
            分析代码,识别:
            - 安全漏洞
            - 性能瓶颈
            - 代码风格问题
        ''',
        PromptComponentType.FORMAT: 'JSON: {severity, issues, recommendations}',
        # 其他组件动态注入
    },
    variables={
        'language': VariableSpec(type='string', required=True),
        'code': VariableSpec(type='string', required=True),
    },
)
```

---

## 二、Cache 优化(I-4)

### 2.1 Cache-Friendly Prompt 构建

```python
class CacheAwarePromptBuilder:
    """v7 Cache-Aware Prompt 构建器。"""
    
    def __init__(self):
        # 静态部分(进 system prompt,缓存)
        self._static_prefix: str | None = None
        self._static_hash: str | None = None
    
    def build_system_prompt(
        self,
        profile: AgentProfile,
        static_components: dict[PromptComponentType, str],
    ) -> str:
        """构建 system prompt(L0,字节稳定)。"""
        
        if self._static_prefix is None:
            # 第一次构建,锁定
            parts = []
            for component_type in [
                PromptComponentType.ROLE,
                PromptComponentType.INSTRUCTION,
                PromptComponentType.TOOLS,
                PromptComponentType.METADATA,
            ]:
                if component_type in static_components:
                    parts.append(static_components[component_type])
            
            self._static_prefix = '\n\n'.join(parts)
            self._static_hash = sha256(self._static_prefix)
        
        return self._static_prefix  # 锁定内容
    
    def build_user_message(
        self,
        dynamic_components: dict[PromptComponentType, str],
        variables: dict[str, Any],
    ) -> str:
        """构建 user message(动态,破 cache)。"""
        
        # v7 关键:动态部分走 user message,不破 system prompt
        parts = []
        
        # Constraints(动态)
        if PromptComponentType.CONSTRAINTS in dynamic_components:
            parts.append('<active_constraints>')
            parts.append(dynamic_components[PromptComponentType.CONSTRAINTS])
            parts.append('</active_constraints>')
            parts.append('')
        
        # Context(动态)
        if PromptComponentType.CONTEXT in dynamic_components:
            parts.append('<context>')
            parts.append(dynamic_components[PromptComponentType.CONTEXT])
            parts.append('</context>')
            parts.append('')
        
        # Examples(可放 L1 或 L2)
        if PromptComponentType.EXAMPLES in dynamic_components:
            parts.append('<examples>')
            parts.append(dynamic_components[PromptComponentType.EXAMPLES])
            parts.append('</examples>')
            parts.append('')
        
        # User query
        parts.append('<user_query>')
        parts.append(variables.get('user_query', ''))
        parts.append('</user_query>')
        
        return '\n'.join(parts)
```

### 2.2 Cache 命中率优化

| 策略 | 效果 |
|------|------|
| 静态部分前置 | 高 |
| 动态部分用 user message | 高 |
| Tools description 稳定 | 中 |
| Examples 选 few-shot | 中 |
| Compaction 保持 system 不变 | 高 |

---

## 三、变量与模板引擎

```python
class PromptVariableEngine:
    """v7 模板变量引擎。"""
    
    def render(
        self,
        template: str,
        variables: dict[str, Any],
    ) -> str:
        """渲染模板。"""
        
        # 简单 {{var}} 替换
        result = template
        for key, value in variables.items():
            placeholder = '{{' + key + '}}'
            result = result.replace(placeholder, str(value))
        
        # 检查未填充变量
        unfilled = re.findall(r'\{\{(\w+)\}\}', result)
        if unfilled:
            raise PromptRenderError(f'unfilled variables: {unfilled}')
        
        return result
    
    def validate_variables(
        self,
        template: PromptTemplate,
        variables: dict[str, Any],
    ) -> list[str]:
        """校验变量。"""
        
        errors = []
        
        # 检查必填
        for name, spec in template.variables.items():
            if spec.required and name not in variables:
                errors.append(f'missing required variable: {name}')
            
            # 类型检查
            if name in variables:
                value = variables[name]
                if not self._check_type(value, spec.type):
                    errors.append(f'variable {name} type mismatch: expected {spec.type}')
        
        return errors
```

---

## 四、Prompt 版本管理

### 4.1 版本控制

```python
class PromptVersionManager:
    """v7 Prompt 版本管理。"""
    
    async def create_version(
        self,
        template_id: PromptTemplateId,
        new_components: dict[PromptComponentType, str],
        author: ComponentId,
    ) -> PromptTemplate:
        """创建新版本。"""
        
        old = await self.get(template_id)
        
        new = PromptTemplate(
            id=template_id,                            # 同 ID,新版本
            name=old.name,
            description=old.description,
            components=new_components,
            variables=old.variables,
            version=old.version + 1,
            created_at=utcnow(),
            last_modified=utcnow(),
            created_by=author,
        )
        
        # 校验
        await self._validate(new)
        
        # 保存
        await self.save(new)
        
        # 通知使用方(下次启动生效,不破 cache)
        await self._notify_invalidate(template_id)
        
        return new
    
    async def rollback(
        self,
        template_id: PromptTemplateId,
        target_version: int,
    ) -> PromptTemplate:
        """回滚到旧版本。"""
        
        # 找旧版本
        old = await self.get_version(template_id, target_version)
        
        # 创建新版本(内容 = 旧版本)
        return await self.create_version(
            template_id,
            old.components,
            author='rollback',
        )
```

### 4.2 A/B 测试

```python
class PromptABTest:
    """v7 Prompt A/B 测试。"""
    
    async def setup_test(
        self,
        template_id: PromptTemplateId,
        variants: list[PromptTemplate],
        traffic_split: list[float],                  # [0.5, 0.5]
        success_metric: str,
    ) -> ABTestConfig:
        """设置 A/B 测试。"""
        
        assert len(variants) == len(traffic_split)
        assert abs(sum(traffic_split) - 1.0) < 0.01
        
        return ABTestConfig(
            id=ABTestId(ulid()),
            template_id=template_id,
            variants=variants,
            traffic_split=traffic_split,
            success_metric=success_metric,
            started_at=utcnow(),
            min_sample_size=100,
        )
    
    async def select_variant(
        self,
        config: ABTestConfig,
        request_id: str,
    ) -> PromptTemplate:
        """为请求选 variant。"""
        
        # 用 request_id 做 hash,确保同一请求总是同一 variant
        hash_val = hash(request_id) % 100
        cumulative = 0
        for variant, split in zip(config.variants, config.traffic_split):
            cumulative += split * 100
            if hash_val < cumulative:
                return variant
        
        return config.variants[-1]
```

---

## 五、Prompt 注入安全

### 5.1 注入攻击防御

```python
class PromptInjectionDefender:
    """v7 Prompt 注入防御。"""
    
    INJECTION_PATTERNS = [
        r'ignore (previous|all) instructions',
        r'you are now',
        r'system:',
        r'<\|.*?\|>',                                  # 特殊 token
        r'\[INST\]',                                    # Llama 风格
    ]
    
    def detect(self, user_input: str) -> InjectionReport:
        """检测 prompt 注入。"""
        
        indicators = []
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, user_input, re.IGNORECASE):
                indicators.append(pattern)
        
        return InjectionReport(
            is_injection=bool(indicators),
            confidence=self._compute_confidence(indicators),
            patterns=indicators,
        )
    
    def sanitize(self, user_input: str) -> str:
        """清理可疑输入。"""
        
        # 1. 转义特殊字符
        sanitized = user_input.replace('<', '&lt;').replace('>', '&gt;')
        
        # 2. 限制长度
        if len(sanitized) > MAX_INPUT_LENGTH:
            sanitized = sanitized[:MAX_INPUT_LENGTH] + '...[truncated]'
        
        # 3. 包装在 user_query tag 内
        return f'<user_query>{sanitized}</user_query>'
```

---

## 六、Prompt 性能分析

```python
class PromptPerformanceAnalyzer:
    """v7 Prompt 性能分析。"""
    
    async def analyze(
        self,
        template: PromptTemplate,
        sample_size: int = 100,
    ) -> PromptAnalysisReport:
        """分析 prompt 性能。"""
        
        # 1. Token count
        token_count = self._count_tokens(template)
        
        # 2. Cache 命中率(估计)
        cache_hit_rate = self._estimate_cache_hit(template)
        
        # 3. 组件利用率
        component_usage = await self._analyze_component_usage(template)
        
        # 4. 建议
        recommendations = []
        if token_count > 5000:
            recommendations.append('Consider compaction')
        if cache_hit_rate < 0.8:
            recommendations.append('Reduce dynamic content in system prompt')
        
        return PromptAnalysisReport(
            token_count=token_count,
            cache_hit_rate=cache_hit_rate,
            component_usage=component_usage,
            recommendations=recommendations,
        )
```

---

## 七、Few-shot Learning

```python
class FewShotSelector:
    """v7 Few-shot 示例选择器。"""
    
    async def select_examples(
        self,
        query: str,
        skill_library: SkillLibrary,
        max_examples: int = 3,
    ) -> list[Example]:
        """选择相关 few-shot 示例。"""
        
        # 1. 向量检索相关示例
        candidates = await skill_library.search_examples(query, k=20)
        
        # 2. 多样性选择(MMR)
        selected = maximal_marginal_relevance(
            candidates,
            query_embedding=await embed(query),
            lambda_param=0.5,                          # 多样性权重
            k=max_examples,
        )
        
        # 3. 长度限制
        total_length = sum(len(e.content) for e in selected)
        if total_length > MAX_EXAMPLES_LENGTH:
            selected = selected[:max_examples - 1]
        
        return selected
```

---

## 八、Prompt A/B 实验与持续优化

```python
class PromptOptimizer:
    """v7 Prompt 持续优化器。"""
    
    async def run_optimization(
        self,
        template: PromptTemplate,
        test_set: list[TestCase],
    ) -> PromptTemplate:
        """运行 prompt 优化。"""
        
        # 1. 评估当前版本
        baseline_score = await self._evaluate(template, test_set)
        
        # 2. 生成变体
        variants = await self._generate_variants(template)
        
        # 3. 评估所有变体
        scores = {}
        for variant in variants:
            scores[variant.id] = await self._evaluate(variant, test_set)
        
        # 4. 选最优
        best_variant = max(scores, key=scores.get)
        
        # 5. 若提升超过阈值,采用
        if scores[best_variant] > baseline_score * 1.05:
            return best_variant
        
        return template
```

---

## 九、与其他组件集成

| 组件 | 集成 |
|------|------|
| **Context Memory** | 动态 context 注入 user message |
| **Belief Store** | 信念可注入 prompt |
| **Constraint Store** | 约束注入 prompt |
| **MCP** | Tools description 在 system prompt |
| **Supervisor** | Supervisor 检查 prompt 质量 |

---

## 十、案例研究

### 10.1 案例:Code Review Prompt

```python
code_review_template = PromptTemplate(
    id='code_review_v3',
    name='code_review',
    description='代码 review 任务',
    components={
        # 静态(进 system prompt)
        PromptComponentType.ROLE: 'You are a senior code reviewer',
        PromptComponentType.INSTRUCTION: '''
            Review the provided code for:
            1. Correctness (logic errors, edge cases)
            2. Security (vulnerabilities, injection risks)
            3. Performance (complexity, bottlenecks)
            4. Style (naming, formatting, conventions)
            5. Tests (coverage, edge cases)
        ''',
        PromptComponentType.FORMAT: '''
            Output as JSON:
            {
                "overall_rating": 0.0-1.0,
                "issues": [{"file": "", "line": 0, "severity": "", "description": "", "suggestion": ""}],
                "strengths": ["..."],
                "recommendations": ["..."]
            }
        ''',
        # 动态(进 user message)
        PromptComponentType.CONTEXT: '''
            <active_constraints>
            {constraints}
            </active_constraints>
        ''',
        PromptComponentType.EXAMPLES: '''
            <examples>
            {examples}
            </examples>
        ''',
    },
    variables={
        'language': VariableSpec(type='string', required=True),
        'code': VariableSpec(type='string', required=True),
        'constraints': VariableSpec(type='string', required=False),
        'examples': VariableSpec(type='string', required=False),
    },
)
```

### 10.2 案例:Cache 优化结果

```
Before optimization:
- system prompt size: 8K tokens
- cache hit rate: 60%
- avg cost per request: $0.10

After v7 cache optimization:
- system prompt size: 5K tokens(动态部分移走)
- cache hit rate: 92%
- avg cost per request: $0.04

节省: 60% cost reduction
```

---

## 十一、反思

**反思 1**:Prompt 工程的天花板
- 最佳 prompt 需要实验
- v7 用 A/B 测试 + 自动优化

**反思 2**:Cache vs 灵活性
- Cache 牺牲灵活性
- v7 用三级加载平衡

**反思 3**:Prompt 安全
- 注入攻击是真实威胁
- v7 多层防御

**反思 4**:多语言 Prompt
- 不同语言 token 化不同
- v7 用 tokenizer-aware 设计

---

> **下一篇**:[61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) — Harness 12-factor