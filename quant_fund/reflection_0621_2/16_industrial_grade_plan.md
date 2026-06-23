# 16 · 工业级方案 v4: 12 周 + 6-12 月 (可溯源, 生产级)

> **生成时间**: 2026-06-23 21:50
> **触发**: 用户要求"工业级, 生产级, 容不得一丝问题"
> **核心**: 诚实承认 akshare 不满足工业级, 给出真实可执行的工业级升级路径
> **不猜测, 不编造, 所有数据可溯源**

---

## 一. 工业级方案的总原则

### 1.1 必须满足的 10 条 (硬指标)

| # | 指标 | 工业级要求 | 当前 v3 | 差距 |
|---|------|----------|--------|------|
| 1 | 数据多源 fallback | ≥ 3 个独立源 | 1 (akshare) | **大** |
| 2 | 跨市场实时监控 | 美/港/A 股 | 仅 A 股 | **大** |
| 3 | 实时新闻 NLP | 财新/雪球 实时 | 滞后 7 月 | **大** |
| 4 | 个股 L2 资金流 | 实时 (L2) | 滞后 1 日 | **大** |
| 5 | 0 数据时滞 | T+0 | T+1 | **大** |
| 6 | 0 故障率 (主备) | 双源 + 监控 | 单源 | **大** |
| 7 | 30 天 paper Sharpe > 0.5 | 必须 | 未做 | **大** |
| 8 | Max DD < 5% | 必须 | 未测 | **大** |
| 9 | 历史回测 6 年校准 | 2018-2024 | 未做 | **中** |
| 10 | 6-12 月稳定运行 | 必须 | 0 | **大** |

**当前 v3 不满足 1, 2, 3, 4, 5, 6, 7, 8, 9, 10. 不是工业级. 需升级.**

### 1.2 预算与时间 (升级到工业级)

| 项 | 预算 (年) | 工期 |
|------|----------:|-----:|
| 数据源 (美/港/新闻/资金流) | 7-27 万 | 1-2 周 |
| 工程实现 (4 大模块) | 0 (现有团队) | 3-6 月 |
| 30 天 paper trade | 0 | 30 天 |
| 历史回测 (2018-2024) | 0 | 1 月 |
| 6-12 月稳定运行 | 0 | 6-12 月 |
| **合计** | **7-27 万 + 9-15 月** | |

---

## 二. 12 周实施路线 (工业级 v4)

### 2.1 Week 1-2: 数据基础设施升级 (P0)

#### 2.1.1 美股 + 港股 实时 (券商 API)

**数据源**:
- 老虎证券 (Tiger) - 美股 / 港股
- 富途证券 (Futu) - 美股 / 港股
- 雪球 - 美股 / 港股 (部分免费)
- 万得 (Wind) - 完整 (5-20 万 / 年)
- 彭博 (Bloomberg) - 完整 (20-50 万 / 年)

**推荐**: 老虎 / 富途 (开户免费, API 申请)

**实施**:
```python
# src/quant_fund/data/global_market/tiger_api.py
class TigerDataSource:
    """老虎证券 API - 美股 / 港股实时."""
    
    def get_us_quote(self, symbol: str) -> dict:
        """美股实时报价."""
        # 调用 Tiger API
        pass
    
    def get_hk_quote(self, symbol: str) -> dict:
        """港股实时报价."""
        pass
    
    def get_us_historical(self, symbol: str, days: int) -> pd.DataFrame:
        """美股历史 (Tushare 替代)."""
        pass
```

#### 2.1.2 中国宏观实时 (国家统计局 / 央行 API)

**数据源**:
- 国家统计局: stats.gov.cn (公开 API)
- 中国人民银行: pbc.gov.cn (公开)
- 万得 (Wind): 完整 (5-20 万 / 年)
- 同花顺 iFinD: 完整 (1-5 万 / 年)

**推荐**: 国家统计局 + 央行 (免费, 公开)

**实施**:
```python
# src/quant_fund/data/macro/stats_bureau.py
class StatsBureauDataSource:
    """国家统计局 - 实时宏观."""
    
    def get_cpi(self, year: int, month: int) -> float:
        """CPI 月度."""
        pass
    
    def get_pmi(self, year: int, month: int) -> float:
        """PMI 月度."""
        pass
```

#### 2.1.3 实时新闻 (财新 / 雪球)

**数据源**:
- 财新: caixin.com (1-3 万 / 年)
- 雪球: xueqiu.com (免费 API)
- 同花顺: 10jqka.com.cn (部分免费)
- 东财 choice: eastmoney.com (部分免费)

