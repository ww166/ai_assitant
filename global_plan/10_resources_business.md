# 10 · 商业模式 / 资源 / 现实主义

> 工业级商业计划必须答 5 个问题:钱从哪来 / 团队从哪来 / 算力从哪来 / 数据从哪来 / 客户从哪来。
> 本章每条都给数据。

---

## 一、钱从哪来(资本来源)

### 1.1 Year 0-1 自有资金(种子)

| 项 | 金额 |
|---|------|
| Quant trading 启动资金(自有) | $10K-50K |
| 工具 / API 订阅(Polygon / Claude API) | $3K-10K/年 |
| 数据 / 算力(云 GPU 偶尔)| $2K-5K/年 |
| 法律 / 注册(若 LLC)| $1K-3K |
| **Year 1 自有现金需求** | **$15K-70K** |

### 1.2 Year 2-3 私募 / MAS 模式

| 模式 | 资金来源 | 你的提成 |
|------|--------|--------|
| MAS (Managed Account) | 客户自己经纪账户的钱 | 20-30% performance fee + 1-2% mgmt(若加)|
| 美国 RIA + small fund | 客户出 $1-10M | 2% mgmt + 20% performance |
| 中国阳光私募 | 客户出资,牌照成本 ~RMB 30 万 | 同上 |
| 新加坡 VCC / 香港 SFC Type 9 | $50K-200K 设立 | 国际客户友好 |

### 1.3 Year 3-5 机构化

| 阶段 | AUM 目标 | Mgmt fee | Performance | 年税前 |
|------|---------|---------|-----------|--------|
| Year 3 | $5M | 1.5% = $75K | 20%×Sharpe profit | $200-500K |
| Year 4 | $20M | 1.5% = $300K | | $1-2M |
| Year 5 | $50M | 1.5% = $750K | | $3-5M |

**这是 conservative 估算,不包括自有资金本身的回报**。

### 1.4 风险投资?

- **不建议** raise VC for quant trading:
  - VC 要求 100x return,quant fund 不可能
  - VC 要求快速增长,quant 要慢
- **可以** raise VC for AI tools / SaaS(后续 phase)

---

## 二、团队从哪来

### 2.1 Year 0-1:**单人**

- 用户本人 + AI
- 利用 Hermes / Claude Code 等放大产能
- 24/7 系统跑,人 focus on:策略 / 反思 / 风险

### 2.2 Year 2:**1-2 人小团队**

- 加 1 个 quant junior(月薪 $5K-15K 在中国 / 东南亚)或 part-time
- 角色:数据 + backtest + 监控
- 你 focus on:产品 / 客户 / 策略

### 2.3 Year 3-5:**3-10 人**

| 角色 | 数量 | 重点 |
|------|------|------|
| Quant strategy researcher | 1-2 | Alpha 探索 |
| AI engineer | 1 | Hermes / agent 维护 |
| Risk / Ops | 1 | 实盘运维 |
| Sales / Investor relations | 1 | 客户开发 |
| Junior trader | 1-2 | 执行 + 学习 |

### 2.4 注意点

- **不要早招人**:Year 0-1 单人 + AI 是最经济的
- **优先远程**:全球最优秀的人才,在你预算之内的
- **股权 + performance bonus**:留人

---

## 三、算力从哪来

### 3.1 LLM API(主)

| 用途 | 月成本 |
|------|------|
| Claude Sonnet 4.x main(策略研究 / journal)| $200-1000 |
| GPT-5 / Codex(辅助)| $100-500 |
| 本地小模型(Llama / Qwen)做大规模任务 | 0(自购买 GPU)|

### 3.2 数据 / Backtest 计算

- Cloud GPU(A100/H100): 按需 $2-4/hr (Modal / RunPod)
- Local workstation:Year 2 可买 1 台 $5K-20K
- HPC:不需要(quant 不是 LLM training)

### 3.3 本地基础设施

- 高性能笔记本($3K-5K)
- 多显示器
- 稳定网络

