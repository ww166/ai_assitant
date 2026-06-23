# v7-services

v7 服务层:Orchestration + Multi-Agent 协议 + Hooks + Lifecycle + PMP + Safety。

## 模块

- `orchestration/` — Task Orchestrator + 5 Task 类型
- `multiagent/` — 6 多 Agent 协议(Delegate / Kanban / Cron / CNP / Auction / Consensus)+ Deadlock + Race + Supervisor
- `hooks/` — 35 事件 Hook 系统
- `lifecycle/` — 14 状态 Petri Net + Liveness Monitor
- `pmp/` — WBS / RACI / Risk Register / Change Control
- `safety/` — Policy + Moderator + PII + Injection Detector
- `security/` — IAM + Secret + Audit
- `quality/` — 5-Level Validation