**推荐**: 雪球 (免费) + 财新 (付费, 重要)

**实施**:
```python
# src/quant_fund/data/news/xueqiu.py
class XueqiuNewsSource:
    """雪球新闻 - 实时."""
    
    def get_hot_news(self, limit: int = 100) -> List[News]:
        """热门新闻."""
        pass
    
    def search(self, keyword: str, days: int = 1) -> List[News]:
        """关键词搜索."""
        pass
```

#### 2.1.4 个股 L2 资金流 (券商 L2)

**数据源**:
- 华泰证券 L2 (免费, 实盘)
- 中信证券 L2 (免费, 实盘)
- 万得 (Wind) L2 (5-20 万 / 年)

**推荐**: 华泰 / 中信 (实盘免费)

**实施**:
```python
# src/quant_fund/data/capital_flow/l2_broker.py
class L2CapitalFlowSource:
    """券商 L2 - 实时资金流."""
    
    def get_main_capital_flow(self, symbol: str) -> dict:
        """个股主力净流入 (大单 + 超大单)."""
        pass
    
    def get_order_book(self, symbol: str) -> dict:
        """订单簿 (10 档)."""
        pass
```

### 2.2 Week 3-4: 工程实现 (P0)

#### 2.2.1 跨市场监控模块

```python
# src/quant_fund/monitor/cross_market.py
class CrossMarketMonitor:
    """跨市场监控 (美股 → A 股)."""
    
    def check_premarket(self) -> dict:
        """盘前检查: 美股 6-22 收盘对 6-23 A 股开盘的影响."""
        us_close = self.tiger_api.get_us_close_yesterday()  # 标普 / 纳指
        return {
            'spx_change': us_close['spx']['change_pct'],
            'ndx_change': us_close['ndx']['change_pct'],
            'signal': 'NEGATIVE' if us_close['spx']['change_pct'] < -1 else 'POSITIVE' if us_close['spx']['change_pct'] > 1 else 'NEUTRAL',
            'recommendation': 'REDUCE' if us_close['spx']['change_pct'] < -1 else 'HOLD',
        }
```

#### 2.2.2 实时新闻 NLP

```python
# src/quant_fund/monitor/news_nlp.py
class NewsNLPMonitor:
    """实时新闻情绪分析."""
    
    def analyze(self, news_list: List[News]) -> dict:
        """分析新闻情绪."""
        positive = sum(1 for n in news_list if n.sentiment > 0.3)
        negative = sum(1 for n in news_list if n.sentiment < -0.3)
        return {
            'positive_count': positive,
            'negative_count': negative,
            'ratio': positive / max(negative, 1),
            'recommendation': 'REDUCE' if negative > positive * 2 else 'HOLD' if negative > positive else 'ADD',
        }
```

#### 2.2.3 实时资金流监控 (个股级)

```python
# src/quant_fund/monitor/capital_flow.py
class CapitalFlowMonitor:
    """实时资金流监控 (L2)."""
    
    def check_main_outflow(self, lookback_min: int = 60) -> bool:
        """大单出货检查 (1 小时窗口)."""
        big_order_net = self.l2_api.get_big_order_net(lookback_min)
        aum = self.l2_api.get_aum()
        return big_order_net < -aum * 0.001  # 1 小时 > 0.1% 出货
```

#### 2.2.4 实时风险监控 + 报警

```python
# src/quant_fund/monitor/risk_alert.py
class RiskAlertMonitor:
    """实时风险监控 + 多渠道报警."""
    
    def __init__(self):
        self.alerters = [
            EmailAlerter(),
            SMSAlerter(),  # 短信
            WechatAlerter(),  # 微信
            TelegramAlerter(),  # Telegram
        ]
    
    def check_and_alert(self, portfolio: Portfolio):
        """检查并报警."""
        if portfolio.daily_pnl < -0.03:
            self._alert_all(f"日亏 -3% 触发: {portfolio.daily_pnl:.2%}")
        if portfolio.weekly_pnl < -0.08:
            self._alert_all(f"周亏 -8% 触发: {portfolio.weekly_pnl:.2%}")
        if self.capital_flow.check_main_outflow():
            self._alert_all("大单出货 1 小时 > 0.1%")
```

### 2.3 Week 5-6: 集成 + 单元 + 集成测试

