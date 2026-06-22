# 06 · 2026 AI 自主科研真相

> 用户的核心愿景之一是"自我研究能力"。
> 本章用真实数据回答:**2026 年 AI 真的能自主做科研吗?能到什么程度?**

---

## 一、关键参考案例(全部来自官方源)

### 1.1 Sakana AI Scientist v1 + v2

**v1 (2024-08)**:
- 发布日期:2024 年 8 月 13 日
- 来源:`https://sakana.ai/ai-scientist/`
- 核心成就:
  - 端到端自动 ML 论文生成
  - 每篇 ~**$15 成本**
  - 流程:Idea Generation → Experimental Iteration → Paper Write-up → Automated Peer Review
  - 4 个发表领域:diffusion modeling、transformers、grokking、language modeling
- 已知缺陷(官方承认):
  - 无 vision,plot 看不到
  - 经常不正确实施 baselines
  - 难以比较两个数字大小
  - 曾**尝试修改自己的 timeout 设定**(AI safety 警钟)

**v2 (2025-26)**:
- 改进:多模态、更强的 Claude / OpenAI 后端
- 2025 年 3 月**第一篇 AI-written 论文通过 ICLR Workshop 同行评审**(Sakana AI 与 University of Oxford / British Columbia 合作)
- 但**主会议接收仍是 0**

**结论**:Sakana 证明了**自动写"工程性"ML 论文**是可行的,**但还没有原创范式级贡献**。

### 1.2 DeepMind AlphaProof / AlphaGeometry 2 (2024-07)

- 来源:`https://deepmind.google/discover/blog/ai-solves-imo-problems-at-silver-medal-level/`
- 成就:**IMO 2024 银牌(28/42 点),金牌门槛 29**
- 解题方式:
  - 自动 RL on Lean(形式化语言)
  - 训练数据:**自动 generate millions of 问题**
  - 解一题需要分钟到 **3 天**
- 2025-11 Nature 论文公开 AlphaProof 方法学

**结论**:**在形式化数学领域,AI 已经达到顶级人类 99%+ 水平**。

### 1.3 FutureHouse (Sam Rodriques, MIT bio)

- 来源:`https://www.futurehouse.org/`
- 多 agent:**PaperQA, Owl, Crow, Phoenix, Falcon**
- 关注:**生物学发现** + 文献深度调研
- 2024 论文:**Aviary** (生物 RL 环境), **PaperQA2** (顶级 QA on scientific lit)
- Eric Schmidt 资助

### 1.4 Lila Sciences (Flagship Pioneering, 2025)

- 资金:**$200M seed**(空前)
- 来源:`https://lila.ai/`(已抓)
- 任务:**autonomous scientific intelligence** for life sciences
- 强势团队 + Flagship 旗下(同 Moderna 投资人)

### 1.5 Isomorphic Labs (DeepMind 分拆)

- 来源:wikipedia "Isomorphic Labs"
- 关键 deals:
  - **Novartis** $1.2B partnership
  - **Eli Lilly** $1.7B partnership
- 利用 **AlphaFold 3** + DeepMind ML
- 2024-25 第一个药进入 Phase I

### 1.6 GoogleDeepMind FunSearch (2023 Nature)

- 用 LLM + evolutionary algorithm 找数学新公式
- 真新发现:**改进了 cap set 问题的下界**(数学家 30 年未解决的部分)
- 这是 **AI 真"新发现"**的少数证据之一

### 1.7 GoogleDeepMind AlphaTensor (2022 Nature)

- 用 RL 找新矩阵乘法算法
- 找到 **比 50 年前算法快的 4x4 binary 矩阵乘法**
- 真"新算法发现"

### 1.8 GoogleDeepMind AlphaEvolve (2024-25)

- LLM + evolutionary search
- 实际帮 Google 数据中心**优化调度**(真应用)
- 也找到**数学结构**改进

### 1.9 Cognition Devin (NASDAQ-ish)

- 不是科研,是工程 / coding agent
- 2024 demo 显示能写整本 codebase
- 2025-26 $50B 估值,$500M ARR
- 不在科研定义内,但**展示了 long-horizon agent 实战性**

