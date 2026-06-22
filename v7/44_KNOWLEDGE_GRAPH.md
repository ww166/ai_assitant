# 44 · 知识图谱 v7(Knowledge Graph)

> v7 Knowledge Graph = 实体 + 关系 + Schema + Reasoning + 约束图集成。

---

## 一、Knowledge Graph 概览

### 1.1 定义

Knowledge Graph(KG)= 实体集合 + 实体间关系 + Schema。

```
实体(Entities): 节点
关系(Relations): 边
Schema: 实体类型 + 关系类型 + 约束
```

### 1.2 v7 KG 用途

- 存储世界模型(用户/项目/技术)
- 推理(从已知推出未知)
- 支持 Constraint Graph(I-12)
- 支持需求工程(实体 + 关系)

---

## 二、KG Schema

### 2.1 实体类型

```python
class EntityType(str, Enum):
    """v7 实体类型。"""
    
    PERSON = 'person'                # 用户 / 开发者
    PROJECT = 'project'              # 项目
    FILE = 'file'                    # 文件
    FUNCTION = 'function'            # 函数
    CLASS = 'class'                  # 类
    MODULE = 'module'                # 模块
    DEPENDENCY = 'dependency'        # 依赖
    API = 'api'                      # API
    DATABASE = 'database'            # 数据库
    SERVICE = 'service'              # 服务
    CONCEPT = 'concept'              # 抽象概念
    DOCUMENT = 'document'            # 文档
    TASK = 'task'                    # 任务
    GOAL = 'goal'                    # 目标
    SKILL = 'skill'                  # 技能
    BELIEF = 'belief'                # 信念
    CONSTRAINT = 'constraint'        # 约束
```

### 2.2 关系类型

```python
class RelationType(str, Enum):
    """v7 关系类型。"""
    
    # 项目结构
    HAS_FILE = 'has_file'
    HAS_MODULE = 'has_module'
    HAS_FUNCTION = 'has_function'
    IMPORTS = 'imports'
    DEPENDS_ON = 'depends_on'
    CALLS = 'calls'
    INHERITS_FROM = 'inherits_from'
    
    # 人员
    AUTHORED_BY = 'authored_by'
    MAINTAINED_BY = 'maintained_by'
    USED_BY = 'used_by'
    
    # 概念
    IS_A = 'is_a'                   # 分类
    PART_OF = 'part_of'
    SIMILAR_TO = 'similar_to'
    RELATED_TO = 'related_to'
    
    # 任务
    ASSIGNED_TO = 'assigned_to'
    PRODUCES = 'produces'
    CONSUMES = 'consumes'
    BLOCKS = 'blocks'
    
    # 信念 / 约束
    BELIEVED_BY = 'believed_by'
    CONSTRAINED_BY = 'constrained_by'
    PROPAGATES_TO = 'propagates_to'  # I-12
```

### 2.3 Schema 约束

```python
class KGSchema(BaseModel):
    """v7 KG Schema。"""
    
    # 实体类型
    entity_types: dict[EntityType, EntityTypeSpec]
    
    # 关系类型
    relation_types: dict[RelationType, RelationTypeSpec]
    
    # 关系约束
    relation_constraints: list[RelationConstraint]
    
    # 不变量
    invariants: list[KGInvariant]

class EntityTypeSpec(BaseModel):
    """实体类型规格。"""
    name: EntityType
    properties: dict[str, PropertySpec]
    required_properties: list[str]
    parent_type: EntityType | None            # 继承

class RelationTypeSpec(BaseModel):
    """关系类型规格。"""
    name: RelationType
    source_types: list[EntityType]            # 允许的源类型
    target_types: list[EntityType]            # 允许的目标类型
    properties: dict[str, PropertySpec]
    is_functional: bool                        # 多对一?
    is_transitive: bool                        # 传递性
```

---

## 三、实体与关系

### 3.1 Entity

