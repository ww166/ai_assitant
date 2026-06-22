# 43 · 向量存储 v7(Vector Store)

> v7 向量存储 = Embedding + 检索 + Hybrid Search + Reranking。

---

## 一、Vector Store 架构

```
┌────────────────────────────────────────────────┐
│            v7 Vector Store                       │
│                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌────────┐ │
│  │  Embedder    │  │   Index      │  │ Rerank │ │
│  │  (LLM/Voyage)│  │ (HNSW/IVF)  │  │ (LLM)  │ │
│  └──────────────┘  └──────────────┘  └────────┘ │
│                                                  │
│  ┌────────────────────────────────────────┐     │
│  │  Backend(Qdrant / pgvector / etc.)    │     │
│  └────────────────────────────────────────┘     │
└────────────────────────────────────────────────┘
```

---

## 二、Embedding 模型

### 2.1 v7 支持的 Embedder

```python
class Embedder(Protocol):
    """v7 Embedder 接口。"""
    
    async def embed(self, text: str) -> list[float]: ...
    async def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
    @property
    def dimension(self) -> int: ...

class OpenAIEmbedder(Embedder):
    """OpenAI text-embedding-3。"""
    model = 'text-embedding-3-large'
    dimension = 3072

class VoyageEmbedder(Embedder):
    """Voyage AI。"""
    model = 'voyage-large-2'
    dimension = 1024

class CohereEmbedder(Embedder):
    """Cohere embed-v3。"""
    model = 'embed-english-v3.0'
    dimension = 1024

class BGEEmbedder:
    """BGE(中文友好)。"""
    model = 'BAAI/bge-large-en-v1.5'
    dimension = 1024
```

### 2.2 Embedder 选择

| 场景 | 推荐 | 理由 |
|------|------|------|
| 通用英文 | OpenAI / Voyage | 高质量 |
| 多语言 | Cohere / Voyage | 多语言支持 |
| 中文 | BGE / M3E | 中文优化 |
| 垂直领域 | 自训练 | 专用 |
| 实时 | Voyage | 速度 |

---

## 三、Vector Store Backend

### 3.1 Backend Adapter

```python
class VectorStore(Protocol):
    """v7 Vector Store 接口。"""
    
    async def add(self, id: str, embedding: list[float], metadata: dict) -> None: ...
    async def search(self, query_embedding: list[float], k: int = 10, filter: dict | None = None) -> list[VectorHit]: ...
    async def delete(self, id: str) -> None: ...
    async def update(self, id: str, embedding: list[float], metadata: dict) -> None: ...
    async def count(self) -> int: ...

class QdrantStore(VectorStore):
    """Qdrant 后端(推荐)。"""
    
    def __init__(self, url: str, collection: str):
        from qdrant_client import QdrantClient
        self.client = QdrantClient(url=url)
        self.collection = collection
    
    async def add(self, id, embedding, metadata):
        self.client.upsert(
            collection_name=self.collection,
            points=[PointStruct(id=id, vector=embedding, payload=metadata)],
        )
    
    async def search(self, query_embedding, k=10, filter=None):
        hits = self.client.search(
            collection_name=self.collection,
            query_vector=query_embedding,
            limit=k,
            query_filter=filter,
        )
        return [VectorHit(id=h.id, score=h.score, metadata=h.payload) for h in hits]

class PgVectorStore(VectorStore):
    """PostgreSQL pgvector 后端。"""
    
    async def add(self, id, embedding, metadata):
        await self.execute(
            "INSERT INTO vectors (id, embedding, metadata) VALUES ($1, $2, $3) "
            "ON CONFLICT (id) DO UPDATE SET embedding = $2, metadata = $3",
            id, embedding, json.dumps(metadata),
        )
    
    async def search(self, query_embedding, k=10, filter=None):
        return await self.fetch(
            "SELECT id, embedding <=> $1 AS distance, metadata FROM vectors "
            "ORDER BY distance LIMIT $2",
            query_embedding, k,
        )
```

### 3.2 Backend 选择

