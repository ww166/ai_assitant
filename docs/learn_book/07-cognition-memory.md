# 07 · 认知与记忆

> 路径:`packages/v7-cognition/src/v7_cognition/`
> 7 个子模块:memory / context / constraint / belief / intent / knowledge / learning

---

## 6 层记忆 (L0 ~ L5)

`memory/` 目录下每层一个文件,统一接口 `MemoryLayer`:

```python
class MemoryLayer(Protocol):
    async def get(self, key: str) -> Any | None: ...
    async def put(self, key: str, value: Any, ttl: int | None = None) -> None: ...
    async def query(self, expr: str, limit: int = 10) -> list[Any]: ...
    async def decay(self) -> None: ...
    async def archive(self, before: datetime) -> int: ...
```

| 层 | 后端 | TTL 默认 | 用途 |
|---|---|---|---|
| **L0 Conversation** | Redis | 1h | 当前对话的滚动窗口,带 token 上限截断 |
| **L1 Session** | SQLite | 24h | 一个 Goal 内的 Plan/Step 状态 |
| **L2 Project** | Postgres | 30d | 一个项目所有 Goal 的索引 |
| **L3 Individual** | pgvector | 永久 | 单个用户的长期记忆,embedding 索引 |
| **L4 Company** | Qdrant | 永久 | 跨用户共享,按 team/role 分区 |
| **L5 Domain** | 静态文件 + KG | 永久 | 行业知识,人工 curation |

每层都有 `Extractor`(从下层抽取 → 上层)、`Decay`(过期清理)、`Archiver`(压缩到冷存储)三个后处理。

## Context Window 管理

`context/` 处理 LLM 上下文窗口溢出:

- `Compressor` —— 用 cheap model 把旧 message 压成 1-2 句话
- `SlidingWindow` —— 保留 system + 最近 N 轮
- `ImportanceScorer` —— 跟 Belief Store 联动,保留 confidence 高的 Observation
- `TokenCounter` —— 用 LiteLLM 的 `cost_per_token` 算精确 token 数

**经验值**:Claude Sonnet 4.6 200k context,L0/L1 全装满大概 5k token,留 95% 给 LLM 真干活。

## Constraint Graph + I-12

`constraint/` 实现 5 种边关系:

| 边 | 含义 | 例 |
|---|---|---|
| `depends_on` | A 依赖 B | "退款" depends_on "订单已支付" |
| `implies` | A 蕴含 B | "VIP" implies "免运费" |
| `conflicts_with` | A 与 B 互斥 | "试用版" conflicts_with "付费功能" |
| `refines` | A 是 B 的细化 | "30 天无理由" refines "可退款" |
| `supersedes` | A 取代 B | "新退款政策 v2" supersedes "v1" |

`DriftDetector` 用 T-2 算法检测 Observation 是否让现有 Constraint 失效,`ConstraintPropagator` 在每个 KernelLoop 周期末重算整张图。

**Invariant I-12** 保证:新 Observation 进来时,所有相关的 Constraint 必须被重新求值。

## Bayesian Belief Store

`belief/`:

```python
@dataclass
class Belief:
    claim: str
    confidence: float  # 永远 ∈ [0.001, 0.999],由 store clamp
    evidence: list[Evidence]
```

`update(belief, new_evidence)` 用贝叶斯公式更新;`detect_contradiction(belief_a, belief_b)` 检测两个 claim 是否互斥。

**属性测试** `tests/formal/test_T4_belief.py`:随机生成 10000 次 update,断言 confidence 永远 ∈ [0.001, 0.999]。

## Intent Recognition

`intent/`:把自然语言 Goal 解析成结构化 Intent,带槽位抽取(slot filling)。

## Knowledge Graph

`knowledge/` 是 Neo4j / NetworkX 的双后端 adapter:

- 节点类型:Entity / Concept / Skill / Constraint
- 边类型:同 Constraint Graph 的 5 种 + `relates_to`(语义相似)
- Cypher 查询模板放在 `queries/`

## Learning(自我进化)

`learning/` 是 v7 的"反思层",3 个组件:

### Reflection Engine

每个 Goal 完成后跑一次,生成 `Reflection {what_worked, what_failed, suggestion}`。

### Devil's Advocate

**反理性化保护**:在 Planner 之前注入一个"挑刺 Agent",专门找 Plan 的弱点,比如:

- 这个 Plan 是否依赖了一个未经验证的假设?
- 如果中间某步超时,有没有 fallback?
- 这个 Plan 是否会让 cost 接近 budget 上限?

### Skill Curator

3 个职责:
- **Max merge** —— 多个相似 Skill 合成一个 canonical 版本
- **EMA 演化** —— 技能成功率用指数移动平均更新
- **Garbage collect** —— 30 天没用的 Skill 进入 cold storage

## 4 类学习信号

`learning/signals.py`:

| Signal | 触发 | 用途 |
|---|---|---|
| `effective` | Goal 成功 | 强化路径权重 |
| `novel` | 触发了新 Strategy | 加入 Skill 候选 |
| `harmful` | 触发了 Safety Violation | 加入 Blocklist |
| `insight` | Devil's Advocate 抓到弱点 | 改进 Plan 模板 |

## 实战:加一个新的认知能力

例:加"成本敏感度"维度到 Belief Store。

1. `belief/store.py` 加 `cost_sensitivity: float ∈ [0, 1]`
2. `learning/curator.py` 在每轮 Goal 完成后更新这个字段
3. `constraint/graph.py` 新增 `cost_too_high` 边
4. `tests/formal/test_T5_cost_belief.py` 加属性测试
5. `v7/35_COGNITION.md` 更新设计文档

## 经验法则

- **不要在 L0/L1 存超过 1MB 的对象**,会拖慢 Redis。大的塞 L2+。
- **Belief Store 不要超过 10k 条/项目**,多了用 L3 拆分。
- **Constraint Graph 的节点数** 经验上限 5k,超过就 partition。
- **Learning 信号** 是异步的,不要在 KernelLoop 同步路径里等结果。
