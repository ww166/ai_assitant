# v7-cognition

v7 认知层:6 层记忆 + Context Engineering + Constraint Graph + Bayesian Belief + Intent + KG。

## 模块

- `memory/` — L0-L5 记忆层 + Extractor + Rationalizer + Integrator + Archiver
- `context/` — ContextEngineer + 4 级 Compressor + Reference + Loader
- `constraint/` — ConstraintGraph + DriftDetector(T-2)+ Propagator(I-12)+ State Machine
- `belief/` — Bayesian BeliefStore + Update + Decay + Contradiction
- `intent/` — 3 层意图理解(Parser / Analyzer / Reasoner)
- `knowledge/` — Knowledge Graph operations