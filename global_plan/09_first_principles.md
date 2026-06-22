# 09 · 第一性原理设计 · 真正需要的系统

> 用户原话:"综合以上的目标,考量现有系统的实现途径,如果不能实现,那么需要一个什么样的系统(可以完全重新设计)。"
> 第 8 章结论:**现有系统已能覆盖 80%,主要缺的是领域接入 + 策略 + 数据**。
> 本章从此前提出发,**第一性原理推导**:为了实现 3 能力 + 4 领域,真正需要的"系统"是什么。

---

## 一、"系统" 在这里不是 framework,是 "Business + AI 组合体"

我之前 v5/v6 的根本错误:把"系统"理解为"软件框架"。

**正确理解**:**"系统" = 软件 + 硬件 + 资金 + 团队 + 数据 + 客户 + 策略 + 时间**。

软件只是其中 1 部分,而且**不是最重要**的部分(第 8 章证明)。

---

## 二、最终系统的拓扑(一图概括)

```
                    ┌─────────────────────────────────┐
                    │   核心 (Core):                   │
                    │   • 用户 (你)                    │
                    │   • 决策权 + 资本                │
                    └─────────────────────────────────┘
                                     ↓
                    ┌─────────────────────────────────┐
                    │   AI 主脑 (Hermes 之上的定制)    │
                    │   • Multi-agent orchestration    │
                    │   • Curator 学习循环             │
                    │   • Memory: Belief + Episodic    │
                    │   • Cron 24/7 自动化             │
                    └─────────────────────────────────┘
                                     ↓
                          ┌──────────┼──────────┐
                          ↓          ↓          ↓
                  ┌────────────┐ ┌─────────┐ ┌─────────────┐
                  │ 现金流引擎  │ │ 研究引擎 │ │ 学习引擎     │
                  │ (Finance)  │ │(Sci)    │ │ (Self-Improve)│
                  └────────────┘ └─────────┘ └─────────────┘
                       ↓             ↓             ↓
                  ┌─────────┐  ┌─────────┐  ┌─────────────┐
                  │broker API│ │arxiv/DB │ │skill curator│
                  │market data│ │云实验室  │ │reflection DB│
                  │backtest   │ │Lean/CRO │ │KPI tracking │
                  └─────────┘  └─────────┘  └─────────────┘
```

---

## 三、3 引擎的具体设计

### 3.1 引擎 A:Cash Engine(现金流引擎)= 量化金融

**目标**:Year 1 跑通,Year 2 起持续产生现金流。

**子系统**:
1. **数据 ingestion**:Polygon / Alpaca / yfinance / on-chain APIs
2. **Backtest framework**:vectorbt / Backtrader / nautilus_trader
3. **Strategy library**:多策略并存,trend / mean reversion / pairs / momentum / carry
4. **Risk engine**:Kelly fraction × 0.25 / max drawdown 25% / 多策略相关性限制
5. **Execution**:Interactive Brokers / Alpaca / Binance / 模拟盘 → 真盘
6. **PnL accounting**:逐日 mark to market,Sharpe / Sortino / Calmar
7. **News + 文本因子**(LLM 增量价值最大)
8. **AI-driven**:
   - LLM 作为 alpha researcher(读财报、新闻)
   - LLM 作为 strategy generator(读 paper → 写 backtest 代码)
   - LLM 作为 risk auditor(检查 hot zones)

**Stack 推荐**:
- Hermes / Claude Code + Python (FinGPT, ta-lib, nautilus, vectorbt)
- 数据:Polygon ($200/月)+ FinancialModelingPrep + yfinance(免费)
- Backtest:nautilus_trader(production-quality)
- Live broker:Alpaca paper → Alpaca live → IB

**起步资金**:$10K-50K(自有,不是客户)
**预期 Year 1 KPI**:跑通 backtest → paper trade 3 月 → live 小钱 $5K-20K
**预期 Year 2 KPI**:实盘年化 15-25%,管理 $100K-500K
**预期 Year 3 KPI**:SP 牌照或 MAS,管理 $1-5M

### 3.2 引擎 B:Research Engine(研究引擎)

**目标**:Year 1 学术存在感,Year 2-3 真实研究产出。

**两个方向**(选 1):

**B1. 选定:量化金融研究**(与 Cash Engine 互补)
- 优势:同一系统 = backtest = 研究 = 论文
- 真实案例:Renaissance、Two Sigma、WorldQuant 等都发 SSRN 论文
- KPI:Year 1 SSRN 1-2 篇,Year 2 顶级会议(eg. NeurIPS Quant 等)
- 现金流闭环:策略可以同时是论文

**B2. 选定:Bio / 文献综述**
- 优势:利用 PaperQA / FutureHouse 类工具
- 起步:文献综述 → 研究服务 / 报告
- 难度:需要生物 PhD 顾问

**建议**:**选 B1**(量化金融研究),与 Cash Engine 一致。

**Stack**:
- 自定义 Hermes plugin 连 arxiv、SSRN、Polygon、Bloomberg(有钱后)
- 论文生成:Sakana-style template + Claude
- Peer review:LLM 自评 + 投 SSRN

### 3.3 引擎 C:Learning Engine(学习引擎)

**核心**:Cash Engine 和 Research Engine 都产生大量经验。
**职责**:把这些经验**沉淀**成 skill / reflection / belief,让系统**复利**。