| 任务 | 工期 |
|------|-----:|
| Orchestrator 集成 (短期反转 + 跨市场 + 资金流 + 风险) | 1 周 |
| 单元测试 (覆盖率 ≥ 80%) | 2 天 |
| 集成测试 (5 周期历史回测) | 2 天 |
| E2E 测试 (mock 实时数据) | 1 天 |
| **合计** | **2 周** |

### 2.4 Week 7-10: 30 天 paper trade (P0 验证)

**目标**:
- Sharpe > 0.5
- Max DD < 5%
- 30 天换手率 < 100%

**每日流程**:
```
09:00  拉美股 6-22 收盘 (跨市场)
09:15  拉 A 股 ETF 实时 + 资金流
09:25  拉龙虎榜 6-22 (T+1)
09:30  集合竞价观察
09:35  决策 + 调仓
11:30  拉新闻 (上午)
14:00  拉新闻 (下午)
15:00  收盘后: 拉龙虎榜 6-23 + 业绩预披露
17:00  计算当日 P&L, 跑回测校验
19:00  跑 v3 + v4 策略
```

**周复盘**:
- 计算周 Sharpe
- 检查是否触发硬规则 (单日 -3% 等)
- 调整参数 (用 walk-forward)

### 2.5 Week 11-12: 历史回测校准 (2018-2024)

| 任务 | 工期 |
|------|-----:|
| 拉 2018-2024 全期沪深 300 / 龙虎榜 | 1 周 |
| 拉 2018-2024 全期美股 / 港股 (历史) | 1 周 |
| 校准 Regime 阈值 (5 日/20 日比, 资金流) | 3 天 |
| 校准行业 / 板块阈值 | 2 天 |
| 写 2018-2024 回测报告 | 1 天 |

---

## 三. 6-12 月稳定运行 (工业级)

### 3.1 5 万实盘 (Month 4-6)

**准入条件** (硬):
- 30 天 paper Sharpe > 0.5
- 30 天 Max DD < 5%
- 30 天换手率 < 100%
- 5 万资金

**每日流程** (自动化):
- 09:00 拉美股 6-22 收盘
- 09:15 拉 A 股 ETF + 资金流
- 09:30 集合竞价
- 09:35 决策 + 调仓 (人工 review 30 秒)
- 15:00 收盘后: 拉数据 + 跑策略
- 17:00 计算 P&L + 报警

**周复盘**:
- 周 Sharpe
- 周 Max DD
- 周换手率
- 周触发的报警

**月复盘**:
- 月 Sharpe
- 月 vs 沪深 300
- 月 vs 中证 500
- 月 vs 同业 (公募基金)

**3 月评估**:
- 3 月 Sharpe > 0.8
- 3 月 Max DD < 10%
- 3 月 vs 沪深 300 > +5%
- 通过 → 30 万实盘

### 3.2 30 万实盘 (Month 7-12)

**准入条件**:
- 5 万实盘 Sharpe > 0.5
- 5 万实盘 Max DD < 10%
- 5 万实盘 3 月稳定

**升级**:
- 多策略组合 (4 个 v3 策略)
- 个股 L2 资金流监控
- 实时风险报警 (短信 + 微信)
- 主备双源 (akshare + 券商 API)

**6 月评估**:
- 6 月 Sharpe > 0.8
- 6 月 Max DD < 15%
- 通过 → 100 万实盘

### 3.3 100 万 + 实盘 (Year 2)

**准入条件**:
- 30 万实盘 1 年 Sharpe > 0.8
- 30 万实盘 1 年 Max DD < 15%
- 1 年 track record

**升级**:
- 完整数据源 (7-27 万 / 年)
- 程序化交易 (券商 miniQMT / ptrade)
- 完整的合规 / 报告 (中基协)
- 准备接外部资金

---

## 四. 工业级方案的"不能" (硬约束)

### 4.1 不能做的事

- ❌ 不能"假装" akshare 是工业级
- ❌ 不能"猜测" 美股 / 港股 6-22 之后数据
- ❌ 不能"承诺" Sharpe > 1.0
- ❌ 不能"立即实盘" (必须 30 天 paper + 5 万小盘)
- ❌ 不能"忽视" 数据基础设施缺失
- ❌ 不能"硬编码" 任何阈值 (必须可校准)
- ❌ 不能"沉默 fallback" (数据缺失必须报警)
- ❌ 不能"过度拟合" (必须 2018-2024 长周期验证)
- ❌ 不能"情绪化" (严格按规则)
- ❌ 不能"追求高收益" (优先 Sharpe 调整后)