```python
@dataclass
class Entity:
    """v7 实体。"""
    
    id: EntityId
    type: EntityType
    name: str
    properties: dict
    
    # 元数据
    created_at: datetime
    last_modified: datetime
    source: str                                # 来源(user / agent / external)
    confidence: float
    
    # 向量索引
    embedding_id: str | None
    
    # 关联
    aliases: list[str]                          # 别名
```

### 3.2 Relation

```python
@dataclass
class Relation:
    """v7 关系。"""
    
    id: RelationId
    type: RelationType
    
    source_entity_id: EntityId
    target_entity_id: EntityId
    
    properties: dict
    
    # 元数据
    created_at: datetime
    confidence: float
    
    # 推理支持
    inferred_from: list[RelationId]
```

---

## 四、KG Backend

### 4.1 Neo4j 实现

```python
class Neo4jKGStore:
    """v7 Neo4j KG 后端。"""
    
    def __init__(self, uri: str, user: str, password: str):
        from neo4j import GraphDatabase
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    async def add_entity(self, entity: Entity) -> None:
        with self.driver.session() as session:
            session.execute_write(
                self._create_entity,
                entity.id,
                entity.type.value,
                entity.name,
                json.dumps(entity.properties),
                entity.confidence,
            )
    
    async def add_relation(self, relation: Relation) -> None:
        with self.driver.session() as session:
            session.execute_write(
                self._create_relation,
                relation.id,
                relation.type.value,
                relation.source_entity_id,
                relation.target_entity_id,
                json.dumps(relation.properties),
            )
    
    async def query(self, cypher: str, params: dict) -> list[dict]:
        """Cypher 查询。"""
        with self.driver.session() as session:
            result = session.execute_read(
                lambda tx: [dict(record) for record in tx.run(cypher, params)]
            )
            return result
```

### 4.2 PostgreSQL 实现

```python
class PgKGStore:
    """v7 PostgreSQL KG 后端(轻量级)。"""
    
    async def setup_schema(self) -> None:
        await self.execute("""
            CREATE TABLE kg_entities (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                name TEXT NOT NULL,
                properties JSONB,
                embedding_id TEXT,
                created_at TIMESTAMP DEFAULT NOW(),
                last_modified TIMESTAMP DEFAULT NOW()
            );
            
            CREATE TABLE kg_relations (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                source_id TEXT NOT NULL REFERENCES kg_entities(id),
                target_id TEXT NOT NULL REFERENCES kg_entities(id),
                properties JSONB,
                created_at TIMESTAMP DEFAULT NOW(),
                UNIQUE (source_id, target_id, type)
            );
            
            CREATE INDEX idx_kg_entities_type ON kg_entities(type);
            CREATE INDEX idx_kg_relations_type ON kg_relations(type);
            CREATE INDEX idx_kg_relations_source ON kg_relations(source_id);
            CREATE INDEX idx_kg_relations_target ON kg_relations(target_id);
        """)
```

---

## 五、KG 推理

### 5.1 传递闭包

```python
class KGReasoner:
    """v7 KG 推理引擎。"""
    
    async def transitive_closure(
        self,
        entity_id: EntityId,
        relation_type: RelationType,
        max_depth: int = 5,
    ) -> list[Entity]:
        """计算传递闭包。"""
        
        cypher = """
        MATCH path = (e:Entity {id: $entity_id})-[r:REL_TYPE*1..5]->(target:Entity)
        RETURN DISTINCT target, length(path) AS distance
        ORDER BY distance
        """
        
        results = await self.store.query(cypher, {
            'entity_id': entity_id,
            'REL_TYPE': relation_type.value,
        })
        
        return [Entity(**r['target']) for r in results]
    
    async def infer_relations(self) -> list[Relation]:
        """推理新关系。"""
        
        inferred = []
        
        # IS_A 传递:A IS_A B, B IS_A C ⇒ A IS_A C
        cypher = """
        MATCH (a:Entity)-[:IS_A]->(b:Entity)-[:IS_A]->(c:Entity)
        WHERE NOT EXISTS (a)-[:IS_A]->(c)
        RETURN a, c
        """
        
        results = await self.store.query(cypher)
        
        for r in results:
            inferred.append(Relation(
                id=RelationId(ulid()),
                type=RelationType.IS_A,
                source_entity_id=r['a']['id'],
                target_entity_id=r['c']['id'],
                confidence=0.8,
                inferred_from=[],
            ))
        
        return inferred
```

