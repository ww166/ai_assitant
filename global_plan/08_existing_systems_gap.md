# 08 · 现有系统能否实现 3 能力(诚实评估)

> 在投入任何"新系统"前,我必须诚实回答:**用 Hermes / Flue / Claude Code / Devin 等现有系统,能不能做到 3 能力 + 4 领域?差距多大?**

---

## 一、用 3 能力 × 5 系统打分

每格:1-5 分 + 评注

| 能力 / 领域 | Hermes | Flue | Claude Code | Devin (Cognition) | AutoGen / CrewAI | OpenAI Agent SDK |
|---------|--------|------|-------------|-------------------|---------------|------|
| **自我盈利** | 2(只是个人 agent)| 1(只是框架)| 1(辅助)| 2(coding agent)| 1(框架)| 1(SDK)|
| **自我研究** | 2(Curator + Skill)| 1(无学习)| 2(有 Plan / Memory)| 3(Long-horizon coding 接近)| 1 | 2 |
| **自我学习** | **4**(Curator 是当前最强)| 1 | 2(in-context)| 3(claim improves over time)| 1 | 1 |
| 半导体 | 0 | 0 | 0 | 1 | 0 | 0 |
| 基因 / 制药 | 1(可写 SQL+ 文献)| 1 | 2 | 2 | 1 | 1 |
| 数学 / 物理 | 2 | 1 | 3(coding 强) | 3 | 1 | 2 |
| 金融 | 2 | 1 | 3 | 2 | 1 | 2 |
| 平均 | 1.9 | 0.9 | 2.0 | 2.3 | 1.0 | 1.4 |

**最高分:Devin / Cognition,2.3** —— 因为它是 production agent 的代表。

**关键评分逻辑**:
- 0 = 完全做不到
- 1 = 理论上可以,但要大量人工
- 2 = 能做但不稳定
- 3 = 实际有效,需细心配置
- 4 = 生产可用,有真实 case
- 5 = SOTA / 领先

---

## 二、4 领域 vs 现有系统的具体差距

### 2.1 金融

**Hermes / Flue / Claude Code 都不能直接做的**:
- 不能连接 broker API(需 plugin)
- 不能持续 24/7 trading loop(可以但要 Cron 拼)
- 没有 risk management / position sizing 内置
- 没有 backtest framework 内置
- 没有跨 broker 资产统一管理

**但 80% 可以拼出来**:
- Hermes Cron + 自写交易策略 = 可以
- Flue Workflow + IB API plugin = 可以
- Claude Code + 简单 trading 脚本 = 可以(2025 已有人这么做)

**结论**:**金融不需要重做框架,需要的是策略和领域知识**。

### 2.2 科研(物理 / 数学 / 生物)

**Hermes 等做不到**:
- 不能直接连云实验室(Strateos / Emerald)
- 不能直接调用 Lean / Coq
- 不能直接生成 LaTeX 论文(可以,但需要模板)
- 没有自动 peer review(Sakana 有,Hermes 没有)
- 没有"知识 / 经验"长期沉淀(Hermes Curator 接近但不够深)

**但可以 wrap**:
- Hermes plugin 连 Strateos API → 可以
- Flue blueprint for Lean → 可以
- Claude Code 写论文 → 已经能

**结论**:**科研也不需要重做框架,需要的是垂直工具链 + 领域专家配合**。

### 2.3 半导体

**全部做不到**:
- 没有 Cadence / Synopsys API(那些是企业 license)
- 没有 EDA 工具 access
- 没有 chip design 数据
- 没有 fab 数据

**结论**:**半导体不是框架问题,是 access 问题**。要进入要靠人脉 / 资金。

---

## 三、关键诊断(给最终方案)

### 3.1 我之前所有 v3 / v5 / v6 设计的根本问题

**错误诊断**:"现有 agent 框架不够好,需要新系统"
**真实诊断**:"现有 agent 框架已经够用 ≥ 80%,我们缺的是**领域接入 + 策略 + 资源**"

### 3.2 真正决定成败的因子

```
            框架(20%)
           /
       成功 ─ 领域 / 数据 / 客户 接入(40%)
           \
            策略 / 内容 / 创意(40%)
```

- 框架问题:Hermes / Flue / Claude Code 已经解决 80%
- 数据 / 接入:这是真壁垒(broker API、wet lab、EDA、临床)
- 策略 / 创意:这是真护城河

### 3.3 应该投入哪里?

**不要再造框架**(ret_analysis 已经证明)
**要做**:
1. 在已有框架之上(Hermes 优先,因为 Curator 强 + plugin 系统)
2. 写**领域接入 plugin**(broker / wet lab / 数据源)
3. 写**领域策略 skill**(交易策略 / 实验设计 / 论文 template)
4. 用学习闭环(Curator + 自己的 Reflection)持续改进

---

## 四、Hermes 是最佳基础(再次确认)

理由:

| 项 | Hermes 优势 |
|----|----------|
| Curator 学习循环 | **唯一** 在生产中证明的 |
| Plugin 系统 | 成熟 6 lifecycle hooks |
| Cron / Schedule | 已实战(3 分钟硬中断) |
| Memory provider | 8 个 backend |
| Multi-channel | 34 platforms 可投递 |
| 多 model | 200+ 模型可换 |
| MIT license | 商业友好 |
| 19.7 万 stars | 社区强 |

**用 Hermes + 自定义 plugin + 学习数据 → 80% 我之前 v6 想要的能力**。

---

## 五、本章关键结论

1. **不要重新发明轮子**:现有系统已经够 80%
2. **真正缺的是**:领域接入 + 策略 + 长期数据 + 反馈循环
3. **优先平台**:**Hermes** (学习闭环 + 生态)
4. **金融**领域 + **生物 literature**领域 是 lowest-hanging fruit
5. **数学 / 半导体** 短期不直接攻

---

> 下一章:`09_first_principles.md` —— 第一性原理设计