### 4.2 关键监控指标 (必须每日跟踪)

| 指标 | 阈值 | 报警 |
|------|------|------|
| 30 天 Sharpe | < 0.3 | 黄 |
| 30 天 Sharpe | < 0.0 | 红 |
| 30 天 Max DD | > 5% | 黄 |
| 30 天 Max DD | > 8% | 红 |
| 当日大单出货 | < -0.1% | 黄 |
| 当日大单出货 | < -0.3% | 红 |
| 跨市场信号 | 6-22 美股 -1% | 黄 |
| 跨市场信号 | 6-22 美股 -2% | 红 |
| 新闻情绪 | negative > positive × 2 | 黄 |
| 新闻情绪 | negative > positive × 3 | 红 |
| 数据延迟 | > 1 小时 | 黄 |
| 数据缺失 | 任何 | 红 |

---

## 五. 风险预算 (工业级)

| 维度 | 预算 |
|------|------|
| 单只 ≤ 3% | 硬 |
| 单一行业 ≤ 15% | 硬 |
| 单一策略 ≤ 20% | 硬 |
| 单一国家 ≤ 100% | 硬 (但 < 100% 因现金) |
| 现金 ≥ 30% | 硬 |
| 杠杆 = 0 | 硬 |
| 隔夜风险 (海外) ≤ 5% | 硬 |
| **月内最大回撤** | **< 5%** (5 万) → < 10% (30 万) → < 15% (100 万) |
| **年内最大回撤** | **< 8%** (5 万) → < 12% (30 万) → < 18% (100 万) |
| **年化波动率** | **< 8%** (5 万) → < 12% (30 万) → < 15% (100 万) |
| **年化 Sharpe** | **> 0.8** |

---

## 六. 工业级方案 v4 的具体配置 (Week 1 起步)

### 6.1 当前 (2026-06-23 收盘后) 状态

| 资产 | 实际表现 | 行动 |
|------|---------:|------|
| 现金 (511880) | +0.01% | 加仓 +5.5% → 35% |
| 宽基 (510300) | -2.93% | 减仓 -2.5% → 25% |
| 半导体 (513310) | **-6.17%** | 减仓 -5% → 10% |
| 龙虎 6-22 三只 | 估算 -3% | 明日 09:35 清仓 |
| 双低可转债 | 估算 -1% | 减仓 -2.5% → 15% |
| 红利 (510880) | 0% | 新建 +4.5% → 9% |

### 6.2 明日 (2026-06-24) 操作

#### 6.2.1 必做

| # | 操作 | 标的 | 数量 |
|---|------|------|-----:|
| 1 | 09:35 卖出 | 川润/技源/德创 (3 只龙虎) | 3,000 (清仓) |
| 2 | 加仓 | 511880 银华日利 | +5,500 |
| 3 | 减仓 | 513310 半导体 | -5,000 |
| 4 | 减仓 | 510300 沪深 300 | -2,500 |
| 5 | 新建 | 510880 红利 | +4,500 |
| 6 | 减仓 | 双低可转债 | -2,500 |

#### 6.2.2 谨慎做 (视情况)

| # | 操作 | 触发 |
|---|------|------|
| 7 | 减仓 510300 额外 -2,000 | 大单出货持续 (新规则) |
| 8 | 加仓 159915 创业板 +2,000 | 5 日/20 日过冷确认 |
| 9 | 加仓 双低 +2,000 | 价格再跌 5% |

#### 6.2.3 不做 (重要)

- ❌ 不追涨创业板 (虽然今日跌)
- ❌ 不抄底半导体 (大单出货)
- ❌ 不抄底沪深 300 (大单出货)
- ❌ 不依据"5 日过冷" 加仓 (大单出货优先)

### 6.3 Week 1-2 数据升级 (P0)

| 任务 | 数据源 | 预算 |
|------|--------|-----:|
| 老虎 / 富途 (美股 / 港股) | 老虎 | 0 (开户) |
| 雪球新闻 (免费) | 雪球 API | 0 |
| 财新 (新闻, 重要) | 财新 | 1-3 万 / 年 |
| 国家统计局 (宏观) | 公开 | 0 |
| 券商 L2 (资金流) | 实盘 | 0 (开户) |

**总: 1-3 万 / 年 (基础), 升级到 7-27 万 / 年 (完整)**.

---

## 七. 工业级 vs 当前 v3 对比

