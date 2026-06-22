# 02 · 半导体设备 / EDA 领域调研

> 用户原话:"半导体的设备"。
> 我的理解:不是制造芯片(需要数百亿设备),而是 **半导体设计自动化(EDA)+ 工艺优化 + 缺陷检测 + 设备控制**。这是 AI 可以介入的空间。

---

## 一、市场规模(真实数据)

| 子领域 | 规模 (2024-2025) | 增速 | 来源 |
|--------|---------------|------|------|
| 全球半导体 EDA | ~$15.5B (2024) → ~$18B (2025) | ~10% CAGR | Cadence/Synopsys 年报 |
| AI for chip design 子集 | $1-2B(估算) | 30%+ | 行业报告 |
| 半导体设备(WFE) | ~$110B (2024) → $130B+ (2025) | ~10% | SEMI / ASML 财报 |
| 良品率优化软件 | ~$5B | 15% | 行业报告 |

**关键公司财务**:
- **Cadence Design Systems** (NASDAQ: CDNS):2024 营收 **$4.64B**,净利 ~$1.04B,市值约 $80B+
- **Synopsys** (NASDAQ: SNPS):2024 营收 **$6.13B**,2025 完成 **$35B 收购 Ansys**,市值 $80B+
- **Siemens EDA**(原 Mentor):并入 Siemens AG,EDA 收入 ~$2B
- **ASML**(光刻设备):2024 营收 **€28.3B** ≈ $30B,几乎垄断 EUV

**3 巨头占 EDA 市场 ~70%**。

---

## 二、AI 在该领域的真实应用

### 2.1 Synopsys.ai(2023 年发布,已商业化)

- **Design Space Optimization** (DSO.ai):RL 自动 floorplan / PPA 优化
- **VSO.ai** for verification
- **TSO.ai** for test
- **据 Synopsys 财报**:DSO.ai 已被**全球 9 大半导体公司**采用,助力 NVIDIA / Intel / Samsung 等设计芯片
- **客户实测**:Microsoft 用 Synopsys.ai 将一颗芯片设计周期从 **6 月降到 2 月**(67% 时间节省)

### 2.2 Cadence Cerebrus + JedAI

- **Cerebrus** AI implementation system,2022 商用
- 财报数据:Cadence 2024 AI 收入 < $300M,但**增长 40%+**
- 客户:Renesas、Samsung 等

### 2.3 Google DeepMind AlphaChip(2021)

- 用 RL 自动 floorplan
- 用于 Google TPU 设计
- Nature 论文 2021,2024 再次发表"超人类"结果

### 2.4 NVIDIA ChipNeMo(2023)

- 内部用的 LLM,for chip design assistant
- 训练数据:NVIDIA 内部硬件代码
- 内部 deploy

---

## 三、护城河 / 进入壁垒

| 维度 | 壁垒 |
|------|------|
| **数据** | 真实芯片设计数据(RTL / netlist / GDSII)极度敏感,客户拒分享 |
| **工具链 integration** | 半导体客户用 Cadence/Synopsys 完整工具流,新工具难嵌入 |
| **licensing fee** | EDA 工具一套 $1M+/年/seat,客户买不动新 license |
| **HW expertise** | 需要 ASIC / digital design 专业知识,而不是 ML 知识 |
| **客户极度集中** | 全球真正买 EDA 的公司 < 50 家,sales cycle 极长(6-18 月) |

**结论**:**EDA 是寡头市场,新进入者机会窄**。但**AI 启用的工具**(Synopsys.ai 类)有机会。

---

## 四、单人 / 小团队的可行路径

### 4.1 ❌ 不可行

- 做"AI EDA 工具"卖给 NVIDIA / Apple → sales cycle 18 月,需要团队
- 与 Cadence / Synopsys 正面竞争 → 资金 / 渠道全无优势

### 4.2 ✅ 可能可行的窄点

| 路径 | 难度 | 收入 | 备注 |
|------|------|------|------|
| **开源 EDA**(OpenROAD / OpenLane)的 AI 插件 | 中 | 低($0.1-1M)| RISC-V / 学术市场,然后 sell-by-results |
| **Yield analytics SaaS**(良品率分析)| 高 | 中($1-5M)| 需要 fab 数据访问,极难 |
| **Chip design copilot**(像 GitHub Copilot for Verilog)| 中-低 | 中($1-10M)| 已经有 Akeana 等创业 |
| **Semiconductor IP marketplace**(AI 撮合 IP block)| 高 | 中 | 客户极少 |
| **针对中国客户** AI EDA (国产替代)| 中 | 中($5-20M)| 政策窗口 + 地缘需求 |

### 4.3 关键判断

- 半导体设备 / EDA **不适合作为"自我盈利系统"的主战场** —— 客户太少,sales cycle 太长
- **可作为"自我研究系统"的展示舞台**(发论文 / 申请专利) —— 但要找窄点
- **国产替代是窗口**(中国 EDA 市场 $1-2B,且地缘政治推动)—— 但需要本地团队 / 客户网络

---

## 五、可参考的近期成功案例

| 公司 | 状态 | 价值 |
|------|------|------|
| Akeana (创业 2024) | 提供 RISC-V chip design AI | 早期 |
| **Astera Labs** | Chiplet IP for AI servers,2024 IPO,市值 $10B+ | 不是 AI EDA,但相关 |
| MIPS / Andes / SiFive | RISC-V 商业 | 成熟 |
| Cerebras / Tenstorrent / Groq | AI chip 自研,非 EDA | 不同领域 |

**没有任何"小团队 + AI Agent + 半导体"在 2025-2026 公开成功的案例**。

---

## 六、本章结论

| 问题 | 答案 |
|------|------|
| 该领域市场大? | 是。EDA $15B+,WFE $110B+ |
| AI 已经介入? | 是。Synopsys.ai / Cadence Cerebrus / AlphaChip 等 |
| 自我盈利可行? | ⚠️ 难。客户集中,sales cycle 长 |
| 自我研究可行? | ⚠️ 部分。可发论文,但数据获取难 |
| 单人 / 小团队进入? | ❌ 几乎不可能直接竞争 |
| 窄点机会? | 开源 EDA 插件 / 国产替代 / chip design copilot |
| **推荐优先级** | **低**(高门槛,慢回报)|

---

> 下一章:`03_biopharma.md`
