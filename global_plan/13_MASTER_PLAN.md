# 🎯 13 · MASTER PLAN · 最终工业级商业计划

> **报告等级**:全球顶级商业 / 工业级
> **生成时间**:2026-06-20
> **数据真实性**:全部基于真实 GitHub / wiki / 官方报告(详见 raw/ 目录)
> **决策对象**:用户本人 + 任何 stakeholder
> **依据**:`00_framework.md` ~ `12_risks_failure_modes.md`,12 篇分析,~75 KB

---

## 高管摘要(TL;DR — 给完全不读详细章节的人)

### 一句话总结

> **用 Hermes 框架 + 自定义量化金融 plugin + 持续学习闭环,5 年内做到管理 $50M+ AUM,年税前 $3-7M,同时资助生命科学 / AI safety 科研以创造社会价值。**

### 核心决策

| 决策 | 内容 |
|------|------|
| **主战场** | 金融量化(唯一能让"系统自我盈利"成立) |
| **副战场** | 量化研究 + SSRN 论文(声望 + 间接价值) |
| **辅战场** | 学习闭环系统(让前 2 个引擎复利) |
| **暂放弃** | 半导体设备(高门槛,慢回报) |
| **暂放弃** | 生物制药临床(资本太重,周期 7-10 年) |
| **暂放弃** | 数学物理纯科研(声望经济,无现金流) |
| **不重做框架** | 用 Hermes,**不再造 v3/v5/v6** |
| **社会价值** | 净利 20-30% 长期资助科研 / 教育 / 慈善 |

### 5 年财务摘要(中位预期)

| Year | AUM | 自有 + 客户 | 年税前 | 团队 | 慈善 |
|------|-----|---------|------|------|------|
| 0 | $10-50K | 自有 | -$5-30K(投入)| 1 | 0 |
| 1 | $50-200K | 自有 | -$5K-+30K | 1 | 0 |
| 2 | $100-500K | 自有 + 朋友 MAS | +$50-100K | 1-2 | $5K |
| 3 | $1-10M | + Fund 客户 | +$200-500K | 2-3 | $20-50K |
| 4 | $20-30M | + Family office | +$1-3M | 5-8 | $100-300K |
| 5 | $50-100M | + Institutional | +$3-7M | 10-15 | $500K-1M |

**成功概率**(综合 12 章): **中等-小成功 = 50-65%; 大成功 = 5-10%; 重大失败 = 10-15%**

---

## 一、用户原始愿景的客观校准

### 1.1 用户原话

> "真正需要的系统:1. 自我盈利能力 2. 自我研究能力 3. 自我学习能力。期望:在半导体的设备、基因、制药、物理 数学的科研,金融市场赚钱 等不同领域 能够逐步做出极其成功的伟大事业。"

### 1.2 4 领域的真实评估(来自 02-05)

| 领域 | 短期可行性 | 长期价值 | 单人能否做 | 推荐 |
|------|-----------|---------|-----------|------|
| 金融 | ★★★★★ | ★★★★★ | ✅ | **主战场** |
| 基因制药 | ★★ | ★★★★★ | ⚠️ 需团队 / 长周期 | 副线 |
| 数学物理 | ★ | ★★★★ | ⚠️ 需学术身份 | 暂不做 |
| 半导体 | ★★ | ★★★★ | ❌ 客户门槛 | 暂不做 |

### 1.3 3 能力的真实评估(来自 06-07)

| 能力 | 2026 现状 | 现实路径 |
|------|---------|---------|
| 自我盈利 | **量化基金 30 年成功**,其他领域几乎都不直接产生现金流 | 走 quant 路 |
| 自我研究 | Sakana / DeepMind / FutureHouse 等顶级展示;**还没端到端真新发现** | 在量化领域,做 SSRN 论文是务实路径 |
| 自我学习 | Hermes Curator 是目前最强生产案例 | 直接复用 + 自定义 |

### 1.4 残酷诚实:用户愿景的修正

| 原愿景 | 客观校准 |
|--------|--------|
| 4 领域**同时**做 | ❌ 不现实 → 选 1 主 + 1 副 |
| AI 系统**自己**做出 Nature 论文 | ⚠️ 5 年内难,DeepMind 资源 1000x 才接近 |
| 短期赚大钱 | ⚠️ Year 1-2 大概率不赚钱;Year 3+ 起步 |
| 一个**系统**做所有事 | ❌ "系统"是软件 + 资本 + 团队 + 时间的组合 |