### 5.2 Schema 验证

```python
async def validate_schema(self) -> list[SchemaViolation]:
    """v7 KG Schema 验证。"""
    
    violations = []
    
    # 1. 检查关系类型符合约束
    cypher = """
    MATCH (s:Entity)-[r:RELATION]->(t:Entity)
    WHERE NOT (s.type IN $source_types AND t.type IN $target_types)
    RETURN s, r, t
    """
    
    # ... 实际检查
    
    # 2. 检查必要属性
    # 3. 检查不变量
    
    return violations
```

---

## 六、KG 自动构建

### 6.1 从代码库构建

```python
class CodeKGBuilder:
    """v7 从代码构建 KG。"""
    
    async def build_from_repository(self, repo_path: str) -> None:
        """从代码仓库构建 KG。"""
        
        # 1. 扫描文件
        files = scan_python_files(repo_path)
        
        for file in files:
            await self._process_file(file)
    
    async def _process_file(self, file_path: str) -> None:
        """处理单个文件。"""
        
        # 1. 创建 File entity
        file_entity = Entity(
            id=EntityId(f'file:{file_path}'),
            type=EntityType.FILE,
            name=os.path.basename(file_path),
            properties={'path': file_path, 'language': 'python'},
        )
        await self.store.add_entity(file_entity)
        
        # 2. 解析 AST
        ast_tree = parse_python(file_path)
        
        # 3. 提取函数 / 类
        for func in extract_functions(ast_tree):
            func_entity = Entity(
                id=EntityId(f'func:{file_path}::{func.name}'),
                type=EntityType.FUNCTION,
                name=func.name,
                properties={'signature': str(func.signature)},
            )
            await self.store.add_entity(func_entity)
            
            # 关系: file HAS_FUNCTION func
            await self.store.add_relation(Relation(
                type=RelationType.HAS_FUNCTION,
                source_entity_id=file_entity.id,
                target_entity_id=func_entity.id,
            ))
```

### 6.2 从对话构建

```python
class ConversationKGBuilder:
    """v7 从对话提取 KG。"""
    
    async def extract_from_message(self, message: Message) -> None:
        """从消息提取实体和关系。"""
        
        prompt = KG_EXTRACTION_PROMPT.format(text=message.content)
        response = await llm.generate(prompt, schema=KGExtractionSchema)
        
        # 提取实体
        for entity_data in response.entities:
            entity = Entity(**entity_data)
            await self.store.add_entity(entity)
        
        # 提取关系
        for relation_data in response.relations:
            relation = Relation(**relation_data)
            await self.store.add_relation(relation)
```

---

## 七、KG + Constraint Graph 集成

```python
class KGConstraintLinker:
    """v7 KG ↔ Constraint Graph 集成。"""
    
    async def link_constraint_to_entities(
        self,
        constraint: Constraint,
    ) -> None:
        """Constraint 关联到 KG 实体。"""
        
        # 1. 提取 constraint 引用的实体
        mentioned = await self._extract_entity_mentions(constraint.description)
        
        for entity_id in mentioned:
            await self.store.add_relation(Relation(
                id=RelationId(ulid()),
                type=RelationType.CONSTRAINED_BY,
                source_entity_id=entity_id,
                target_entity_id=f'constraint:{constraint.id}',
                properties={'constraint_id': constraint.id},
            ))
    
    async def on_entity_change(
        self,
        entity_id: EntityId,
        change_kind: str,
    ) -> None:
        """实体变化 → 影响相关 constraints。"""
        
        # 找约束此实体的 constraints
        constraints = await self.find_constraints_for_entity(entity_id)
        
        # 重评
        for constraint in constraints:
            await propagate_constraints(
                BeliefChange(
                    source=f'entity:{entity_id}',
                    new_value=change_kind,
                ),
            )
```

---

## 八、KG 查询

### 8.1 常用查询

