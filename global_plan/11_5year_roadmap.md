# 11 · 5 年路线图(Year 0 — Year 5)

> 每年清晰里程碑 + KPI + 资金 + 团队 + 关键决策。

---

## Year 0(月 1-3):**Foundation**

### 目标:**搭基础设施 + 跑通 backtest pipeline**

| 任务 | 周 |
|------|---|
| 安装 Hermes + 配 Claude API + 测试 Curator | 1-2 |
| 写第一个 trade plugin(Alpaca paper API)| 2-3 |
| 拉历史数据(yfinance + Polygon trial)| 3-4 |
| 用 nautilus_trader 跑第一个 backtest(eg. MA crossover) | 4-5 |
| 写第一份 trade journal template | 5-6 |
| 配置 Cron + 自动化每日跑数据 | 7-8 |
| 设定 KPI dashboard(Sharpe / DD / win rate) | 9-10 |
| 开始记录每日 reflection(给 Curator)| 11-12 |

**Month 3 末交付**:
- ✅ 一套可跑的 backtest pipeline
- ✅ 一个简单 trend-following 策略,backtest 通过
- ✅ Paper trading 开始
- ✅ Trade journal 系统跑起来

**资金消耗**:$3-5K
**时间投入**:本人全职(若有,否则 part time 慢一点)

---

## Year 0(月 4-6):**Strategy 多样化 + Paper Trade**

### 目标:**至少 3 个不相关策略,paper trade 3 月**

| 任务 |
|------|
| 加策略 2:mean reversion(stat arb,基于 z-score)|
| 加策略 3:momentum(横截面,Top decile)|
| 加策略 4(尝试):pairs trading(cointegrated stocks) |
| 加策略 5(尝试):options vol arb(简单 short vol)|
| 整合 portfolio optimizer (risk parity baseline)|
| 实现 risk gate(每日 stop-loss、max DD)|
| Paper trade 3 月,记录每笔 |
| LLM 自动周复盘 → 写入 Curator |

**Month 6 末交付**:
- ✅ 3-5 个独立策略
- ✅ Portfolio 视角 paper trade,Sharpe > 1 in paper
- ✅ 学习闭环跑起来:每周 Curator 自动跑

**资金消耗**:$5-10K
**KPI**:Paper trade Sharpe > 1.0

---

## Year 1(月 7-12):**Live Trading 开始 + 小钱**

### 目标:**$5-50K 自有 live,跑 6 月**

| 任务 |
|------|
| Alpaca live(美股 / ETF)$5K-20K |
| Crypto live (Binance / Coinbase) $2K-10K(若胆大)|
| 实现真实 slippage / commission 模型 |
| 实时 PnL + alert(Telegram via Hermes gateway) |
| 周复盘 + Reflection Store 持续 |
| 加新策略 / 退役失败策略 |

**Year 1 末 KPI**:
| 指标 | 目标 | Stretch |
|------|------|---------|
| Live PnL | -10% ~ +20% | +25% |
| Sharpe | > 1.0 | > 1.5 |
| Max DD | < 20% | < 15% |
| Curator skills 数 | 30+ | 50+ |
| Trade journal 条目 | 500+ | 1000+ |
| 文档化 strategy 数 | 5+ | 10+ |

**警告**:
- Year 1 主要是**学习成本**,不要期望大赚
- 若 Year 1 亏损 < 30%,继续 Year 2
- 若亏损 > 30%,**停止 + 反思**

---

## Year 2:**Track Record 建立 + 首位客户(可选)**

### 目标:**Live 12-18 月 track record + paperwork**

| 任务 |
|------|
| 注册 LLC / 公司(美国 Wyoming or 新加坡)|
| 法律 / 税务 / 审计准备 |
| 1-2 朋友 / 家人 MAS(若合适,小额 $50-200K)|
| 持续 strategy 库扩展 |
| 撰写 1-2 SSRN 论文(策略 / 反思)|
| Year 1 经验沉淀到正式 strategy book |
| 招 1 个 part-time(数据 / ops) |

**Year 2 末 KPI**:
| 指标 | 目标 |
|------|------|
| Live PnL 累计 | +30-60% |
| Sharpe (live 12-18 月)| > 1.5 |
| Max DD | < 25% |
| AUM(含 MAS)| $100-500K |
| 自有净资产增长 | +50-100% |
| SSRN 论文 | 1-2 |
| Curator skills | 100+ |

---

## Year 3:**Small Fund / SP**

### 目标:**正式 fund 结构 + AUM $1-10M**