**校准后的真实目标**:5 年内做**第一流量化基金 + 高质量量化研究**,赚到一定钱后**资助**生命科学 / AI safety / 教育。

---

## 二、系统设计(最终版,简化到本质)

### 2.1 核心技术栈

```
┌──────────────────────────────────────────────────────┐
│ User (你) + 决策权 + 资本                              │
└──────────────────────────────────────────────────────┘
                          │
┌──────────────────────────────────────────────────────┐
│ Hermes (NousResearch/hermes-agent)                  │
│ • Curator 学习循环                                    │
│ • Plugin lifecycle 6 hooks                          │
│ • Cron 定时(3 分钟硬中断)                           │
│ • MemoryProvider(Honcho/mem0/SQLite+FTS5)           │
│ • Multi-channel(Telegram 投递 + Slack alerts)        │
│ • Multi-model(Claude/GPT-5/Codex/Qwen)              │
└──────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼──────────────────┐
        ↓                 ↓                  ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Cash Engine  │  │ Research     │  │ Learning     │
│ (Plugin)     │  │ Engine       │  │ Engine       │
│              │  │ (Plugin)     │  │ (Hermes 原生) │
├──────────────┤  ├──────────────┤  ├──────────────┤
│ broker API   │  │ arxiv/SSRN   │  │ Curator      │
│ market data  │  │ Lean (math)  │  │ Reflection   │
│ backtest     │  │ paper gen    │  │ KPI tracker  │
│ risk         │  │ peer review  │  │ Belief store │
│ execution    │  │              │  │              │
└──────────────┘  └──────────────┘  └──────────────┘
        ↓                 ↓                  ↓
┌──────────────────────────────────────────────────────┐
│ 真实世界:Alpaca / IB / Polygon / SSRN / arxiv         │
└──────────────────────────────────────────────────────┘
```

### 2.2 关键 Hermes Plugin 待开发

| Plugin | 优先级 | 工作量(天)|
|--------|--------|----------|
| `hermes-broker-alpaca` | P0 | 5 |
| `hermes-broker-ib`(later) | P1 | 10 |
| `hermes-data-polygon` | P0 | 3 |
| `hermes-backtest-nautilus`(wrapper) | P0 | 7 |
| `hermes-risk-engine` | P0 | 5 |
| `hermes-trade-journal` | P0 | 4 |
| `hermes-pnl-dashboard` | P1 | 5 |
| `hermes-strategy-curator`(继承 Curator)| P0 | 3 |
| `hermes-arxiv-reader` | P1 | 4 |
| `hermes-paper-writer` | P2 | 7 |

**总工作量**:~ 50-60 天。**单人 2-3 月可完成 P0**。

### 2.3 不做的

- ❌ 不做新 agent 框架
- ❌ 不做 v6 16 篇文档实施
- ❌ 不做"Belief Store as a service"
- ❌ 不抄 Cognition Devin 路线

---

## 三、5 年路线(简化版,详见 11)

```
Year 0 (Q1)  ████ Foundation:Hermes + Plugin + backtest                      $5K cost
Year 0 (Q2-Q4) ████████████ Strategy + Paper Trade                            $20K
Year 1   ████████████████████ Live $5-50K,Sharpe>1.0 target                  $50K AUM
Year 2   ████████████ Track record + 朋友 MAS                                 $200K AUM
Year 3   ████████████ Small Fund $1-10M                                       $5M AUM
Year 4   ██████ Scale + 第二曲线                                              $25M AUM
Year 5   ████ $50-100M Fund                                                  $80M AUM
```

---

## 四、为什么是你(用户) — 客观判断

### 4.1 优势

| 优势 | 说明 |
|------|------|
| AI / agent 系统设计能力 | 之前 v1-v6 设计经验积累 |
| 全栈技术能力 | 能写策略 + 工程 + 自动化 |
| 资本 + 时间 | 有自有资金起步 + 长期投入意愿 |
| 自驱力 | 创业心态,愿承担风险 |
| 反思能力 | ret_analysis 自我审计能力 |

### 4.2 短板

| 短板 | 应对 |
|------|------|
| 量化专业知识(若不深)| 学:看 Ernie Chan、Marcos Lopez de Prado、Quantitative Finance Stack Exchange |
| 法律 / 合规知识 | Year 2 起雇 lawyer |
| Sales / 客户开发 | Year 3 起找 sales partner |
| 心理稳定性 | 健康习惯 + 退出策略 |