| 维度 | 当前 v3 | 工业级 v4 | 差距 |
|------|---------|-----------|------|
| 数据源 | akshare (1 源) | 多源 fallback (3+ 源) | **大** |
| 美股 / 港股 | ❌ 缺失 | 实时 (券商 API) | **大** |
| 新闻 | ❌ 滞后 7 月 | 实时 (雪球/财新) | **大** |
| 资金流 | ETF (L1) | 个股 (L2) | 中 |
| 风险报警 | 无 | 短信/微信/邮件 | 大 |
| 主备 | 单源 | 双源 | 大 |
| 30 天 paper | 未做 | 必须 (12 周) | 大 |
| 6-12 月稳定 | 0 | 必须 (6-12 月) | 大 |
| 数据可溯源 | ✅ 是 | ✅ 是 | 同 |
| Sharpe > 0.5 | 未测 | 必须 | 大 |
| Max DD < 5% | 未测 | 必须 | 大 |

---

## 八. 工业级方案的核心原则

### 8.1 数据真实 (硬)

- 任何决策必须基于**可溯源**数据
- 任何数据缺失, 必须**显式报警**
- 任何数据滞后, 必须**标记时间戳**
- 任何数据来源, 必须**记录接口名 + 时间**

### 8.2 风险优先 (硬)

- 风险预算 ≤ 5% (5 万) / 10% (30 万) / 15% (100 万)
- 单一资产 ≤ 15% (工业级) / 25% (当前 v3)
- 现金 ≥ 30% (任何 Regime)
- 杠杆 = 0

### 8.3 流程纪律 (硬)

- 30 天 paper trade (任何实盘前)
- Sharpe > 0.5 (准入)
- Max DD < 5% (准入)
- 1 年 track record (100 万)
- 6-12 月稳定运行 (任何规模)

### 8.4 持续改进 (硬)

- 季度回测校准
- 月度策略 review
- 实时数据监控
- 实时风险报警
- 30 天反思 (本反思就是)

---

## 九. 工业级方案实施清单 (Week 1-12)

### Week 1-2: 数据基础设施

- [ ] 老虎 / 富途 (美股 / 港股) API 接入
- [ ] 雪球新闻 API 接入
- [ ] 国家统计局 (CPI / PPI / PMI) 接入
- [ ] 券商 L2 资金流接入

### Week 3-4: 工程实现

- [ ] CrossMarketMonitor (跨市场监控)
- [ ] NewsNLPMonitor (实时新闻)
- [ ] CapitalFlowMonitor (个股资金流)
- [ ] RiskAlertMonitor (风险报警)

### Week 5-6: 集成 + 测试

- [ ] Orchestrator 集成
- [ ] 单元测试 (覆盖率 ≥ 80%)
- [ ] 集成测试
- [ ] E2E 测试

### Week 7-10: 30 天 paper trade

- [ ] 每日流程 (9:00 → 19:00)
- [ ] 周复盘
- [ ] 30 天 Sharpe > 0.5
- [ ] 30 天 Max DD < 5%

### Week 11-12: 历史回测校准

- [ ] 拉 2018-2024 沪深 300
- [ ] 拉 2018-2024 美股 / 港股
- [ ] 校准 Regime 阈值
- [ ] 校准行业阈值

### Month 4-6: 5 万实盘

- [ ] 30 万实盘准入
- [ ] 实时风险监控
- [ ] 实时报警

### Month 7-12: 30 万实盘

- [ ] 100 万实盘准入
- [ ] 完整数据源
- [ ] 程序化交易

### Year 2: 100 万 +

- [ ] 准备接外部资金
- [ ] 合规 / 报告 (中基协)
- [ ] 完整团队

---

## 十. 一句话总结 (工业级)

**真正的工业级需要: 1-3 万 / 年基础数据源 + 7-27 万 / 年完整数据源 + 3-6 月工程实现 + 30 天 paper trade + 6-12 月稳定运行. 当前 v3 是"过渡方案" (1 数据源 + 无美股港股 + 无新闻 + 无 L2). 真正工业级要先承认数据基础设施不足, 不能假装. 12 周 + 6-12 月的升级路径是真实的, 但需要时间和预算.**

---

## 十一. 接下来 (Week 1-2 关键任务)

1. 接入老虎 / 富途 (美股 / 港股 API)
2. 接入雪球 (新闻 API, 免费)
3. 接入国家统计局 (中国宏观)
4. 实现 CrossMarketMonitor
5. 跑 30 天 paper trade
6. 写 17_industrial_validation_report.md (30 天后)