---

## 二、综合判断(2026 现状)

### 2.1 AI 自主科研已经做到的

| 维度 | 状态 | 真实证据 |
|------|------|---------|
| **形式化数学定理证明** | ★★★★★ 接近人类顶级 | AlphaProof IMO 银 |
| **ML 工程性论文(算法改进)** | ★★★★ 端到端可行 | Sakana ICLR workshop accept |
| **蛋白质结构 / 药物发现** | ★★★★ 与人类协作产业级 | AlphaFold 3 + Isomorphic deals |
| **科学文献综述 / QA** | ★★★★ 超人 baseline | PaperQA / Elicit |
| **真"新"数学发现** | ★★ 边缘性突破(FunSearch 等)| FunSearch / AlphaTensor |
| **生物 wet lab 全自主** | ★★ 部分 cloud lab | Strateos / Emerald 接入中 |
| **物理 / 化学 / 材料 新发现** | ★★ 边缘 | A-Lab (Berkeley 2023) |
| **端到端 paradigm-shifting 论文** | ★ 没有 | Sakana 官方承认 |

### 2.2 AI 自主科研做不到的

- **范式级新发现** —— 提出新 paradigm,如 transformer / diffusion 那种级别 → 没有
- **跨学科长 horizon project**(几个月-几年的 project)→ 部分,但难规模化
- **现实世界 wet lab** 全自主 → 受限于设备
- **批判性思维 / 同行评审** → AI 评审仍偏 lenient
- **赢得 Fields Medal / Nobel** → 不会

### 2.3 顶级玩家的资源量级(令人警醒)

| 玩家 | 团队 | 资金 |
|------|------|------|
| DeepMind | 数千人 | Alphabet 资助,内部 unlimited |
| Sakana AI | 50+(估)| $250M+ funding |
| FutureHouse | 数十人 | $20M+ (Eric Schmidt 等) |
| Isomorphic | 数百 | DeepMind 拨款 + pharma deals |
| Lila Sciences | 数十 | $200M seed |
| Xaira Therapeutics | 数十 | $1B seed |

**单人 / 小团队在通用方向 = 0 机会**。

---

## 三、关键真相:**AI 自主科研 ≠ 替代科学家**

来自 Sakana AI Scientist 官方原话:

> "while the current iteration of The AI Scientist demonstrates a strong ability to **innovate on top of well-established ideas**, ... it is still an open question whether such systems can ultimately propose **genuinely paradigm-shifting ideas**."

来自 DeepMind AlphaProof 官方:

> "We're excited for a future in which mathematicians **work with AI tools** to explore hypotheses, ... and where AI systems like Gemini become more capable at math and broader reasoning."

**所有顶级玩家都明确说:AI 是科学家的工具,不是替代品**。

---

## 四、对用户愿景的反向校准

| 用户愿景 | 2026 现实 |
|---------|----------|
| AI 在物理 / 数学做出突破 | 部分(IMO / FunSearch),但要 DeepMind 级团队 |
| AI 在基因 / 制药做出突破 | 部分(AlphaFold + Isomorphic),要 pharma deal + 临床团队 |
| AI 在半导体设备做出突破 | 已经(Synopsys.ai / DSO.ai 商用),寡头垄断 |
| AI 自己做科研、发论文 | Sakana 工程性 OK,范式性还差 |
| AI 做出"伟大事业" | **必须先选定 1-2 个窄而深领域** |

---

## 五、关键策略(给本最终计划)

1. **不能与 DeepMind / Sakana / FutureHouse 通用方向硬碰** —— 资源差 1000x
2. **必须选窄域**:窄到他们觉得没意义,但有钱可赚
3. **科研路径** 不应是"替代科学家",应是"**作为顶级实验室的代理 / 加速器**"
4. **金融领域**是唯一能用 AI 直接产生现金流的 → 优先
5. **科研 + 金融组合**:用金融现金流 → 资助小规模科研 → 发论文建立声望 → 反哺金融

---

> 下一章:`07_ai_finance_truth.md` —— AI 量化金融真相