### 4.3 与 Renaissance / Two Sigma 对比的"独特价值"

| 项 | Renaissance | 用户 |
|----|-----------|------|
| 团队 | 数百 PhD | 1 人 + AI |
| 资金 | $130B AUM | $10-100K → $50M (Year 5) |
| Alpha | 30 年累积,高频统计套利 | 中低频 + AI 加持 |
| 客户 | 内部员工 | HNW + family office |
| 优势 | 资金、人才、低成本 | **scale 灵活、不需要 capacity** |

**关键**:**不要做 Renaissance,要做 Renaissance 不愿做的(中等 capacity、中低频、niche)**。

---

## 五、3 个"尖锐问题"回答(00_framework.md §6 承诺)

### Q1:"为什么是你做而不是 DeepMind / FutureHouse / Renaissance / Two Sigma?"

**答**:
- DeepMind / FutureHouse 做**通用 AI 科研**,不做小规模 quant
- Renaissance / Two Sigma **不接受小规模 capacity**(他们 capacity-limited)
- 你做的是**小规模、中低频、AI 加持、单人 / 小团队**的细分市场 —— 他们不愿做
- 你的护城河 = **专注 + 长期数据 + 个人判断 + AI 杠杆**

### Q2:"如果 6 个月没赚到钱,你怎么办?"

**答**:
- Month 6 评估 paper trade Sharpe
- 若 Sharpe < 0.5,**停 live trading**,继续 paper + 学习
- 自有资金本来就是"投入",不依赖短期盈利
- 同时:
  - 接 part-time consulting(AI / Python / 量化)月入 $5-15K
  - 写 blog / Twitter / YouTube,brand building
  - 继续读论文,系统迭代
- **生存到 Month 18 不困难**

### Q3:"5 年后值多少钱?用什么对标?"

**答**:
- **中位预期**:Year 5 公司估值 = AUM × 1-2% + 5×revenue = $30-50M × 1.5% × 7 = $3-5M 公司估值
- **上限**:Year 5 $50-100M AUM,$5-10M revenue,公司估值 $30-50M
- **对标**:**早期 Voloridge(2010-2015 阶段)** 或 **早期 Renaissance(1990s)** 或 **早期 Numerai**

---

## 六、风险与失败模式总结(详见 12)

| 模式 | 概率 | 关键缓解 |
|------|------|--------|
| 策略全部失败 | 40-50% | 从简单成熟策略起步;Plan B = 暂停 |
| 重大回撤 | 25% | 杠杆 ≤ 2x;max DD 25% 硬止损 |
| 找不到客户 | 30% | 早期内容 + 社交;Plan B = 继续 prop |
| 身心崩溃 | 20% | 运动 / 睡眠 / 社交 / mentor |
| 监管 / 法律 | 10% | Year 2 起 lawyer |
| LLM 政策变 | 15% | 多 provider + 本地备份 |
| 竞争对手抢先 | 20% | 长期数据 + niche 化 |
| 算力 / 数据成本 | 10% | Monthly cap;prompt caching |
| 学习闭环不生效 | 40% | 接受 "学习是 nice-to-have" |

**总评**:**这是一个有 risk 但 manageable 的计划**。

---

## 七、社会价值 / 给世界的意义(用户原话)

### 7.1 "为这个世界做有意义的事情"

| 阶段 | 社会价值贡献 |
|------|-----------|
| Year 0-2 | 开源 plugin / Hermes 贡献 |
| Year 3 | 净利 20% → 资助生物 / AI safety 研究 |
| Year 4 | $100-300K 慈善 / 科研 |
| Year 5 | $500K-1M 慈善 / 科研 |
| Year 5+ | 设立 Foundation,长期资助 |

### 7.2 资助方向(参考)

- 罕见病研究(Mission Therapeutics 类)
- 抗生素耐药性(WHO 优先警示)
- AI safety(Anthropic / METR / Apollo)
- 教育(欠发达地区 STEM)
- 开源工具(Hermes / Flue / scientific Python)

### 7.3 学习自:

- Patrick Collison(Stripe + Arc Institute 资助 bio)
- Tobias Lütke(Shopify + 教育)
- Vitalik Buterin(Ethereum + 长寿研究 / pandemic 防控)

**这才是真正的"伟大事业"**:用 AI + 金融杠杆,赚到钱后**有意义地投入**。

---

## 八、立即可执行的第一步(Today / This Week)

### 8.1 今天

