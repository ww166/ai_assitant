# 03 · 基因 / 制药领域调研

> 用户原话:"基因、制药"。

---

## 一、市场规模

| 子领域 | 规模 (2024-2025) | 来源 |
|--------|---------------|------|
| 全球制药 | $1.6T (2024) | IQVIA / Statista |
| 全球生物制药 | $480B (2024) | Evaluate Pharma |
| 全球 drug discovery 软件 | ~$3.5B | Pharmaceutical Research and Manufacturers report |
| AI in drug discovery | $1.5B (2024) → $7-9B (2030 估)| 多份报告 |
| Gene therapy | $7B (2024) → $40B (2030) | Grand View |
| CRISPR / Gene editing | $4B (2024) → $20B (2030) | 同上 |

---

## 二、AI 在该领域的真实玩家

### 2.1 顶级 AI 药企

| 公司 | 估值 / 资金 | 关键成就 | 来源 |
|------|----------|---------|------|
| **Isomorphic Labs** (DeepMind 分拆 2021) | $40M+ funding,与 Novartis $1.2B + Eli Lilly $1.7B deals | AlphaFold 3 + 商业 partnership | wikipedia: Isomorphic Labs |
| **Recursion Pharmaceuticals** (NASDAQ: RXRX) | 2021 IPO,市值 $1.5-3B (2025 波动) | Phenomics + AI,2023 Merck $30M deal | recursion.com / wiki |
| **Insitro** | $440M Series C (2023) | Eric Topol founded,与 Gilead / BMS 合作 | 公开 |
| **Insilico Medicine** | $500M+ funding | INS018_055(IPF 药),全球首个**AI 设计的临床 II 期药** | 公开 |
| **Genesis Therapeutics** | $200M | Andreessen Horowitz / Eli Lilly | 公开 |
| **Atomwise** | $200M+ | 已和多家 pharma 合作 | 公开 |
| **Schrödinger** (NASDAQ: SDGR) | 2020 IPO,2024 营收 $200M+ | 老牌物理化学软件 + AI 转型 | sdgr.com |
| **Xaira Therapeutics** (2024 新) | $1B seed!ARCH Venture | David Baker (诺贝尔化学奖 2024) 联合创办 | 公开新闻 |
| **Lila Sciences** (2025 新) | $200M seed,Flagship Pioneering | "Autonomous Scientific Intelligence",生命科学 | lila.ai |

### 2.2 FutureHouse

- Sam Rodriques (生物学家) 创办
- Eric Schmidt $20M+ 资助
- 产品:**PaperQA, Owl, Crow, Phoenix, Falcon** — 多 agent for biology research
- 开源 + 工具优先
- 目标:**100x 加速生物学发现**

### 2.3 顶级实际成果

- **AlphaFold 3** (DeepMind 2024):预测蛋白质 + DNA/RNA/ligand 相互作用,**Nature 论文**
- **Isomorphic + Novartis** 已 designed in Phase I 临床试验候选
- **Recursion** 与 Roche / Bayer / Merck 等多家 deals,但**尚无临床上市药**
- **Insilico INS018_055**:**全球第一个由 AI 设计的进入临床 II 期的药**(2024),针对 IPF
- **David Baker 团队**(Xaira/Univ Washington):2024 Nobel Chemistry "for computational protein design"

---

## 三、护城河 / 进入壁垒

| 维度 | 壁垒 |
|------|------|
| **临床试验** | Phase I 约 $5-20M;Phase III 可达 $100M+ |
| **监管** | FDA 审批 1-3 年 |
| **wet lab** | 真正实验需要实验室设备,云实验室(Strateos / Emerald Cloud Lab)只能小规模 |
| **数据** | 高质量临床数据 / phenomics 数据成本高,有些专有 |
| **学术信誉** | 论文 / Nature / Science / Cell 是必备硬通货 |
| **专家壁垒** | 计算生物学家 + 湿实验家 + 临床医生 协作 |

**结论**:**药品开发是"豪门玩家"游戏**。但**早期发现**(target identification / lead generation / structural biology)** AI 已实质参与**。

---

## 四、单人 / 小团队可行路径

### 4.1 ❌ 不可行

- 自己做药,推进临床 → 数十亿,不可能
- 做 next-AlphaFold → DeepMind/David Baker 团队都做了,没机会
- 通用蛋白质设计 → Xaira / Generate Biomedicines 等已占位

### 4.2 ✅ 可能可行的窄点

| 路径 | 难度 | 收入 | 时间窗 |
|------|------|------|--------|
| **AI literature mining for pharma** (类 PaperQA 商业版) | 中 | $1-10M | 立即 |
| **CRO 加速工具**:帮临床前 / 临床公司做 AI 辅助 | 中-高 | $5-50M | 2-3 年 |
| **特定病种**(罕见病 / 极小市场)AI 药物发现 | 高 | 长期百亿,但 7-10 年 | 长期 |
| **Bioinformatics SaaS** | 中 | $1-5M | 立即 |
| **AI for clinical trial design / enrollment** | 中-高 | $5-20M | 2-3 年 |
| **基因编辑 target 选择** AI 顾问 | 高 | $10-100M | 长期 |
| **学术合作 → publishing → 影响力** | 低 | 不直接 | 立即 |

### 4.3 关键启示

- **小团队最有机会的领域:bioinformatics + literature mining + experimental design** —— 这些可以做 SaaS / 服务
- **真正"自主科研系统"** 在生物领域 **是 FutureHouse / Lila / Xaira 等正在做的**
- **如果走药物开发,必须找 pharma 合作** —— 否则烧光 funding

---

## 五、本章结论

| 问题 | 答案 |
|------|------|
| 该领域市场大? | 巨大。制药 $1.6T,AI 药物发现 $1.5B → $7-9B |
| AI 已经介入? | 极度活跃,顶级玩家全部进入 |
| 自我盈利可行? | ⚠️ 短期 SaaS / 服务可行;真正 drug royalty 7-10 年 |
| 自我研究可行? | ✅ 可发论文,文献调研,蛋白质 / 分子设计 |
| 单人 / 小团队进入? | ⚠️ 顶级路径已被占,但 bioinformatics / literature / experimental design 窄点可行 |
| 窄点机会? | AI literature mining、AI CRO 加速、罕见病、experimental design tools |
| **推荐优先级** | **中**(有机会,但长周期 + 监管风险)|

---

> 下一章:`04_physics_math.md`
