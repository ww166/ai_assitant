# 04 · 数学 / 物理科研领域调研

> 用户原话:"物理 数学的科研"。

---

## 一、市场规模(直接 ROI 视角)

**重要警告**:**纯数学 / 物理基础研究本身是 0 收入** —— 大学 / 研究院靠政府 funding。

但**间接 ROI** 巨大:
- 通用 LLM 在数学 / reasoning 的提升 → AI 模型公司估值(Anthropic / OpenAI 万亿估值的核心)
- **数学是 AI 能力的关键基准**(MATH / IMO / GSM8K 等)
- 物理仿真 → 工业控制 / energy / climate

| 子领域 | 经济关联 |
|--------|---------|
| **理论数学** | 0 直接收入,但 LLM reasoning training 必备 |
| **应用数学**(优化 / 控制)| 工业控制 / 物流 / 金融 |
| **物理仿真** | $20B+ 市场(Ansys / Comsol / Cadence)|
| **气候 / weather** | NVIDIA Earth-2、DeepMind GraphCast |
| **量子计算** | $50B-100B 长期市场,IBM/IonQ/PsiQuantum |
| **核聚变 / 能源** | Commonwealth Fusion / Helion 等 |

---

## 二、AI 在该领域的真实玩家

### 2.1 数学 / 定理证明

| 系统 | 成就 | 时间 |
|------|------|------|
| **DeepMind AlphaProof** | IMO 银牌 (28/42),Nature 2025-11 | 2024 |
| **DeepMind AlphaGeometry 2** | IMO geometry 19 秒解 | 2024 |
| **OpenAI o1 / o3** | AIME / MATH benchmark 接近满分 | 2024-25 |
| **Anthropic Claude 4.x** | reasoning + math | 2025-26 |
| **Lean Mathlib 社区** | 数学库 + 形式化证明,自动化中 | 持续 |
| **Terence Tao + Claude / GPT** | 顶级数学家公开用 AI 辅助 | 2024-25 |
| **Sergei Gukov 等用 AI 做 knot theory** | 真实数学发现 | 2024 |
| **GoogleDeepMind FunSearch** | 用 LLM + evolutionary search 找数学新公式 | 2023 Nature |

### 2.2 物理 / 仿真

| 系统 | 应用 |
|------|------|
| NVIDIA Earth-2 / Modulus | 气候、CFD 仿真 |
| DeepMind GraphCast | 全球天气预报,beat 传统模型 |
| Anthropic / OpenAI 物理推理 | 部分基准 |
| Commonwealth Fusion + AI | 等离子体控制 |
| **DeepMind Tokamak control** (2022 Nature) | 用 RL 控制 tokamak |
| **CERN AI 项目**(粒子识别)| 已部署 |

### 2.3 自动化论文发现

- **GoogleDeepMind AlphaEvolve** (2024-25):用 LLM + evolutionary alg 找算法
- **Sakana AI Scientist** (2024-26):ML 领域,接近物理 / 数学方向
- **AlphaTensor** (Nature 2022):自动找新矩阵乘法算法

---

## 三、护城河 / 进入壁垒

| 维度 | 数学 / 物理 |
|------|----------|
| **算力** | 大,但比 LLM 训练小 |
| **专家** | 顶级数学 / 物理 PhD,稀缺 |
| **发表门槛** | Nature / Science / Annals of Math 极高 |
| **基础设施** | Lean / Coq / Mathematica / Wolfram 已成熟 |
| **变现** | **极弱** —— 数学论文不能直接卖钱;物理仿真要工业客户 |

**关键残酷事实**:**数学物理是"声望经济"** —— 顶级成就 → 学术声望 → 间接经济价值(招聘 / 投资 / 咨询)。

---

## 四、单人 / 小团队可行路径

### 4.1 ❌ 不可行

- 在通用 mathematical reasoning 与 DeepMind / OpenAI 竞争 → 算力 / 人才差距太大
- 做"AI 数学家"通用产品 → 没人付钱
- 自己发 Nature 顶刊 → 没团队 / 没研究网络 / 没博士头衔(很难)

### 4.2 ✅ 可能可行的窄点

| 路径 | 难度 | 价值 | 时间窗 |
|------|------|------|--------|
| **垂直应用领域的 AI 仿真 SaaS**(eg. EM 仿真 / 半导体 device modeling)| 中-高 | $1-10M | 2-3 年 |
| **Lean / Coq 形式化证明辅助工具** | 中 | 小,但学术影响 | 立即 |
| **垂直数学问题**(eg. NP / SAT / 组合优化)解题器 | 中 | $1-5M | 立即 |
| **arXiv mining + insight generation**(自动找 connections)| 低-中 | $0.5-3M | 立即 |
| **物理仿真 plugin** for Cadence / Ansys | 高 | $5-50M | 长期 |
| **AI for 量子计算 / 错码纠正** | 高 | $10-100M | 3-5 年 |
| **AI for 核聚变 等离子体控制** | 高 | $10-100M | 3-5 年 |

### 4.3 关键启示

- **数学物理科研直接变现极难**,但是**"自我研究"能力的最高展示舞台** —— 一篇 Nature 改变命运
- **现实路径**:挑一个**有工业应用**的物理 / 数学问题(eg. 优化、控制、气候、量子),做出 SaaS

---

## 五、本章结论

| 问题 | 答案 |
|------|------|
| 该领域市场大? | 不直接;间接巨大(AI 能力训练) |
| AI 已经介入? | 顶级玩家全部进入(DeepMind / OpenAI / Anthropic) |
| 自我盈利可行? | ❌ 直接不可行;⚠️ 间接(咨询、招聘、应用)| 
| 自我研究可行? | ✅ 这是 AI 自主科研的**最佳展示场**(论文 / Nature) |
| 单人 / 小团队进入? | ⚠️ 通用方向无机会;特定数学 / 物理问题有 |
| 窄点机会? | 应用物理仿真、形式化证明工具、领域专门求解器 |
| **推荐优先级** | **中低**(展示价值高,变现差)|

---

> 下一章:`05_finance.md`(关键 — 这是唯一"自我盈利"成熟领域)