**Year 1 算力预算**:$3K-15K
**Year 3 算力预算**:$30K-100K

---

## 四、数据从哪来

### 4.1 免费数据

- yfinance / Yahoo Finance(美股日线,免费)
- Quandl(部分免费)
- SEC EDGAR(财报 全免费)
- arXiv / SSRN(论文 全免费)
- FRED(macro 全免费)
- on-chain data(crypto,DeFiLlama 等免费)

### 4.2 付费数据(必要时)

| 数据源 | 月费 | 用途 |
|--------|------|------|
| Polygon | $200-1000 | 美股 + 期权 |
| Tiingo | $30 | 廉价美股 |
| Refinitiv / FactSet | $1000+ | 专业(后期) |
| FinancialModelingPrep | $20-200 | 财务数据 |
| Alpha Vantage | $50-200 | 替代 |
| QuiverQuant | $50 | alternative data |
| BlockHeight / Glassnode | $30-300 | crypto on-chain |

### 4.3 自有数据(关键护城河)

- 自己的 trade journal(每笔交易思路 + 结果)
- 自己的 reflection / belief store
- 自己的 backtest result library(可数千 strategies)
- 这是**别人没有**的,真正护城河

---

## 五、客户从哪来(Year 2+)

### 5.1 三类客户

| 类型 | 找法 | 目标 |
|------|------|------|
| **High-net-worth individuals (HNW)** | 个人网络、SNS 影响力、量化论坛 | $100K-2M per client |
| **Family offices** | 介绍 / 数据呈现 | $5-20M per client |
| **Institutional**(Year 3+ )| 通过 prime broker / sales | $20-100M per client |

### 5.2 客户开发顺序

1. **Year 0-1**:不接客户,跑 track record
2. **Year 2 Q3-Q4**:首 1-3 HNW(朋友 / 圈子)$200K-1M total
3. **Year 3**:首 family office,total $5M
4. **Year 4-5**:institutional $20-100M

### 5.3 必要条件

- **18-36 月真实 track record**(audited preferred)
- **Sharpe > 1.5** 经过实盘
- **Max DD < 25%**
- **法律结构**(MAS / RIA / 私募)
- **风控文档** + 投资协议

---

## 六、社会价值 / 给世界的意义(用户原话)

用户原话:"为这个世界做有意义的事情"。

### 6.1 量化金融能"做有意义的事"吗?

**反对方观点**:
- 量化只是 zero-sum game,没创造价值
- HF / quant 加剧不平等

**支持方观点**:
- 量化基金提供市场流动性(降低交易成本)
- 价格发现(让股价更准确反映真实价值)
- 提供养老金 / 大学 endowment 投资工具

### 6.2 利用 Cash Engine 资助"有意义的事"(关键!)

我建议:
1. **每年净利的 20-30%** 投入 **真正的科研 / 慈善**
2. 选择:
   - 资助生物科研(罕见病、抗生素抗药性)
   - 资助 AI safety 研究
   - 资助开源工具
   - 资助教育(尤其欠发达地区)
3. 这是 **Patrick Collison / Tobias Lütke / Vitalik / SBF(警示)** 等模式的精神继承

### 6.3 这才是真正的"伟大事业"

不是"AI 自己做诺贝尔奖",而是"**用 AI 赚到钱,投入有意义的科研 / 教育**"。

**这个组合**(挣钱 + 给世界)比"AI 自主科学家"现实 100×,而且**社会价值真实**。

---

## 七、本章总结

| 维度 | Year 1 | Year 3 | Year 5 |
|------|-------|--------|--------|
| 自有现金 | $15-70K | $200K-1M | $2-5M |
| 团队 | 1 | 2-3 | 5-10 |
| 算力 | $3-15K | $30-100K | $100-300K |
| 客户 AUM | 0 | $5M | $50M |
| 你年税前 | -$5-30K(投入)| $200-500K | $3-5M |
| **慈善 / 科研捐赠** | $0 | $50-100K | $500K-1M |

---

> 下一章:`11_5year_roadmap.md` —— 5 年路线图
