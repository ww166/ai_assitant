# v7-core

v7 微内核 + 8 原语 + 5 级 Runtime + Supervisor。

## 模块

- `primitives/` — 8 个原语(Goal / Plan / Action / Observation / Belief / Value / Request / Constraint / Contract)
- `kernel/` — KernelState + 主循环 + 12 条不变量检查
- `runtime/` — Operation / Turn / Session / AgentInstance / Harness / Supervisor
- `protocol/` — V7 Message Protocol + 错误
- `prompt/` — Prompt 组件化 + Cache 锚点