# 01 · 3 能力的可测拆解

> 用户提出的 3 能力(自我盈利 / 自我研究 / 自我学习)是抽象目标。
> 本文把它们拆为**可观测、可测量、可证伪**的具体功能,作为后续设计的输入。

---

## 一、为什么必须拆解?

抽象目标无法被验证。"系统能自我学习"是描述,不是规范。本文用 **OKR-style** 拆解:每能力 = **N 个 KR(关键结果)**,每 KR 有**度量 + 目标值 + 时间窗口**。

参考方法论:
- Andy Grove "High Output Management" 的目标分解法
- Anthropic "Claude Code" 的能力评测做法(SWE-bench / Workspace evals)
- DeepMind AlphaProof 的具体目标("IMO silver-level" 是可验证的)

---

## 二、能力 1:自我盈利(Self-Profitability)

### 2.1 定义

> 系统**独立产生现金流**,不依赖人力服务时间;盈利速度可加速;盈利来源**可审计、可重复**。

**反例**:
- ❌ "我用系统做咨询" → 这是人卖时间,不是系统盈利
- ❌ "系统帮人写代码,我收 SaaS 订阅" → 这是 SaaS 公司,系统只是工具

**正例**:
- ✅ 系统运营量化策略,每月产生 $X 收益(资产管理)
- ✅ 系统生成专利 / 论文 / 数据集,出售给企业(IP licensing)
- ✅ 系统提供"研究服务",企业按 API call 计费(API 商业)
- ✅ 系统投资 / 持有股票,资本收益(资本运营)

### 2.2 关键结果(KR)

| KR | 度量 | Year 1 目标 | Year 3 | Year 5 |
|----|------|-----------|--------|--------|
| KR-P1 现金流持续性 | 月度净现金流(USD)| > $5K/月 | > $200K/月 | > $5M/月 |
| KR-P2 自动化程度 | 系统决策占比 / 人工干预占比 | 20% / 80% | 70% / 30% | 95% / 5% |
| KR-P3 收入来源多样性 | 独立收入流数 | 1-2 | 3-5 | 5+ |
| KR-P4 单位经济模型 | 单笔决策的边际利润 | > 0 | > $100 | > $10K |
| KR-P5 资金安全 | 重大回撤次数 / 年 | ≤ 2 次 -10% | ≤ 1 次 -20% | ≤ 1 次 -30% |

### 2.3 真实参照(2026 年现状)

| 系统 / 公司 | 自我盈利水平 | 来源 |
|------------|--------------|------|
| Renaissance Medallion Fund | $130B AUM (2021),据传年化 ~66% gross | wikipedia: "Renaissance Technologies" |
| Two Sigma | $58B AUM (2024-25) | wikipedia: "Two Sigma" |
| Citadel Securities | 做市,2023 年 $7.4B 净利 | 公开报道 |
| Numerai | 加密代币激励的对冲基金 (~$500M AUM) | numer.ai |
| Cognition (Devin) | $50B 估值,$500M ARR(2025-2026)| 公开新闻 |
| Anthropic | $5B+ ARR(2025) | 公开报道 |

**关键洞察**:
- **量化基金是少数"系统自我盈利"已大规模实现的领域** —— 但只有顶级人才能进入(Simons / Brown / Mercer 都是数学家 / 计算语言学家)
- **AI 公司 → SaaS / API → 间接盈利** —— 不是"系统自我盈利",是"系统作为产品销售"
- **没有任何已知公司**让 AI 系统自主炒股 + 自主科研 + 自主开发产品 → **新蓝海**或**死亡区**

---

## 三、能力 2:自我研究(Self-Research)

### 3.1 定义

> 系统**端到端**完成科研:提问 → 文献调研 → 假设 → 设计实验 → 跑实验 → 分析 → 写论文 → 投稿 / 申请专利。

**反例**:
- ❌ Claude Code 修 bug → 这是工程,不是科研(不产生新知识)
- ❌ Claude 帮我读论文做 summary → 这是辅助,不是端到端

**正例**:
- ✅ Sakana AI Scientist 全自动写 ML 论文 → 接近,但"刚被 ICLR 接受"是 2024 年事件
- ✅ DeepMind AlphaProof 解决 IMO 题 → 单一任务,不端到端
- ✅ FutureHouse multi-agent biology research → 端到端,但有人类 in loop