| 任务 |
|------|
| 新加坡 VCC 或美国 Delaware fund 注册 ($30-100K) |
| Prime broker 关系(Goldman/Morgan Stanley/IB Prime) |
| 客户开发(family office、HNW)|
| 团队扩展:2-3 人 |
| 多策略 portfolio,Sharpe > 1.8 |
| 1-2 顶级会议论文(NeurIPS / SSRN 高引)|

**Year 3 末 KPI**:
| 指标 | 目标 |
|------|------|
| AUM | $1-10M |
| Annualized return | 15-25% net |
| Sharpe | > 1.8 |
| Max DD | < 25% |
| 团队 | 2-3 人 |
| 论文 / 公开内容 | 3-5 |
| **个人年税前收入** | $200-500K |
| **慈善 / 科研捐赠** | $20-50K |

---

## Year 4:**Scale + 第二曲线**

### 目标:**AUM $20-30M + 第二业务(科研服务?AI 工具?)**

| 任务 |
|------|
| AUM 扩大,客户多元化 |
| 团队扩到 5+ |
| **第二曲线探索**:把研究能力商业化 |
|   选项 A:AI 量化研究 SaaS(给其他 fund 用)|
|   选项 B:AI 投顾 SaaS(给散户)|
|   选项 C:Open source + 咨询 |
| 影响力:Twitter / podcast / books |

**Year 4 末 KPI**:
| 指标 | 目标 |
|------|------|
| AUM | $20-30M |
| 净利 | $1-3M |
| 团队 | 5-8 人 |
| 第二业务 ARR(if any) | $0.5-2M |
| **年税前收入** | $1-3M |
| **慈善 / 科研捐赠** | $100-300K(资助 bio / AI safety 等)|

---

## Year 5:**$50M+ 多策略基金 / Acquire 或 IPO 路径**

### 目标:**$50M+ AUM 或 sell to bigger fund**

| 任务 |
|------|
| 多 strategy 多 market 团队 |
| 真正的 risk 团队 |
| Compliance / Operations 完整 |
| **可选 exit**:|
|   - 继续做 fund(scale 到 $100M-1B)|
|   - sell to bigger fund / family office |
|   - spinoff AI tools as company |

**Year 5 末 KPI**:
| 指标 | 目标 |
|------|------|
| AUM | $50-100M |
| Annualized return (3yr avg)| 15-25% |
| Sharpe | > 1.8 |
| 团队 | 10-15 人 |
| **年税前收入** | $3-7M |
| **慈善 / 科研捐赠** | $500K-1M |
| **可对标公司** | 早期 Two Sigma / Voloridge |

---

## 路线图视图

```
Year 0    Year 1    Year 2    Year 3    Year 4    Year 5
══════════════════════════════════════════════════════════
基础 ──→ Live 小 ─→ Track ──→ Small ──→ Scale ──→ $50M
设施     钱        Record    Fund      + 2 曲线   Fund
                  + MAS     $1-10M    $20-30M    

资金:
$3-15K → $20-50K → $50-500K → $1-10M → $20-30M → $50-100M

团队:
1 人 → 1-2 → 2-3 → 3-5 → 5-8 → 10-15

收入(税前):
-$10K → -$5K → $50K → $300K → $2M → $5M
```

---

## 关键决策点(每 6 月回顾一次)

| 时点 | 决策 |
|------|------|
| Month 6 | Paper trade Sharpe < 1?**停或继续**(若 < 0.5,停)|
| Month 12 | Live Year 1 累计 < -20%?**深度复盘**(继续 / 调整 / 停)|
| Month 18 | 经过 1 年 live,Sharpe < 1.0?**减仓或重构**|
| Year 2 末 | 是否注册 fund?是否找客户? |
| Year 3 末 | 是否扩团队?扩到几人? |
| Year 4 末 | 第二曲线选哪个?是否启动? |
| Year 5 末 | Exit 还是继续? |

---

## 关键风险点(本路线图的 fragile 处)

1. **Year 1 系统能力没能涌现** → KPI L1-L5(see `01_three_capabilities.md`)未达成 → 整个计划需重构
2. **Year 1-2 强烈回撤** → 资金枯竭 → Plan B
3. **Year 3 找不到客户** → AUM 卡在 $500K → Plan C
4. **黑天鹅事件**(2020-03 / 2022-LUNA crash 重演) → 应对

---

> 下一章:`12_risks_failure_modes.md` —— 9 种主要失败模式 + 缓解