```python
class KGQueryBuilder:
    """v7 KG 查询构造器。"""
    
    async def find_files_in_module(
        self,
        module: str,
    ) -> list[Entity]:
        """找模块下所有文件。"""
        cypher = """
        MATCH (m:Module {name: $module})-[:HAS_FILE]->(f:File)
        RETURN f
        """
        results = await self.store.query(cypher, {'module': module})
        return [Entity(**r['f']) for r in results]
    
    async def find_callers(
        self,
        function_name: str,
    ) -> list[Entity]:
        """找调用某函数的所有实体。"""
        cypher = """
        MATCH (caller)-[:CALLS]->(f:Function {name: $name})
        RETURN caller
        """
        results = await self.store.query(cypher, {'name': function_name})
        return [Entity(**r['caller']) for r in results]
    
    async def dependency_graph(
        self,
        module: str,
        depth: int = 3,
    ) -> dict:
        """依赖图。"""
        cypher = f"""
        MATCH path = (m:Module {{name: $name}})-[:DEPENDS_ON*1..{depth}]->(dep:Module)
        RETURN path
        """
        ...
```

---

## 九、KG 可视化

```python
class KGVisualizer:
    """v7 KG 可视化(输出 Mermaid / D3)。"""
    
    async def to_mermaid(self, subgraph_query: str | None = None) -> str:
        """输出 Mermaid 图。"""
        
        cypher = subgraph_query or "MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 100"
        results = await self.store.query(cypher)
        
        lines = ["graph LR"]
        for r in results:
            n, m = r['n'], r['m']
            lines.append(f'    {n["id"][:8]}["{n["name"]}"]')
            lines.append(f'    {m["id"][:8]}["{m["name"]}"]')
            lines.append(f'    {n["id"][:8]} -->|{r["r"]["type"]}| {m["id"][:8]}')
        
        return "\n".join(lines)
```

---

## 十、KG 维护

### 10.1 Curator

```python
class KGCurator:
    """v7 KG 治理。"""
    
    async def review(self) -> list[CuratorAction]:
        """定期审查。"""
        
        actions = []
        
        # 1. 合并重复实体
        duplicates = await self.find_duplicates()
        for cluster in duplicates:
            actions.append(CuratorAction(
                action='merge',
                target=[e.id for e in cluster],
            ))
        
        # 2. 移除低 confidence
        low_conf = await self.find_low_confidence(threshold=0.3)
        for e in low_conf:
            actions.append(CuratorAction(
                action='archive',
                target=[e.id],
            ))
        
        # 3. 验证 schema
        violations = await self.validate_schema()
        for v in violations:
            actions.append(CuratorAction(
                action='fix',
                target=[v.entity_id],
                fix=v.suggested_fix,
            ))
        
        return actions
```

---

## 十一、案例研究

### 11.1 案例:代码知识图谱

```
构建结果:
- Project(1) → Module(50) → File(500) → Function(5000)
- 关系: HAS_FILE(500), HAS_FUNCTION(5000), CALLS(8000), IMPORTS(2000)

用途:
- 找"auth 相关的所有文件" → query graph
- 找"被 test_login 调用的所有函数" → query graph
- 重构影响分析 → graph traversal
```

### 11.2 案例:约束传播

```
约束: "All auth functions must have unit tests"

执行:
1. Constraint Graph 创建约束 c_001
2. KG 查询:所有 auth functions
3. 每个 function → 关联到 c_001(CONSTRAINED_BY)
4. 后续:如果某个 auth function 添加,自动检查是否有 test
```

---

## 十二、反思

**反思 1**:KG 复杂度
- 构建 + 维护成本高
- v7 用 curator 治理

**反思 2**:Schema 演化
- 实体类型可能变化
- v7 支持 schema 版本

**反思 3**:与向量检索
- KG 结构化 vs 向量语义
- v7 hybrid

**反思 4**:与 Constraint Graph
- KG 是事实,Constraint 是规则
- v7 集成两者

---

> **下一篇**:[50_TOOL_SYSTEM.md](./50_TOOL_SYSTEM.md) — Tool 系统