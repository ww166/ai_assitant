# 17 · 意图理解(Intent Understanding)

> 解决"需求理解经常出现偏差"的源头问题。意图理解是 v7 在用户输入与需求图之间的桥梁。

---

## 一、意图理解的层次

### 1.1 三层模型

```python
class IntentLayer(str, Enum):
    """意图层次。"""
    
    SEMANTIC = 'semantic'         # 语义层:字面意思
    PRAGMATIC = 'pragmatic'       # 语用层:言外之意
    DIALOGIC = 'dialogic'         # 对话层:上下文关联
```

### 1.2 三层协作

```
User Input
    ↓
[Semantic Parser] → 字面意思、实体、动作
    ↓
[Pragmatic Analyzer] → 隐含意图、情感、立场
    ↓
[Dialogic Reasoner] → 对话历史关联、refers/resolves
    ↓
[Intent Graph] → 形式化意图表示
    ↓
[Requirement Engine] → 转化为 Requirement
```

---

## 二、Semantic Parser(语义解析)

### 2.1 任务

- 命名实体识别(NER)
- 意图分类(Intent Classification)
- 槽位填充(Slot Filling)
- 依赖解析(Dependency Parsing)

### 2.2 实施

```python
class SemanticParser:
    """v7 语义解析器。"""
    
    async def parse(self, text: str, context: dict) -> SemanticParse:
        """解析用户输入。"""
        
        prompt = SEMANTIC_PARSE_PROMPT.format(
            text=text,
            context=context,
            schema=SEMANTIC_SCHEMA,
        )
        
        response = await llm.generate(prompt, schema=SemanticParseSchema)
        
        return SemanticParse(
            text=text,
            intent=response.intent,                    # e.g., "create_file"
            confidence=response.confidence,
            entities=response.entities,                # {"filename": "test.py", "content": "..."}
            slots=response.slots,                      # {"language": "python"}
            action=response.action,                    # "create"
            target=response.target,                    # "test.py"
            parsed_at=utcnow(),
        )
```

### 2.3 意图分类

```python
class IntentType(str, Enum):
    """意图类型。"""
    
    # 操作类
    CREATE = 'create'              # 创建文件 / 资源
    READ = 'read'                  # 读取
    UPDATE = 'update'              # 更新
    DELETE = 'delete'              # 删除
    EXECUTE = 'execute'            # 执行
    
    # 信息类
    SEARCH = 'search'              # 搜索
    EXPLAIN = 'explain'            # 解释
    SUMMARIZE = 'summarize'        # 摘要
    COMPARE = 'compare'            # 比较
    
    # 决策类
    DECIDE = 'decide'              # 决策
    RECOMMEND = 'recommend'        # 推荐
    EVALUATE = 'evaluate'          # 评估
    
    # 元任务类
    CLARIFY = 'clarify'            # 澄清(询问)
    CONFIRM = 'confirm'            # 确认
    ABORT = 'abort'                # 中止
    RESUME = 'resume'              # 恢复
    
    # 多模态
    TRANSLATE = 'translate'        # 翻译
    TRANSFORM = 'transform'        # 转换
    
    # 元意图(用户对 AI 自身的)
    FEEDBACK = 'feedback'          # 反馈
    CORRECTION = 'correction'      # 修正
    META = 'meta'                  # 关于 AI 自身
```

---

## 三、Pragmatic Analyzer(语用分析)

### 3.1 任务

- 隐含意图(Implicit Intent)
- 情感(Sentiment)
- 立场(Stance)
- 言外之力(Speech Act)

### 3.2 Speech Act 分类(Austin 1962)

```python
class SpeechAct(str, Enum):
    """言语行为。"""
    
    ASSERTIVE = 'assertive'        # 陈述(可验证真假)
    DIRECTIVE = 'directive'        # 指令(试图让 AI 行动)
    COMMISSIVE = 'commissive'      # 承诺(AI 承诺未来行动)
    EXPRESSIVE = 'expressive'      # 表达(情感)
    DECLARATIVE = 'declarative'    # 宣告(改变现实)
```