| Backend | 适用 | 性能 | 部署 |
|---------|------|------|------|
| **Qdrant** | 推荐 | 高 | 容器 |
| **pgvector** | 已有 Postgres | 中 | 同 Postgres |
| **Chroma** | 简单场景 | 中 | 嵌入式 |
| **Weaviate** | 大规模 | 高 | 集群 |
| **Milvus** | 超大规模 | 极高 | 集群 |
| **in-memory** | 测试 | 中 | - |

---

## 四、索引算法

### 4.1 HNSW(推荐)

```python
# HNSW 参数
HNSW_CONFIG = {
    'm': 16,                          # 每个节点的连接数
    'ef_construct': 200,              # 构建时的搜索宽度
    'ef': 50,                          # 查询时的搜索宽度
}
```

### 4.2 IVF

```python
# IVF 参数
IVF_CONFIG = {
    'nlist': 1024,                     # 簇数
    'nprobe': 16,                      # 查询时搜索的簇数
}
```

### 4.3 算法对比

| 算法 | Recall | 速度 | 内存 | 适用 |
|------|--------|------|------|------|
| HNSW | 高 | 快 | 高 | 默认推荐 |
| IVF | 中 | 中 | 低 | 大规模 |
| Flat | 100% | 慢 | 高 | 小数据集 |

---

## 五、Hybrid Search

### 5.1 向量 + 全文

```python
class HybridSearchEngine:
    """v7 混合搜索(向量 + 全文)。"""
    
    async def search(
        self,
        query: str,
        k: int = 10,
    ) -> list[VectorHit]:
        """混合搜索。"""
        
        # 1. 向量搜索
        query_embedding = await self.embedder.embed(query)
        vector_results = await self.vector_store.search(query_embedding, k=k * 2)
        
        # 2. 全文搜索
        fts_results = await self.fts_store.search(query, k=k * 2)
        
        # 3. Reciprocal Rank Fusion
        combined = self._rrf(vector_results, fts_results)
        
        # 4. Rerank(可选,用 LLM)
        reranked = await self._rerank(query, combined[:k * 2])
        
        return reranked[:k]
    
    def _rrf(self, vector_results: list, fts_results: list, k: int = 60) -> list:
        """Reciprocal Rank Fusion。"""
        
        scores = defaultdict(float)
        
        for rank, hit in enumerate(vector_results):
            scores[hit.id] += 1 / (k + rank + 1)
        
        for rank, hit in enumerate(fts_results):
            scores[hit.id] += 1 / (k + rank + 1)
        
        # 排序
        sorted_hits = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [hit for _, hit in sorted_hits]
```

### 5.2 Metadata Filter

```python
# 检索时按 metadata 过滤
await vector_store.search(
    query_embedding=emb,
    k=10,
    filter={
        'type': 'belief',
        'provenance': 'user',
        'confidence': {'$gte': 0.7},
        'created_after': '2026-01-01',
    },
)
```

---

## 六、Reranking

```python
class Reranker:
    """v7 Reranker(LLM-based)。"""
    
    RERANK_PROMPT = """
    You are a relevance judge. Rank the following documents by relevance to the query.
    
    Query: {query}
    
    Documents:
    {documents}
    
    Output the ranked document IDs from most to least relevant.
    """
    
    async def rerank(
        self,
        query: str,
        hits: list[VectorHit],
        k: int = 10,
    ) -> list[VectorHit]:
        """用 LLM 重排序。"""
        
        if len(hits) <= k:
            return hits
        
        prompt = self.RERANK_PROMPT.format(
            query=query,
            documents=self._format_documents(hits),
        )
        
        response = await llm.generate(prompt, schema=RerankSchema)
        
        # 应用排序
        return [next(h for h in hits if h.id == doc_id) for doc_id in response.ranked_ids]
```

---

## 七、Vector Store 集成

### 7.1 与 Belief Store 集成