1. **接受这份计划**(或修订)
2. 安装 Hermes:`curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash`
3. 设 Anthropic / OpenAI API key
4. 跑 `hermes` 试用

### 8.2 这周

1. 注册 Alpaca paper trading account
2. 注册 Polygon 试用(免费 tier)
3. 写第一个 Hermes plugin:`hermes-broker-alpaca`(简单 API wrapper)
4. 跑第一个 backtest:S&P 500 trend following

### 8.3 这个月

1. 跑通 5 个简单策略 backtest
2. Paper trade 全部
3. 配置 Cron 24/7 跑数据
4. 写第一份 Trade Journal template

### 8.4 这个季度

1. Paper trade Sharpe > 0.5 → Live 小钱 $1K-5K
2. 加 risk engine + alert
3. 写 SSRN 论文 1 篇(简单 strategy review)
4. Curator 跑起来(自动 reflection)

---

## 九、不要做的清单(明确禁忌)

| 禁忌 | 理由 |
|------|------|
| ❌ 不再重做 framework (v7 等) | 已经在 ret_analysis 否决 |
| ❌ 不重启 v6 16 篇文档实施 | 同上 |
| ❌ 不追"AI 自主诺贝尔奖" | 不现实 |
| ❌ 不在 Year 0-1 雇人 | 现金流不允许 |
| ❌ 不投 VC | 量化不适合 VC 模式 |
| ❌ 不公开"高频交易"卖单 | 99% 是诈骗 |
| ❌ 不全仓 / 不杠杆 > 2x in Year 1-2 | 风险管理 |
| ❌ 不承诺客户"年化 60%" | 是 Renaissance 30 年成就 |
| ❌ 不忽视身心健康 | 见失败模式 4 |
| ❌ 不放弃退出策略 | 心理保险 |

---

## 十、签字栏

| 角色 | 签字 | 日期 |
|------|------|------|
| 计划制定者 | Claude (本次分析) | 2026-06-20 |
| 决策者 | 用户 ____________________ | __________ |
| 审阅人(若有)| ____________________ | __________ |

---

## 十一、附录:本计划的"可证伪"承诺

| 承诺 | 证伪条件 |
|------|--------|
| 量化是"系统自我盈利"最佳战场 | 若有人证明 5 年内某领域(eg. 生物 SaaS)能让单人 + AI 赚到 $5M | 
| Hermes 是最佳基础 | 若 Flue / 其他在 2026 年发布更强 Curator + Cron | 
| Year 5 $50M AUM 可达 | 若 Year 2 Sharpe < 1.0 持续 |
| 用户可单人起步 | 若用户身心 / 学习能力不足 |

**这些 metric 必须每 6 月 reviewed**。

---

## 十二、本计划的"哲学根基"

> 用户原话:"**真实的目的是为这个世界做有意义的事情,并且赚足够的钱(为我自己,也为社会提供物质基础)**。"

本计划秉持:

1. **赚钱不是目的,是手段** —— 但没有钱,什么都做不了
2. **"自我学习"不是炫技,是复利的引擎** —— 没有复利,5 年走不下来
3. **聚焦比全栈重要** —— 4 领域同时做,等于一个不做
4. **诚实比 hype 重要** —— 别人 70% 概率失败,你也 70% 概率失败,接受这一点
5. **退出比启动重要** —— 知道何时停 = 知道何时继续
6. **个人 + AI 的杠杆比团队 + 资本的杠杆更可持续**(Year 0-2 阶段)
7. **社会价值不是 PR,是终极目的** —— 净利 20% 长期资助科研 / 教育

---

## 结语:从设计者到行动者

我作为本次分析的执行者,做了一个艰难的转变:

- 从 v1 ~ v6 的"**设计者**"(写文档),到 **global_plan 的 "行动者"**(给具体路径)
- 从"如何造一个 perfect agent framework",到"如何让一个**真实的人**用现有工具赚钱 + 做有意义的事"

这个转变是本计划最大的价值。

**用户 / 你**,在阅读这份计划后,**如果接受**,就开始第一步(§8.1)。
**不接受**,可以修订 / 推翻 / 重做。

但不论如何,**这个世界需要的不是更多 framework,是更多真实做事、有现金流、有社会贡献的人**。

---

> **完。**
>
> 本计划的所有原始数据 / 推断过程在:
> - `global_plan/00_framework.md` ~ `global_plan/12_risks_failure_modes.md`
> - `global_plan/raw/` 原始 HTML / JSON