### 3.3 隐含意图识别

```python
class PragmaticAnalyzer:
    """语用分析器。"""
    
    async def analyze(self, text: str, parse: SemanticParse) -> PragmaticAnalysis:
        """分析语用层。"""
        
        prompt = PRAGMATIC_ANALYSIS_PROMPT.format(
            text=text,
            parse=parse.model_dump(),
        )
        
        response = await llm.generate(prompt, schema=PragmaticAnalysisSchema)
        
        return PragmaticAnalysis(
            speech_act=response.speech_act,
            implicit_intent=response.implicit_intent,
            sentiment=response.sentiment,
            stance=response.stance,
            urgency=response.urgency,                # 0.0-1.0
            politeness=response.politeness,          # 0.0-1.0
            certainty=response.certainty,            # 0.0-1.0
            assumptions=response.assumptions,        # 隐含假设
        )
```

### 3.4 案例

```
Input: "能不能帮我看看这个文件?"
- Semantic: query file
- Pragmatic: 
  - speech_act: directive(委婉)
  - implicit_intent: "read and explain file"
  - politeness: 0.8
  - certainty: 0.7(用户用"能不能"表示不确定)
```

---

## 四、Dialogic Reasoner(对话推理)

### 4.1 任务

- 指代消解(Coreference Resolution)
- 省略恢复(Ellipsis Resolution)
- 上下文关联(Context Linking)
- 意图演化(Intent Evolution)

### 4.2 指代消解

```python
class DialogicReasoner:
    """对话推理器。"""
    
    async def resolve(
        self,
        current_input: str,
        current_parse: SemanticParse,
        conversation_history: list[Message],
        world_state: WorldState,
    ) -> ResolvedIntent:
        """解析当前输入的完整意图。"""
        
        # 1. 指代消解
        resolved = await self._resolve_coreference(
            current_input, conversation_history
        )
        
        # 2. 省略恢复
        expanded = await self._expand_ellipsis(
            resolved, conversation_history
        )
        
        # 3. 上下文关联
        contextualized = await self._link_context(
            expanded, world_state
        )
        
        return contextualized
    
    async def _resolve_coreference(
        self,
        text: str,
        history: list[Message],
    ) -> str:
        """指代消解。"""
        
        # 例:"改成 Python" → "把文件 main.rs 改成 Python"
        
        prompt = COREFERENCE_RESOLUTION_PROMPT.format(
            text=text,
            history=history,
        )
        
        resolved = await llm.generate(prompt, schema=CorefResolutionSchema)
        
        return resolved.resolved_text
```

### 4.3 省略恢复

```python
# 例:"然后呢?" → 需要从对话恢复
# 例:"也试试这个" → "也试试这个文件"
```

### 4.4 意图演化追踪

```python
class IntentEvolutionTracker:
    """意图演化追踪器。"""
    
    def __init__(self):
        self.history: list[IntentSnapshot] = []
    
    def record(self, intent: Intent) -> None:
        self.history.append(IntentSnapshot(
            intent=intent,
            timestamp=utcnow(),
        ))
    
    def detect_drift(self, current: Intent) -> IntentDrift | None:
        """检测意图漂移。"""
        if not self.history:
            return None
        
        previous = self.history[-1].intent
        
        # 比较
        if topics_diverge(previous, current, threshold=0.5):
            return IntentDrift(
                kind='topic_change',
                previous=previous,
                current=current,
            )
        
        if previous.intent_type == current.intent_type and \
           not same_target(previous, current):
            return IntentDrift(
                kind='target_change',
                previous=previous,
                current=current,
            )
        
        return None
```

---

## 五、意图图(Intent Graph)

### 5.1 设计

意图图 = 多轮对话中所有意图的结构化表示。