### 3.2 关键结果(KR)

| KR | 度量 | Year 1 | Year 3 | Year 5 |
|----|------|-------|-------|-------|
| KR-R1 论文产出 | arxiv / 同行评审通过的论文数 | 1-2 | 5-10 | 20+ |
| KR-R2 论文质量 | h-index 引用,或 conference acceptance | arxiv | 二线会议(ICLR workshop) | 一线(NeurIPS/ICLR main, Nature 子刊) |
| KR-R3 真新发现 | 系统提出且被人类验证的新假设 | 0-1 | 3-5 | 10+ |
| KR-R4 专利 | 已提交 / 已获批 | 0 / 0 | 3-5 / 1-2 | 10+ / 5+ |
| KR-R5 单论文成本 | USD | < $1K | < $500 | < $100 |
| KR-R6 端到端自主率 | 0%(全人工) → 100%(全自主) | 30% | 60% | 85% |

### 3.3 真实参照(2026 年现状)

| 系统 | 完成程度 | 论文 / 成果 | 来源 |
|------|---------|-----------|------|
| Sakana AI Scientist v1 | 自动 ML 论文生成,每篇 ~$15 | "Weak Accept" 标准 | sakana.ai/ai-scientist (2024-08) |
| Sakana AI Scientist v2 | 改进版,2025-26 | 第一篇通过同行评审的 AI-written paper(ICLR workshop)| 公开新闻 |
| DeepMind AlphaProof | IMO 银牌(28/42)2024 | Nature 论文 (2025-11) | deepmind.google/blog (2024-07) |
| DeepMind AlphaGeometry 2 | IMO geometry 19 秒解 | Nature | 同上 |
| FutureHouse (Sam Rodriques) | 多 agent 生物科研 | PaperQA / Owl / Crow / Phoenix / Falcon | futurehouse.org |
| Isomorphic Labs (DeepMind 分拆) | AlphaFold + drug discovery | 与 Novartis ($1.2B deal) / Eli Lilly ($1.7B deal) | wikipedia |
| Lila Sciences (2025) | autonomous scientific intelligence | $200M seed,Flagship Pioneering 旗下 | lila.ai |

**关键洞察**:
- **AI 自主科研在 ML / 数学 / 蛋白质 / 药物筛选 上已经出现部分突破**
- **但端到端、新发现、且经济上可行** 还**没有**任何公司公开宣称做到
- **顶级玩家**(DeepMind / Sakana / FutureHouse / Lila)有十亿美元支持 → 单人 / 小团队**不可能在通用方向上竞争**
- **唯一可行路径**:垂直深耕 → 选 1-2 个**狭窄而有钱**的子领域

---

## 四、能力 3:自我学习(Self-Learning)

### 4.1 定义

> 系统**从经验改进自己**:策略 / 工具 / 认知 / 模型。
> 反馈来源:任务结果、用户反馈、环境信号、自我反思。

**反例**:
- ❌ "用户在 ChatGPT 上多用,Anthropic 拿到数据 fine-tune" → 这是模型层学习,不是系统层
- ❌ "RAG 上加新文档" → 这是知识库扩展,不是学习

**正例**:
- ✅ Hermes Curator + agent-curated skill → 系统自动提炼新 skill
- ✅ AlphaZero self-play → 经典自学(但不是 LLM-based)
- ✅ Voyager Minecraft → skill library 增长
- ✅ AlphaProof → 自动证 millions of 问题,自我训练

### 4.2 关键结果(KR)

| KR | 度量 | Year 1 | Year 3 | Year 5 |
|----|------|-------|-------|-------|
| KR-L1 重复任务效率提升 | 第 N 次 vs 第 1 次的成本 | -20% | -50% | -80% |
| KR-L2 新技能涌现 | 系统自动生成 + 验证有效的 skill 数 / 月 | 1 | 10 | 100 |
| KR-L3 失败恢复 | 同类错误第 2 次发生概率 | 60% | 20% | 5% |
| KR-L4 跨域迁移 | 在 A 域学到的知识用于 B 域(成功率) | 0% | 30% | 60% |
| KR-L5 模型权重改进 | 是否需要 fine-tune(0/1)、频率 | 0 | 季度 1 次 | 月度 1 次 |

### 4.3 真实参照

