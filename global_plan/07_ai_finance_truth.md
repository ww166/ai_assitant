# 07 · 2026 AI 量化金融真相

> 上一章证明科研直接变现难。本章证明**金融是唯一能让"AI 自我盈利"短期成立的领域** —— 但**深坑也最多**。

---

## 一、为什么金融是 AI 系统盈利的最佳战场

### 1.1 结构性优势

1. **Feedback 即时清晰**:每笔交易立即知道盈亏(不像科研要等数月)
2. **数据完美数字化**:tick / 日线 / 财报 / news / on-chain 全部 API 可得
3. **可大规模自动化**:从 backtest 到 live 全程代码
4. **资金可立即放大**:杠杆 / 多市场 / 多策略
5. **门槛低**:理论上 $100 即可开始(实际有效要 $10K+)

### 1.2 结构性劣势

1. **Reflexivity**:策略一旦公开,alpha 消失(George Soros 自反性)
2. **黑天鹅**:30 年模型,1 天爆炸(LTCM 1998)
3. **生存偏差**:99% 量化策略失败,公开的都是 1% 幸存者
4. **心理崩溃**:连续 20% 回撤,90% 人会 capitulate

---

## 二、真实玩家与回报(完全公开数据)

### 2.1 顶级 quant 基金

来自 Wikipedia / 公开新闻:

| 基金 | AUM (2024-25) | 年化(若公开)| 备注 |
|------|--------|---------|------|
| **Renaissance Medallion** | $10-15B (capacity-limited) | ~66% gross, ~40% net | **内部员工资金,不接受外部**。1988-2018 30 年 |
| Renaissance Open Funds (RIEF/RIDA/RIDGE) | $60-80B | **较平庸**,RIEF 2021 长期低于 S&P | 公开后 alpha 消失 |
| Two Sigma | ~$58B | 12-18% est | 数千员工 |
| Citadel | $65B | 2024 +15.1% | Ken Griffin |
| Citadel Securities | private | 极高 | 做市,2023 净利 $7.4B |
| DE Shaw | $60B+ | 中等 | 老牌 |
| Millennium | $74B+ | 10-15% net | pod model |
| Bridgewater Pure Alpha | $150B+ | 较弱 (2022-24 流出) | macro |
| Jane Street | private | 30%+ est | 做市,2024 净利 ~$20B est |
| Jump Trading | private | 极高 | 做市 |
| **Voloridge** | $5-10B | 据传 25% net | David Vogel |

### 2.2 AI / Agent 直接交易公开案例

| 案例 | 结果 |
|------|------|
| GPT 投资基金 (各种 retail demo) | 大多跑输 S&P |
| **Numerai** (元模型 + tokens) | ~$500M AUM,稳定但增长有限 |
| **WorldQuant Brain** (alpha 众包) | 不公开,据估算回报中等 |
| **小团队 crypto AI 交易** | 大多亏损或微利 |
| **The AI Fund (Schmidt 等)** | 投 AI 公司,不是 AI 做交易 |

**关键真相**:**没有任何 LLM-Agent 直接做交易公开成功的基金**。

---

## 三、Medallion 神话的真相(重要清醒)

来自 Gregory Zuckerman 书 *The Man Who Solved the Market* + wiki:

1. **Renaissance Medallion 不接受任何外部资金**,只用员工自己的钱
2. **核心团队**:数学家 Simons + 算法 Baum + 计算语言学家 Brown/Mercer 等
3. **核心方法**:**高频统计套利 + 极短持仓 + 杠杆**
4. **关键护城河**:**Capacity ~$10B,过此 alpha 立即衰减**
5. **可复制性**:**几乎为 0**(Two Sigma / DE Shaw / Citadel 30 年都没复制成功)
6. **2018-2024 期间**:外部基金(RIEF 等)**长期跑输 S&P** —— Medallion 的 alpha 不能 scale

**警示**:任何创业者说"我要做下一个 Medallion" → 99.9% 是吹牛或自大。

---

## 四、AI 量化的 4 种真实可行路径(2026)

### 4.1 Path A:个人交易 + AI 辅助决策

| 项 | 数据 |
|----|------|
| 起始资金 | $5K-100K |
| 工具 | Claude/GPT + 经纪 API + backtest 框架 |
| 目标 | 年化 15-30%,半监督 |
| 时间到第一笔 PnL | 立即 |
| 上限 | 个人能管理 ~$1-10M |