```python
class IntentNode(BaseModel):
    """意图图节点。"""
    
    id: IntentId
    text: str                                  # 原始输入
    parse: SemanticParse
    pragmatic: PragmaticAnalysis
    resolved: ResolvedIntent
    
    # 时间
    timestamp: datetime
    turn_number: int
    
    # 关系
    supersedes: IntentId | None                # 取代
    depends_on: list[IntentId]                  # 依赖
    refers_to: IntentId | None                  # 指代
    
    # 状态
    fulfilled: bool
    fulfilled_at: datetime | None

class IntentGraph(BaseModel):
    """意图图。"""
    
    nodes: dict[IntentId, IntentNode] = {}
    current_intent: IntentId | None = None
```

### 5.2 意图合并

```python
async def merge_intents(
    new_intent: IntentNode,
    existing: IntentGraph,
) -> IntentGraph:
    """合并新意图到图中。"""
    
    # 1. 检查是否取代现有
    drift = IntentEvolutionTracker().detect_drift(
        Intent.from_node(new_intent)
    )
    
    if drift and drift.kind == 'topic_change':
        # 新主题,独立意图
        existing.nodes[new_intent.id] = new_intent
    elif drift and drift.kind == 'target_change':
        # 同主题不同目标,链接
        new_intent.refers_to = existing.current_intent
        existing.nodes[new_intent.id] = new_intent
    
    # 2. 更新 current
    existing.current_intent = new_intent.id
    
    # 3. 检查漂移并触发 Constraint Propagation
    if drift:
        await propagate_constraints(
            ConstraintChange.from_drift(drift, new_intent)
        )
    
    return existing
```

---

## 六、意图 → 需求转化

### 6.1 转化规则

```python
async def intent_to_requirements(
    intent: IntentNode,
    existing_requirements: list[Requirement],
) -> list[Requirement]:
    """意图转化为需求。"""
    
    requirements = []
    
    # 1. 直接 action → functional requirement
    if intent.parse.intent in ACTION_INTENTS:
        requirements.append(Requirement(
            type=RequirementType.FUNCTIONAL,
            description=intent.parse.action_description,
            source=RequirementSource(
                kind='user_stated',
                speaker='user',
                quote=intent.text,
                confidence=1.0,
            ),
            formal=extract_formal_spec(intent.parse),
            pinned=True,
        ))
    
    # 2. 偏好 → preference requirement
    if intent.pragmatic.certainty > 0.7 and \
       intent.parse.slots:
        for slot_name, slot_value in intent.parse.slots.items():
            if is_preference(slot_name):
                requirements.append(Requirement(
                    type=RequirementType.PREFERENCE,
                    description=f"prefer {slot_value} for {slot_name}",
                    formal=PreferenceConstraint(
                        variable=slot_name,
                        preferred_value=slot_value,
                    ),
                    confidence=intent.pragmatic.certainty,
                ))
    
    # 3. 隐含假设 → constraint
    for assumption in intent.pragmatic.assumptions:
        requirements.append(Requirement(
            type=RequirementType.CONSTRAINT,
            description=f"implicit: {assumption}",
            source=RequirementSource(
                kind='inferred',
                speaker='agent',
                confidence=0.6,
            ),
            pinned=False,
        ))
    
    # 4. 与现有需求检查冲突
    for new_req in requirements:
        for existing in existing_requirements:
            if contradicts(new_req, existing):
                # 触发漂移检测
                await detect_drift(new_req, existing)
    
    return requirements
```

---

## 七、对话状态追踪(DST)

### 7.1 什么是 DST

对话状态追踪(Dialogue State Tracking)维护对话的"状态",即所有已知的槽位值。

### 7.2 v7 DST

```python
class DialogueStateTracker:
    """对话状态追踪器。"""
    
    def __init__(self):
        self.slots: dict[str, SlotValue] = {}
        self.user_goals: list[Goal] = []
        self.task_history: list[TaskResult] = []
    
    def update(self, intent: IntentNode, requirements: list[Requirement]) -> None:
        """更新状态。"""
        
        # 更新 slots
        for req in requirements:
            if req.formal and isinstance(req.formal, BooleanConstraint):
                self.slots[req.formal.variable] = SlotValue(
                    value=req.formal.value,
                    source=req.id,
                    confidence=req.confidence,
                )
        
        # 更新 user goals
        for req in requirements:
            if req.type == RequirementType.FUNCTIONAL:
                self.user_goals.append(Goal.from_requirement(req))
    
    def get_current_state(self) -> DialogueState:
        return DialogueState(
            slots=dict(self.slots),
            user_goals=list(self.user_goals),
            task_history=list(self.task_history),
        )
```

