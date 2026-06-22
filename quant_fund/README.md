# Quant Fund — A 股量化交易系统

**v0.5** — 工业级 A 股量化交易系统, 通过真实数据验证, 日级别稳定赚钱为目标.

> 📐 完整架构 / 数据流 / 决策流 / 缺陷清单: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (819 行, 含 11 个已知缺陷)
> 📋 变更日志: [docs/CHANGELOG.md](docs/CHANGELOG.md)
> 🪞 反思文档: [reflection_0621/](reflection_0621/) (10 篇, 来源于实操 + 联网调研)

## 核心特性

### v0.4 新增 (Stage 11-14)
- **T+0 工具**: ETF/可转债/股指期货数据源
- **宏观数据**: 14 个真实宏观指标 + MacroRegimeScorer (0-100 打分)
- **数据质量**: 10 类问题检测 + 自动修复 (删/填/补)
- **Walk-forward 寻优**: 滚动 OOS 验证 + 过拟合检测
- **Orchestrator**: 端到端 daily cycle (data → regime → strategies → combiner → orders)
- **Dashboard 升级**: orchestrator + override + health 全部 HTTP API
- **健康检查 + 自动恢复**: akshare/状态/磁盘/新鲜度监控 + 3 个 recovery actions

### v0.2-v0.3 累计
- **回测引擎 (v2)**: 涨跌停拒单, T+1, 停牌, 集合竞价, square-root 冲击成本
- **数据层**: akshare/baostock 真实数据, Parquet 持久化, 自动缓存
- **A 股特色数据**: 龙虎榜/北向/解禁/业绩/分钟线 (5 个源)
- **9 个策略**: 教科书 5 个 + A 股特色 4 个
- **合规模块**: 撤单率/申报频率/异常自检 + 程序化交易报告
- **多策略组合**: 等权/风险平价/动态权重 + Regime 自适应
- **人工干预**: CLI + HTTP API (kill switch/pause/清仓/黑名单, 持久化)
- **实时纸盘**: 完整模拟生产
- **监控 dashboard**: FastAPI + HTML, 5s 自动刷新

## 快速开始

```bash
# 安装
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# 测试
.venv/bin/python -m pytest tests/                      # 全部 481 个测试
.venv/bin/python -m pytest tests/unit/                 # 单元测试
.venv/bin/python -m pytest -m integration              # 集成测试 (需网络)

# Orchestrator
.venv/bin/python -m quant_fund.orchestrator run --asof 2024-06-01   # 跑一次
.venv/bin/python -m quant_fund.orchestrator status                  # 查看状态

# Dashboard
.venv/bin/python -m uvicorn quant_fund.monitoring.dashboard.app:create_app --port 8766
# 然后浏览器打开 http://127.0.0.1:8766/

# 人工干预
.venv/bin/python -m quant_fund.ops.cli stop --reason "紧急"
.venv/bin/python -m quant_fund.ops.cli pause
.venv/bin/python -m quant_fund.ops.cli resume
.venv/bin/python -m quant_fund.ops.cli flatten
.venv/bin/python -m quant_fund.ops.cli blacklist add 600000.SH --reason "ST"
.venv/bin/python -m quant_fund.ops.cli status
```

## 项目结构

```
quant_fund/
├── src/quant_fund/
│   ├── core/                  # 领域类型
│   ├── data/                  # 数据层
│   │   ├── sources/           # akshare, baostock
│   │   ├── china_specific/    # 龙虎榜/北向/解禁/业绩/分钟线
│   │   ├── macro/             # 宏观数据 + regime 评分
│   │   ├── quality/           # 数据质量监控 + 修复
│   │   └── t0/                # ETF/可转债/期货 (T+0)
│   ├── strategies/            # 策略库 (9 个)
│   │   └── china_specific/    # A 股特色
│   ├── portfolio/multi/       # 多策略组合 + combiner
│   ├── backtest/              # 回测引擎
│   │   └── microstructure/    # 微观结构
│   ├── compliance/            # 合规模块
│   ├── risk/                  # 风险 (kill switch)
│   ├── execution/             # Paper broker
│   ├── regime/                # 市场状态检测
│   ├── optimization/          # walk-forward 寻优
│   ├── ops/                   # 运维
│   │   ├── alerter.py         # 告警
│   │   ├── cli.py             # CLI
│   │   ├── override.py        # 人工干预
│   │   ├── paper.py           # 纸盘
│   │   └── health/            # 健康检查 + 恢复
│   ├── monitoring/            # dashboard
│   │   └── dashboard/
│   │       ├── app.py         # FastAPI 主
│   │       ├── orchestrator_api.py
│   │       ├── health_api.py
│   │       └── templates/index.html
│   ├── orchestrator/          # 端到端编排
│   │   ├── daily.py           # daily cycle
│   │   ├── portfolio.py       # 目标组合 + 订单
│   │   └── state.py           # 持久化
│   └── utils/
├── tests/                     # 481 测试
├── scripts/
├── docs/
├── reflection_0621/           # 反思文档 (10 篇, 5401 行)
└── pyproject.toml
```

## 关键 API (Dashboard)

### Orchestrator
- `GET  /api/orchestrator/status`     — 状态 + 运行历史 + 策略表现
- `GET  /api/orchestrator/strategies` — 按 Sharpe 排序的策略列表
- `GET  /api/orchestrator/history?n=50` — 最近 N 次 run
- `POST /api/orchestrator/run?asof=YYYY-MM-DD` — 手动触发 cycle

### Override (人工干预)
- `GET  /api/override/status` — kill switch / pause / blacklist
- `POST /api/override/stop?reason=...` — 触发 kill switch
- `POST /api/override/pause` / `POST /api/override/resume`
- `GET/POST/DELETE /api/override/blacklist` — 黑名单管理

### Health & Recovery
- `GET  /api/health/overall` — 整体健康 (OK/WARN/ERROR/OFFLINE)
- `GET  /api/health/all`     — 全部 5 个 check
- `GET  /api/health/{name}`  — 单个 check
- `GET  /api/health/alerts`  — 需要告警的 check
- `POST /api/recovery/run/{name}` / `POST /api/recovery/run_all`

## 测试状态 (v0.4)

- **481 测试, 全部通过**
- 模块覆盖率 (核心):
  - Orchestrator state: 97%
  - Orchestrator portfolio: 93%
  - Orchestrator daily: 75% (含 error paths)
  - Health monitor: 87%
  - Health API: 100%
  - Orchestrator API: 87%
  - Monitoring state: 90%

## 真实数据验证

- 5808+ 条 A 股日线
- 700+ 龙虎榜 / 2200+ 北向 / 200+ 解禁
- 分钟 K 线 5 个频率
- 14 个宏观指标
- 21 个 T+0 标的 (10 ETF + 100+ 可转债 + 4 期货)

**无 mock, 无编造, 无硬编码**: 单位转换 (万→元, 亿→元), 涨跌幅规则, T+1 严格, 涨跌停拒单, 集合竞价, 冲击成本 — 全部按 A 股真实规则实现.

## 警告

**本系统仅供研究/学习用途**.
- 真实交易涉及真金白银, 需要额外合规审查
- 程序化交易新规 (2024-07) 实施后, 实盘前必须完成程序化交易报告
- 高频交易需特别谨慎, 注意申报/撤单频率限制
- A 股 T+1 制度, 不能做日内回转

## License

MIT — see [LICENSE](LICENSE)
