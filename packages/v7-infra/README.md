# v7-infra

v7 基础设施层(Adapter 抽象与实现)。

## 模块

- `persistence/` — Persistence Adapter(SQLite / PostgreSQL / Redis / InMemory)
- `sandbox/` — Sandbox Adapter(Local / Docker / Firecracker)
- `vector/` — Vector Store Adapter(InMemory / Qdrant / pgvector)
- `graph/` — Graph Store Adapter(NetworkX / Neo4j)
- `observability/` — OpenTelemetry + Prometheus + Structured Logger
- `secrets/` — Secret Manager(env / KMS)