---

## 八、Grice 会话含义(Grice 1975)

### 8.1 四准则

| 准则 | 含义 |
|------|------|
| **数量**(Quantity) | 信息量适当(不多不少) |
| **质量**(Quality) | 真实,不说假话 |
| **关系**(Relation) | 相关 |
| **方式**(Manner) | 清晰,不模糊 |

### 8.2 v7 应用

```python
class GriceComplianceChecker:
    """Grice 准则检查器。"""
    
    def check_response(self, user_input: str, response: str) -> GriceReport:
        """检查 response 是否违反 Grice 准则。"""
        ...
    
    # 关键:检测"too much" 或 "too little"
    # 检测"off-topic"
    # 检测"ambiguous"
```

---

## 九、案例研究

### 9.1 案例:多轮对话

```
Turn 1:
User: "帮我写一个 HTTP 服务器"
Parse:
  - semantic: intent=CREATE, target=http_server, slots={language: ?}
  - pragmatic: certainty=0.6, politeness=0.5, speech_act=directive
Intent: create_http_server (uncertain)

Turn 2:
User: "用 Python"
Parse:
  - semantic: intent=UPDATE, target=language, value=python
  - pragmatic: certainty=1.0
Resolved: 把 HTTP 服务器用 Python 实现
Intent: create_http_server_python

Turn 3:
User: "支持 1000 并发"
Parse:
  - semantic: intent=ADD_CONSTRAINT, target=concurrency, value=1000
Intent: + concurrency requirement
Requirement: "support 1000 concurrent"

Turn 4:
User: "现在用 Go 重写"
Parse:
  - semantic: intent=CHANGE_LANGUAGE, from=python, to=go
Drift: language changed from python to go
Constraint Propagation: I-12 triggered
- constraint_python: superseded
- constraint_go: new
- All dependent requirements re-evaluate
```

### 9.2 案例:隐含意图

```
User: "这个文件好像有问题"
- Semantic: vague
- Pragmatic:
  - speech_act: assertive (observation)
  - implicit_intent: "help me diagnose and fix"
  - certainty: 0.5
- Resolved: "诊断并修复文件中的问题"
```

v7 处理:
1. 询问用户具体什么问题
2. 或:自动检查文件 + 报告问题

---

## 十、与 Claude Code / Codex 对比

| 维度 | Claude Code | Codex | v7 |
|------|-------------|-------|-----|
| 语义解析 | LLM 直觉 | LLM 直觉 | **3 层结构** |
| 语用分析 | 弱 | 弱 | **Speech Act + Sentiment** |
| 指代消解 | 有 | 有 | **+ 省略恢复 + 上下文关联** |
| 意图漂移检测 | 无 | 无 | **IntentEvolutionTracker** |
| 意图图 | 无 | 无 | **IntentGraph(可追溯)** |
| 隐含意图识别 | 弱 | 弱 | **Assumption Extraction** |

---

## 十一、反思

**反思 1**:LLM 解析的可靠性
- LLM 解析仍可能有错
- v7 用 confidence + 用户确认
- 关键意图二次确认

**反思 2**:对话状态爆炸
- 长对话状态可能极大
- v7 用 Compaction 压缩
- 关键状态保留到 Belief Store

**反思 3**:意图 vs 字面
- 用户字面和意图可能不同("说一套做一套")
- v7 用 Pragmatic 推断
- 但仍以字面为默认(尊重用户)

**反思 4**:跨 session 意图
- 用户跨 session 的意图如何关联?
- v7 用 user profile + global Belief
- 但不假设跨 session 连续(用户明示)

---

> **下一篇**:[20_KERNEL_ARCHITECTURE.md](./20_KERNEL_ARCHITECTURE.md) — 微内核架构 v7