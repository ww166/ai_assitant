# 12 · 9 种主要失败模式 + 缓解策略 + Plan B/C

> 一个工业级商业计划必须**直面失败**。本章列 9 种失败模式 + 概率估算 + 缓解 + 退出策略。

---

## 失败模式 1:**策略全部失败 / Sharpe < 0**

### 概率:**40-50%**(行业现实)

### 表现
- Year 1 paper trade Sharpe < 0.5
- 持续 3-6 月找不到 alpha
- 所有 backtest 在 live 上失效(典型 overfit)

### 诊断
- 数据 leak(future leak)
- Survivorship bias
- 没考虑 commission / slippage
- regime change

### 缓解
- 严格 walk-forward
- 真实 commission / slippage 模型
- **从公开成熟策略起步**(eg. trend-following, BTC long-only, S&P 500 dividends)
- 多市场 / 多时间尺度

### Plan B(若 Year 1 失败):
- **暂停 live trading**
- 切换到 Numerai 模型提交(无门槛)
- 同时找日常工作 / 咨询维持生计
- 6 月后再评估是否继续

---

## 失败模式 2:**Year 1-2 重大回撤(> -40%)**

### 概率:**25%**

### 表现
- 黑天鹅(2020-03 COVID / 2022 LUNA / 2024 Yen carry crash)
- 杠杆爆仓
- 单一策略集中失败

### 诊断
- 风险管理弱
- 杠杆过大
- 多策略相关性 actually high

### 缓解
- **杠杆 ≤ 2x** 在 Year 1-2
- Max DD stop:**触发 -25%** 立即停止所有策略 + 复盘
- Multi-strategy 真实相关性监控(滚动 corr)
- 永远保留 30%+ 现金 buffer
- Crisis playbook:遇到 VIX > 40 / 单日 > 5% 跌,**全部 flat**

### Plan B:
- 如果亏 40-60%,继续(但要重构)
- 如果亏 60%+,**暂停**,反思 6-12 月,可能放弃
- 至少留 30% 资本生活

---

## 失败模式 3:**找不到客户 / AUM 卡住**

### 概率:**30%**

### 表现
- Year 3 自有钱 $2-5M 表现好,但**没人找你管理**
- HNW / family office 怀疑你的能力
- 缺销售网络

### 诊断
- 没有 track record(audited)
- 没有 brand
- 没有圈子
- 没有 sales 能力

### 缓解
- Year 0-2 持续公开内容(SSRN / Twitter / blog)
- Year 2 起加入量化 community(Quantopian successor、Numerai Discord 等)
- 找 1 个 sales partner(给股权)
- 准备 audited track record(花点钱)

### Plan B:
- 继续 prop 自有(scale 慢)
- 转向 **第二曲线**(SaaS / 工具 / 咨询)

---

## 失败模式 4:**身心崩溃(心理 / 健康 / 关系)**

### 概率:**20%**(被低估)

### 表现
- Year 1-3 持续高压
- 失眠 / 焦虑 / 抑郁
- 家庭 / 关系破裂
- 完全放弃

### 诊断
- 量化交易者 burnout 极常见
- 孤独工作
- 钱起伏 → 情绪起伏

### 缓解
- **运动**(每周 3+ 次)
- **睡眠**(7+ 小时)
- **社交**(至少 1 周 1 次)
- **明确边界**(eg. 周末不看 PnL)
- 找 mentor(其他 quant)
- 必要时心理咨询

### Plan B:
- 短期 1-3 月停顿
- 重新评估目标(不一定要做大,做小也行)

---

## 失败模式 5:**监管 / 法律问题**

### 概率:**10%**

### 表现
- 美国 SEC 调查(若 AUM 大且不合规)
- 中国监管不允许你做这类业务
- 税务问题

### 诊断
- 不懂法律
- 不肯花 lawyer 钱

### 缓解
- Year 0-1 学法律(看书 / 顾问 1-2 次)
- Year 2 起 retain 一个 securities lawyer
- 选合规辖区(新加坡 / 美国 / 香港 / 开曼)
- 早做正规结构

### Plan B:
- 切换辖区
- 退到只管自有钱

---

## 失败模式 6:**LLM / Anthropic / OpenAI 政策变化**