```python
class BeliefVectorIndex:
    """v7 Belief 向量索引。"""
    
    async def index_belief(self, belief: Belief) -> None:
        """索引 belief。"""
        
        embedding = await self.embedder.embed(belief.claim)
        
        await self.vector_store.add(
            id=belief.id,
            embedding=embedding,
            metadata={
                'type': 'belief',
                'provenance': belief.provenance,
                'confidence': belief.confidence,
                'pinned': belief.pinned,
                'tags': belief.tags,
            },
        )
    
    async def search_similar_beliefs(
        self,
        query: str,
        k: int = 10,
        threshold: float = 0.7,
    ) -> list[Belief]:
        """检索相似 belief。"""
        
        query_embedding = await self.embedder.embed(query)
        
        hits = await self.vector_store.search(
            query_embedding=query_embedding,
            k=k,
            filter={'type': 'belief'},
        )
        
        # 过滤低分
        hits = [h for h in hits if h.score >= threshold]
        
        # 加载完整 belief
        belief_ids = [h.id for h in hits]
        return await self.belief_store.get_many(belief_ids)
```

### 7.2 与 Skill Library 集成

```python
class SkillVectorIndex:
    """v7 Skill 向量索引。"""
    
    async def index_skill(self, skill: Skill) -> None:
        embedding = await self.embedder.embed(
            f'{skill.name}: {skill.description}'
        )
        
        await self.vector_store.add(
            id=skill.id,
            embedding=embedding,
            metadata={
                'type': 'skill',
                'lifecycle': skill.lifecycle,
                'trigger': skill.trigger,
            },
        )
```

---

## 八、性能优化

### 8.1 批处理

```python
class BatchEmbedder:
    """v7 批处理 Embedder。"""
    
    def __init__(self, embedder: Embedder, batch_size: int = 100):
        self.embedder = embedder
        self.batch_size = batch_size
    
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批处理。"""
        
        results = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_result = await self.embedder.embed_batch(batch)
            results.extend(batch_result)
        
        return results
```

### 8.2 缓存

```python
class EmbeddingCache:
    """v7 Embedding 缓存。"""
    
    def __init__(self, backend: Embedder, cache_size: int = 10000):
        self.backend = backend
        self.cache = LRUCache(maxsize=cache_size)
    
    async def embed(self, text: str) -> list[float]:
        # 检查缓存
        text_hash = sha256(text.encode())
        
        if text_hash in self.cache:
            return self.cache[text_hash]
        
        # 计算
        embedding = await self.backend.embed(text)
        self.cache[text_hash] = embedding
        
        return embedding
```

---

## 九、监控

```python
class VectorStoreMonitor:
    """v7 Vector Store 监控。"""
    
    async def metrics(self) -> VectorStoreMetrics:
        return VectorStoreMetrics(
            total_vectors=await self.store.count(),
            avg_query_latency_ms=await self.measure_latency(),
            cache_hit_rate=self.embedding_cache.hit_rate(),
            recall_at_10=await self.measure_recall(),
        )
```

---

## 十、案例研究

### 10.1 案例:长期记忆检索

```python
# 用户问:"我之前说过什么?"
results = await vector_store.search(
    query_embedding=await embed('user preferences'),
    k=10,
    filter={'type': 'belief', 'provenance': 'user'},
)

# 返回 top 10 相关 belief
for hit in results:
    belief = await belief_store.get(hit.id)
    print(f"{belief.claim} (confidence: {belief.confidence})")
```

### 10.2 案例:Skill 检索

```python
# Agent 需要找相关 skill
results = await vector_store.search(
    query_embedding=await embed('validate user input'),
    k=5,
    filter={'type': 'skill', 'lifecycle': 'stable'},
)
```

---

## 十一、与其他组件集成

| 组件 | 集成 |
|------|------|
| Belief Store | belief 用向量索引 |
| Skill Library | skill 用向量索引 |
| Episode Memory | episode 用向量索引 |
| Context Retriever | 检索相关 context |

---

## 十二、反思

**反思 1**:Backend 选择
- 取决于规模
- v7 用 Qdrant 默认

**反思 2**:Embedding 成本
- 每次 embed 调用花钱
- v7 用缓存

**反思 3**:Reranking 成本
- LLM rerank 慢且贵
- v7 仅 top-N rerank

**反思 4**:语义 vs 关键词
- 混合搜索最优
- v7 默认 hybrid

---

> **下一篇**:[44_KNOWLEDGE_GRAPH.md](./44_KNOWLEDGE_GRAPH.md) — 知识图谱