**适合**:用户本人作为个人交易者,系统作为决策辅助。

### 4.2 Path B:Numerai 模型提交

- 完全无门槛
- 提交 ML 模型 → Numerai 跑实盘 → 给 NMR token
- 测试系统能力的好 sandbox
- 收入有限(月 $1K-10K)

### 4.3 Path C:开发量化策略 + 跟单 / SaaS

- QuantConnect / Quantopian (已关) / TopstepFX
- 卖策略给散户 / prop trader
- 收入靠 SaaS subscription 或 performance fee
- 风险:**很多吹牛卖单的不赚钱**

### 4.4 Path D:Managed Account Service (MAS) / 小型私募

- 你管理客户的钱(在客户经纪账户),只收 performance fee
- 需要 **18-36 月真实 track record**
- 资金规模可上 $1-100M
- 监管:美国 RIA 1-2 周; 中国私募牌照较复杂

### 4.5 Path E:Crypto 做市 / 套利

- **门槛低**(crypto 24/7 + API 完美)
- **机会大**(crypto 市场不有效)
- **风险大**(交易所风险、智能合约风险、清算)
- 代表:Wintermute / Flow Traders 等已是顶级玩家
- **小团队需要找 niche**(eg. 新链、新代币、DeFi 套利)

---

## 五、AI 在量化中的真实增量价值

### 5.1 AI 加速的环节

| 环节 | AI 加速 | 价值 |
|------|--------|------|
| **factor discovery**(自动找因子)| ★★★★ | 大 |
| **strategy backtesting**(自动 backtest)| ★★★ | 中 |
| **portfolio construction**(自动组合)| ★★ | 中 |
| **risk management**(动态)| ★★★ | 大 |
| **news / 文本因子**(实时)| ★★★★ | 大 |
| **alternative data**(卫星 / on-chain 等)| ★★★ | 大 |
| **execution algo**(智能下单)| ★★ | 中 |
| **regime detection** | ★★★ | 大 |

### 5.2 AI 不能 / 不该做的

- 替代基本面判断(business model / management quality)
- 应对真正黑天鹅(2020-03 / 2022-LUNA crash)
- 高频(LLM latency 不够)

---

## 六、对用户的关键策略建议

### 6.1 现实主义版本

**用户**:期望年化 30-60%
**真实**:做 5 年成功 quant 系统化策略,**年化 15-25% net** 已是顶级业绩
**回撤心理**:**至少要承受 -25% 单年回撤**

### 6.2 阶段目标

| 阶段 | 资金 | 目标 |
|------|------|------|
| Year 0 | $10K-50K(自有)| **学习 + 跑通系统**(不亏即可)|
| Year 1 | $50K-200K | 年化 15-20%,跑通 backtest → live |
| Year 2 | $200K-1M | 年化 15-25%,track record |
| Year 3 | $1M-5M(自有 + MAS) | 年化 20%,SP 牌照 |
| Year 4-5 | $5M-50M | 私募基金 / SP,年化 15-25% |

### 6.3 重要纪律

1. **永不全仓**:Kelly criterion 后再 ×0.25
2. **永远多策略**:trend + mean revert + carry + arb,至少 3 类
3. **永远多市场**:股 / 期货 / 期权 / crypto / FX,至少 2 个不相关
4. **永远 paper trade 3 月** → 再上小钱 → 再放大
5. **永远记录**:每笔交易思路 + 反思 → 系统学习材料

---

## 七、本章总结(给最终计划)

| 问题 | 答案 |
|------|------|
| AI 量化能赚钱? | ✅ 可以,但**期望必须务实** |
| 单人 + AI 可行? | ✅ 但要 18-36 月成熟周期 |
| 短期 ROI? | 不,Year 0-1 主要是学习成本 |
| 长期 ROI? | 5 年内做到管理 $5-50M,年化 15-25% net 是可行的目标 |
| 风险? | 心理 + 黑天鹅是头两号风险 |
| **推荐**:走 Path A(个人)→ Path D(MAS)路径 | ✅ |

---

> 下一章:`08_existing_systems_gap.md` —— 现有系统能否实现 3 能力