**子系统**:
1. **Trade journal automation**:每笔交易自动记录(信号、决策、结果、反思)
2. **Strategy curator**(借 Hermes Curator):成功策略沉淀,失败策略归档
3. **Reflection store**:每周/月/年自动复盘
4. **Belief store**(借 v6 §04 概念但简化):市场观察 / 行业知识
5. **KPI dashboard**:连续 4 周年化 Sharpe / max DD / win rate

**Stack**:
- Hermes Curator 直接复用
- 简单 SQLite + FTS5(借 Hermes hermes_state.py 思路)
- Cron 自动 weekly reflection

---

## 四、必须放弃的(残酷决策)

### 4.1 必须放弃 v6 / v5 / v3 / v2 / v1 之前的"AI agent framework"目标

- 框架已经被 Hermes / Flue 占领
- 全部留给 Hermes 维护者 / Astro 团队

### 4.2 必须放弃"通用 AI 自主科学家"目标

- DeepMind / Sakana / FutureHouse / Lila 资源 1000x
- 单人 / 小团队不可能赢

### 4.3 必须暂时放弃半导体设备

- 客户开发 18 月
- license 成本巨大
- 无法快速产生现金流

### 4.4 必须暂时放弃生物制药临床

- 周期 7-10 年
- 资本 $100M+
- 不是个人 / 小团队赛道

---

## 五、必须聚焦的(关键决策)

### 5.1 主战场:**金融市场**(Cash Engine 优先)

理由:
- 唯一短期可产生现金流
- 系统能力可立即测试
- 资金可逐步放大
- 18-36 月可达到管理 $1-5M
- 长期可达管理 $50M+

### 5.2 副战场:**量化金融研究**(Research Engine)

理由:
- 与 Cash Engine 完全 align
- SSRN 论文 → 学术声望 → 流量
- 论文中的策略可以**反过来**做生产

### 5.3 辅助 / 持续:**学习闭环 + 数据积累**(Learning Engine)

理由:
- 没有学习,前 2 个引擎是静态的
- 这是真正的复利来源
- Hermes Curator 已经提供基础

---

## 六、系统的"独特性" —— 不必是技术独特,可以是配方独特

我之前一直追求"框架独特"。但**第一性原理告诉我们**:**配方独特 > 框架独特**。

| 别人有的 | 我可以独特的 |
|---------|------------|
| Hermes Curator | ✅(基础设施) |
| Claude / GPT-5 | ✅(API 调用) |
| Backtest framework | ✅(开源) |
| Broker API | ✅(免费 / 低成本) |
| **配合** + 长期专注 | ❌ 别人不会有 |
| **特定市场的洞察** | ❌ 别人不会有(eg. 中国 A 股、加密、特定行业) |
| **学习数据**(我自己的 trade journal)| ❌ 别人没有 |
| **AI + 我的专业知识** | ❌ 别人不一定有 |

**真正的护城河 = 时间 + 专注 + 数据 + 人的判断**。

---

## 七、关键约束 / 不变量(我自己制定)

1. **每月可量化的 KPI**(年化、Sharpe、回撤)
2. **永不全仓**,永远 max drawdown < 25%
3. **永远多策略**,至少 3 类不相关
4. **永远 paper trade 3 月** 才上 live
5. **每周复盘** + Curator 学习
6. **每月产出**:trade journal / 反思 / 新假设
7. **拒绝复杂**:能用 Hermes 完成的不自建
8. **拒绝杠杆 > 3x** 在 Year 1-3
9. **拒绝 follow alpha**:必须有自己的因果逻辑

---

## 八、技术栈推荐(最终决定)

| 层 | 选择 | 理由 |
|---|------|------|
| Agent harness | **Hermes** + 我的 plugin | 学习闭环最强 + 生态 |
| LLM | Claude Sonnet 4.6 / Opus 4.5 + Codex/GPT 5 (双 provider) | 最强 reasoning |
| Code execution | Hermes + Python sandbox | 默认 |
| Backtest | **nautilus_trader** (open source production) | 工业级 |
| Live broker | Alpaca → Interactive Brokers | 美股门槛低 |
| Data | Polygon ($200/月) + FMP + yfinance | 经济 |
| Storage | SQLite + Parquet + FTS5 | 经济 |
| Observability | OpenTelemetry + 自建 PnL dashboard | 关键 |
| Schedule | Hermes Cron | 现成 |
| Notebook | Jupyter for ad-hoc | 必备 |
| Version control | Git + monorepo for strategies | 标准 |

**总 Year 1 软件 / API 成本预算**:$3K-10K/年

---

## 九、关键回答

**问 1:用户问"需要一个什么样的系统"?**
**答**:不需要新 framework。需要 **Hermes + 量化金融定制 plugin + 学习闭环 + 长期专注 + 自有资本**。

**问 2:这个"系统"和我之前 v6 设计有什么关系?**
**答**:**v6 主要内容废弃**。v6 中关于 Belief / Curator / OpenTelemetry / Workflow 的概念在 Hermes 中已实现或可 plugin。

**问 3:这个"系统"能实现 3 能力 + 4 领域吗?**
**答**:
- 3 能力:金融全部可行;研究部分可行;学习 Hermes Curator 加我自己的 reflection
- 4 领域:**只主攻金融**;研究作为副线;半导体 / 生物 / 数学物理 暂不直接做(可作为副线兴趣)

---

> 下一章:`10_resources_business.md` —— 商业模式 / 资源 / 现实主义