### 概率:**15%**

### 表现
- API 价格上涨 10x
- 模型质量下降
- 政策禁止 trading 用途(eg. Anthropic 现在已有部分限制)

### 诊断
- 完全依赖 1-2 个 LLM provider

### 缓解
- 多 provider(Anthropic + OpenAI + Google + 开源 Qwen/Llama)
- **关键策略不依赖最新 LLM**
- 储备本地 GPU,关键时刻可切本地
- 重要数据 / 知识不在 LLM context 中,在本地 DB

### Plan B:
- 切换到本地 LLM(Qwen 3 等)
- 性能可能差 20-30%,但仍然能用

---

## 失败模式 7:**竞争对手用同样思路抢先**

### 概率:**20%**

### 表现
- 别人用 Hermes / Claude 也做了类似的事
- alpha 减弱

### 诊断
- 没护城河

### 缓解
- 真护城河是**长期数据**(自己的 trade journal + reflection)
- 真护城河是**专注 + 时间**
- 真护城河是**特定窄市场**(不要跟主流硬碰)
- 持续学习,迭代速度 > 对手

### Plan B:
- 不断 niche 化
- 转向 underserved 市场

---

## 失败模式 8:**算力 / 数据成本失控**

### 概率:**10%**

### 表现
- LLM API 月费从 $500 涨到 $5000
- 数据 + cloud 月费从 $200 涨到 $2000
- 现金流不够

### 缓解
- 每月 cost cap + monitor
- 用本地 + cheap API + caching(prompt caching 节省 90%)
- 数据优先用免费

---

## 失败模式 9:**找不到"自我学习"真正生效**

### 概率:**40%**(技术上不确定)

### 表现
- Year 1-2 学习闭环跑了,但**任务效率没有上升**(KR-L1 失败)
- Curator skills 数量上涨,但**没有降低成本 / 提升 Sharpe**

### 诊断
- "学习"是个 open research question
- LLM-based learning loop 在生产中验证有限

### 缓解
- 不依赖于"学习",**手动改进**也接受
- Hermes Curator 即使不是真"学习",**整理 skill 也有价值**
- 接受:学习是 nice-to-have,不是 must-have

### Plan B:
- 即使没有学习闭环,只要 Cash Engine 工作,业务还是能跑

---

## 综合失败概率估算(Monte Carlo 直觉版)

| 状态 | Year 5 概率 |
|------|-----------|
| **大成功**(AUM $50M+,年税前 $5M+) | **5-10%** |
| 中等成功(AUM $5-20M,年税前 $500K-2M) | **20-30%** |
| 小成功(自有 $1-5M,年税前 $100-500K) | **25-35%** |
| **持平 / 微亏**(回到自有原始,或亏 -30%) | **25-30%** |
| **重大失败**(亏 > -50%,放弃) | **10-15%** |

**期望值**:**中等-小成功** 是最可能结果。

这与 startup 失败率类似(90% startup fail,但成功的可观)。

---

## 退出策略(Exit Strategy)

### 退出策略 A(Year 5+ 大成功):**继续做大**
- 目标 $500M+ AUM
- 商业模式 → 全球性 quant fund

### 退出策略 B(Year 5 中等成功):**卖给更大 fund**
- 把 strategies + track record + 团队 卖给 institutional fund
- 估值 ~ 5-10× revenue 或 1-2% AUM
- $2M AUM × 1.5% mgmt × 5 = exit ~$1.5-3M

### 退出策略 C(Year 3-5 失败):**Pivot**
- 切换到 SaaS / 咨询 / 教育
- 用积累的知识做新东西

### 退出策略 D(Year 1-2 早期失败):**回归正常 career**
- 接受失败
- 用积累的 quant + AI 知识找工作
- 大厂(AI / quant / fintech) $300K-1M 年薪不难

**重要**:**有退出 = 心理保险**。

---

## 关键心法(本章最后一条)

> "**计划是计划,生命是生命**"。
>
> 这份路线图不是承诺,是地图。
> 实际走会偏离;Plan B/C 是为偏离准备。
> 关键是**保持光学透视**:每 6 月退一步看大局,需要时勇敢转向。

---

> 下一章(最终):`13_MASTER_PLAN.md` —— 工业级最终商业计划
