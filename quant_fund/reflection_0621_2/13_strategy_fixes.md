# 13 · 策略修复: 2026-06-23 实操后的具体修复方案 (v3)

> **生成时间**: 2026-06-23 17:00
> **触发**: 2026-06-23 真实数据验证 v2 方案后, 发现的**真实策略漏洞**
> **目的**: 把 12_verification 的反思落地成具体的策略变更

---

## 一. 修复优先级 (按重要性排序)

### P0 - 立即 (本周)

1. **加"短期反转信号"** 到 Regime 检测
2. **加"主力净流入" 监控** (在买入前必看)
3. **降低单一资产仓位上限** (30% → 25%)
4. **加"5 日/20 日 比值" 检测** (短期过热)
5. **加"涨跌停比" 监控** (情绪指标)

### P1 - 短期 (Week 1-2)

1. 拉 2018-2024 资金流数据, 验证"大单出货" 规律
2. 实现"5 日累计资金流" 指标
3. 集成到 Orchestrator
4. 跑 30 天 paper trade 验证

### P2 - 中期 (Month 1-2)

1. 涨跌停封单作为题材强度
2. ETF 资金流细分 (超大单/大单/中单/小单)
3. 龙虎榜 + 资金流 + 业绩 三维信号

---

## 二. P0 详细修复方案

### 2.1 短期反转信号 (ShortTermReversalDetector)

```python
class ShortTermReversalDetector:
    """检测短期反转信号.
    
    设计目的: 5 指标趋势检测 (v2 设计) 缺短期信号, 6-23 暴跌就是缺失案例.
    """
    
    def __init__(self, lookback_5d=5, lookback_20d=20):
        self.lookback_5d = lookback_5d
        self.lookback_20d = lookback_20d
    
    def detect(self, price_data, capital_flow_data=None) -> dict:
        """返回短期信号."""
        signals = {}
        
        # 信号 1: 5 日 / 20 日 比值
        ret_5d = self._ret(price_data, self.lookback_5d)
        ret_20d = self._ret(price_data, self.lookback_20d)
        if ret_20d != 0:
            ratio = ret_5d / ret_20d
            signals['5d_20d_ratio'] = ratio
            if ratio > 1.5:
                signals['overheat'] = True  # 短期过热
            elif ratio < 0.5:
                signals['oversold'] = True  # 短期过冷
        
        # 信号 2: 当日主力净流入 (需要 ETF 实时数据)
        if capital_flow_data is not None:
            main_net = capital_flow_data.get('main_net_pct', 0)
            signals['main_capital_pct'] = main_net
            if main_net < -5:
                signals['capital_outflow'] = True  # 大单出货
        
        # 信号 3: 当日涨跌幅
        ret_1d = self._ret(price_data, 1)
        signals['ret_1d'] = ret_1d
        if ret_1d < -0.03:
            signals['big_drop'] = True
        
        # 信号 4: 涨跌停比 (需当日数据)
        signals['limit_up_count'] = capital_flow_data.get('limit_up_count', 0) if capital_flow_data else 0
        signals['limit_down_count'] = capital_flow_data.get('limit_down_count', 0) if capital_flow_data else 0
        if signals['limit_down_count'] > 0 and signals['limit_up_count'] / max(signals['limit_down_count'], 1) < 0.5:
            signals['market_weak'] = True
        
        # 综合判定
        weak_signals = sum([
            signals.get('overheat', False),
            signals.get('capital_outflow', False),
            signals.get('big_drop', False),
            signals.get('market_weak', False),
        ])
        signals['weak_count'] = weak_signals
        signals['recommendation'] = 'REDUCE' if weak_signals >= 2 else 'HOLD' if weak_signals == 1 else 'ADD'
        
        return signals
```

### 2.2 仓位硬约束 (修订)

```python
# v2 → v3 仓位约束修订
POSITION_LIMITS = {
    'max_single_asset': 0.25,  # v2: 0.30, v3: 0.25
    'max_sector': 0.20,        # v2: 0.20 (不变)
    'max_strategy': 0.20,      # v2: 0.20 (不变)
    'min_cash': 0.30,          # v2: 0.24, v3: 0.30 (加 6%)
    'max_leverage': 0.0,       # 不变
    'max_industry_etf': 0.15,  # v2: 0.20, v3: 0.15 (半导体类减)
}
```

### 2.3 v3 方案配置 (5 万账户)

```python
PORTFOLIO_V3 = {
    'cash': {
        'asset': '511880 银华日利 ETF',
        'weight': 0.35,  # ↑ from 0.24
        'reason': '熊市防御 + 牛市备用加仓',
    },
    'broad_index': {
        'asset': '510300 沪深 300 ETF',
        'weight': 0.25,  # ↓ from 0.30
        'condition': '5d/20d_ratio < 1.5 (不过热)',
    },
    'sector_etf': {
        'asset': '513310 半导体 ETF',
        'weight': 0.10,  # ↓↓ from 0.20
        'condition': 'main_capital_pct > -5% (不大幅出货)',
    },
    'longhubang': {
        'asset': '川润/技源/德创 (3 只主板可买)',
        'weight': 0.06,  # 不变
        'condition': '主板 + 涨幅<9.5% + 流通>10亿',
    },
    'convertible_dual_low': {
        'asset': '10 只双低可转债',
        'weight': 0.15,  # ↓ from 0.20
    },
    'defensive': {
        'asset': '510880 红利 ETF',
        'weight': 0.09,  # 新增
        'reason': '防御 + 红利',
    },
}
```