| 系统 | 自学能力 | 数据 |
|------|---------|------|
| AlphaZero / AlphaProof | self-play / 自动 generate 训练数据 | DeepMind |
| Voyager (Wang et al, 2023) | Minecraft skill library 3.3× 物品 | arxiv |
| Hermes Curator | agent-curated skill + 备份 / 回滚 | NousResearch/hermes-agent |
| Reflexion (Shinn et al, 2023) | linguistic feedback → 91% HumanEval | arxiv |
| Self-Refine (Madaan et al, 2023) | iterative refinement → +20% absolute | arxiv |

**关键洞察**:
- **LLM 单次输出 + 反思** 的自学已被 Reflexion / Self-Refine 等论文验证有效
- **真正"权重更新"的自学** 仍受限于:**算力成本**(fine-tune 一次 Sonnet 级模型 > $1M)
- **不更新权重的"经验学习"**(skill / memory / belief 累积)是务实路径
- **顶级 self-play**(AlphaZero 类)需要清晰 reward signal —— 科研 / 商业领域 reward 极嘈杂

---

## 五、3 能力的相互依赖关系

```
                    自我研究
                    (产生新 IP)
                      ↑
                      │ 新策略 / 新工具
                      │
                  自我学习  ─────→ 自我盈利
                  (内化)         (现金流)
                      ↑              │
                      │              │ 算力 / 数据 / 反馈 资金
                      └──────────────┘
```

- **自我盈利** 产生资金 → 算力 / 数据 / 招人 → 自我研究 / 自我学习 投入加大
- **自我研究** 产生新 IP → 商业化 → 自我盈利
- **自我学习** 让前两者**复利** —— 没有学习,前两者都是停滞的

**关键判断**:**自我学习是 3 能力中最难也最重要的**。

---

## 六、对系统的"硬性必备"功能

从 3 能力反推,系统必须具备:

### 6.1 必备能力 A:Sandboxed Code Execution(沙箱代码执行)

为了"研究 + 学习",系统必须能写代码、跑代码、看结果、改代码。
- ✅ Claude Code / Hermes / Flue 都有
- ⚠️ 量化场景需要"安全沙箱 + 真实金融数据接入"

### 6.2 必备能力 B:Long-running, Async, Durable(长跑 / 异步 / 持久)

科研一次 run 可能跑 1-30 天。系统必须能:
- 后台 long-run,中断后恢复
- Cron / Schedule
- Checkpoint / Replay
- ✅ Hermes Cron + Flue Workflow durability 部分实现

### 6.3 必备能力 C:Multi-Agent + Delegation(多 agent + 委派)

科研需要多角色协作(planner / experimenter / writer / reviewer)。
- ✅ Hermes / Flue 都部分支持
- ⚠️ 真正的"orchestrator + workers + critic"成熟度不高

### 6.4 必备能力 D:Memory + Learning Loop(记忆 + 学习循环)

- ✅ Hermes Curator 最成熟
- ❌ 没有任何系统做"权重级自学" —— 都是 in-context

### 6.5 必备能力 E:外部世界交互

| 领域 | 必备外部 API / 设备 |
|------|-----------|
| 量化 | Interactive Brokers / Alpaca / Binance API、市场数据(Polygon/Refinitiv) |
| 生物 | "云实验室"(Strateos / Emerald Cloud Lab)、UniProt / PDB |
| 物理 | Wolfram / 仿真器、HPC 集群 |
| 数学 | Lean / Coq / Mathematica |
| 半导体 EDA | Cadence / Synopsys 工具链(企业 license) |

---

## 七、本章关键判断(留给后续章节)

1. **3 能力中,只有"自我学习"和"自我研究"在 2026 年是真前沿**(自我盈利在量化领域已 30 年)
2. **"端到端"和"真新发现"是 2026 年 AI 自主科研的瓶颈**(Sakana / DeepMind / FutureHouse / Lila 都还在 demo 阶段)
3. **单人 / 小团队不能与 DeepMind / FutureHouse 通用方向竞争** —— 必须找**他们不愿做的窄而深领域**
4. **金融市场是唯一"系统自我盈利已成熟"的领域** —— 也是最难进的(顶级人才壁垒 + 资金壁垒)
5. **系统能力必备 A-E 已经部分被 Hermes/Flue 提供** —— 重点是 "**领域接入 + 学习循环 + 商业化**"

---

> 下一章:`02_semiconductor.md` ~ `05_finance.md` —— 4 领域逐个调研