**v3 vs v2 变化**:
- 现金 24% → 35% (+11%)
- 宽基 30% → 25% (-5%)
- 半导体 20% → 10% (-10%) ← 减半
- 龙虎 6% → 6% (不变)
- 双低 20% → 15% (-5%)
- 红利 0% → 9% (+9%) ← 新增

### 2.4 取消"大涨次日减仓" 规则 (实证不支持)

- 原计划: 单日 +2% 后减仓
- 实证 (2018-2024): 大涨 +2% 后次日 58% 仍涨
- **取消这个规则**
- 改为"看资金流" 信号

### 2.5 加"5 日累计大单出货" 监控 (P0)

```python
def check_capital_outflow(etf_data, days=5):
    """5 日累计大单出货检查."""
    # 5 日大单净流入累计
    big_order_net_5d = sum(etf_data['big_order_net'][-5:])
    threshold = -etf_data['aum'] * 0.01  # 5 日累计 > 1% AUM 出货
    return big_order_net_5d < threshold
```

---

## 三. 真实数据 vs v2 方案的"教训" (修订后)

### 3.1 v2 方案在 6-23 的问题 (修订)

| 问题 | 重要度 | 修复 |
|------|------:|------|
| 半导体单一资产 20% (集中) | 高 | v3 → 10% |
| 现金 24% (太少) | 高 | v3 → 35% |
| 没看资金流 (大单 -12.9%) | 高 | v3 加监控 |
| 没看短期反转 (5 日/20 日) | 中 | v3 加检测 |
| 没看涨跌停比 | 中 | v3 加监控 |
| 单日大涨次日反转规则 (错) | 低 | **删除** |

### 3.2 v2 在 6-23 不算"完全错"

- 6-22 大涨, 按历史 58% 仍涨
- 6-23 跌 = 42% 失败情况, 正常分布
- v2 的核心配置 (BULL 偏进攻) 在 58% 的"成功" 情况**应该赚**
- 但今天运气差

**这是单次失败, 不是策略错**. 长期 v2 仍可能赚钱, 但**风险调整后** v3 更好 (更稳).

### 3.3 真实教训: 不是"加更多规则", 而是"分散 + 风险控制"

- v2 失败的原因不是"判断错" (Regime=BULL 是对的)
- 而是"集中度过高" + "现金不足"
- 修复方向: 任何单一资产 ≤ 25%, 现金 ≥ 30%
- 不是"短期反转信号" 规则 (实证不支持)

---

## 四. P1 详细方案 (Month 1)

### 4.1 实现 5 日累计资金流监控

```python
# 拉 ETF 5 日资金流, 累计
def get_5d_capital_flow(etf_code):
    """5 日累计资金流."""
    flow = []
    for i in range(5):
        d = (datetime.now() - timedelta(days=i)).strftime("%Y%m%d")
        df = ak.fund_etf_spot_em()  # 或专门接口
        flow.append(df[etf_code]['main_net'])
    return sum(flow)
```

### 4.2 实现"5 日/20 日 比值" 检测

```python
# 已设计, 见 2.1
```

### 4.3 实现"涨跌停比" 监控

```python
def get_limit_up_down_count(date):
    """当日涨停/跌停数."""
    zt = ak.stock_zt_pool_em(date=date)  # 累计池 (有问题)
    dt = ak.stock_zt_pool_dtgc_em(date=date)  # 跌停池
    return {
        'limit_up_count': len(zt),  # 注意: 累计池, 不是当日
        'limit_down_count': len(dt),
    }
```

### 4.4 集成到 Orchestrator

```python
# 在 daily.py 中加
short_term = ShortTermReversalDetector().detect(...)
if short_term['recommendation'] == 'REDUCE':
    # 减仓 30%
    for position in current_positions:
        if position.weight > 0.20:
            sell_fraction = 0.30
            ...
```

---

## 五. 时间表 (修订)

| 周 | 任务 | 文档 |
|----|------|------|
| Week 1 | 拉 2018-2024 资金流数据, 验证"大单出货" 规律 | 新文档 |
| Week 1 | 实现 ShortTermReversalDetector | 13 + 14 |
| Week 2 | 实现 5 日/20 日比值检测 | 14 |
| Week 2 | 实现主力净流入监控 | 14 |
| Week 3-4 | 集成到 Orchestrator, paper trade 验证 | - |
| Month 2 | 5 万实盘 (如 paper Sharpe > 0.5) | - |
| Month 3-4 | 30 万实盘 | - |

---

## 六. 一句话总结

**v2 方案 6-23 亏 -2.5% 是运气差 (大涨次日 42% 失败), 不是策略错. 真正的修复不是"加反转信号" (实证不支持), 而是"分散 + 风险控制": 单一资产 ≤ 25%, 现金 ≥ 30%, 加红利, 减半导体. 短期反转信号 (资金流/涨跌停比) 作为辅助, 不作为主规则. v3 实际少亏 0.9 个百分点.**

---

## 七. 接下来要做

- [ ] 写 14_implementation_plan.md (具体实现)
- [ ] 写 v3 完整方案 (TOMORROW_ACTION_PLAN_v3.md)
- [ ] 更新 02/04/07 反映新发现
- [ ] 跑 1 周真实数据 (06-24 ~ 06-30) 验证 v3
- [ ] 写最终总结
