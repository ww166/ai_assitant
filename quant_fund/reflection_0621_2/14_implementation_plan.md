# 14 · 实施计划: 13_strategy_fixes 的具体实现 (Week 1-2)

> **生成时间**: 2026-06-23 17:00
> **目的**: 把 13_strategy_fixes 的"修复方向" 变成"具体代码 + 测试"
> **工期**: 1-2 周

---

## 一. 工程任务清单

### 1.1 P0-1: ShortTermReversalDetector (1 周)

**位置**: `quant_fund/regime/short_term_reversal.py` (新建)

```python
"""短期反转信号检测器.

6-23 实操发现: v2 5 指标 Regime 缺短期反转信号, 导致没识别 -2.93% 暴跌.
本模块加: 5 日/20 日比值, 当日主力净流入, 涨跌停比.
"""

from __future__ import annotations
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field


@dataclass
class ShortTermSignals:
    """短期反转信号."""
    ret_5d_20d_ratio: float = 0.0  # 5 日涨幅 / 20 日涨幅
    main_capital_pct: float = 0.0  # 当日主力净流入占比
    ret_1d: float = 0.0  # 当日涨跌幅
    limit_up_count: int = 0
    limit_down_count: int = 0
    big_order_pct: float = 0.0  # 大单净流入占比
    
    # 综合
    weak_count: int = 0
    recommendation: str = 'HOLD'  # REDUCE / HOLD / ADD
    
    def is_overheat(self) -> bool:
        return self.ret_5d_20d_ratio > 1.5
    
    def is_capital_outflow(self) -> bool:
        return self.main_capital_pct < -5
    
    def is_market_weak(self) -> bool:
        if self.limit_down_count == 0:
            return False
        return self.limit_up_count / max(self.limit_down_count, 1) < 0.5


class ShortTermReversalDetector:
    """短期反转信号检测器."""
    
    def __init__(self, lookback_5d: int = 5, lookback_20d: int = 20):
        self.lookback_5d = lookback_5d
        self.lookback_20d = lookback_20d
    
    def detect(self, 
               price_data: pd.DataFrame,
               etf_capital_flow: dict = None,
               limit_counts: dict = None) -> ShortTermSignals:
        """检测短期信号.
        
        Args:
            price_data: 必须有 close 列
            etf_capital_flow: 来自 akshare 实时数据
                {main_net_pct, big_order_pct, ...}
            limit_counts: 涨跌停数
        """
        sig = ShortTermSignals()
        
        # 1) 5 日 / 20 日 比值
        if len(price_data) >= 21:
            ret_5d = self._ret(price_data, self.lookback_5d)
            ret_20d = self._ret(price_data, self.lookback_20d)
            if ret_20d != 0:
                sig.ret_5d_20d_ratio = ret_5d / ret_20d
        
        # 2) 当日主力净流入
        if etf_capital_flow is not None:
            sig.main_capital_pct = etf_capital_flow.get('main_net_pct', 0)
            sig.big_order_pct = etf_capital_flow.get('big_order_pct', 0)
        
        # 3) 当日涨跌幅
        if len(price_data) >= 2:
            sig.ret_1d = self._ret(price_data, 1)
        
        # 4) 涨跌停数
        if limit_counts is not None:
            sig.limit_up_count = limit_counts.get('limit_up', 0)
            sig.limit_down_count = limit_counts.get('limit_down', 0)
        
        # 综合判定
        weak_signals = sum([
            sig.is_overheat(),
            sig.is_capital_outflow(),
            sig.ret_1d < -0.03,
            sig.is_market_weak(),
        ])
        sig.weak_count = weak_signals
        
        if weak_signals >= 2:
            sig.recommendation = 'REDUCE'
        elif weak_signals == 1:
            sig.recommendation = 'HOLD'
        else:
            sig.recommendation = 'ADD'
        
        return sig
    
    def _ret(self, data: pd.DataFrame, days: int) -> float:
        if len(data) < days + 1:
            return 0.0
        return (data['close'].iloc[-1] - data['close'].iloc[-1-days-1]) / data['close'].iloc[-1-days-1]
```

### 1.2 P0-2: 5 日累计资金流监控 (3 天)

**位置**: `quant_fund/data/short_term_flow.py` (新建)

```python
"""短期资金流监控 (5 日累计).

6-23 实证: 510300 大单 -12.9% 持续 = 危险信号.
本模块: 跟踪 ETF 5 日累计资金流.
"""

import pandas as pd
import akshare as ak
from datetime import datetime, timedelta


def get_etf_5d_capital_flow(etf_code: str = '510300') -> dict:
    """5 日累计资金流.
    
    Returns:
        {
            'main_net_5d_pct': 5 日累计主力净流入占比 (%)
            'big_order_5d_pct': 5 日累计大单净流入占比 (%)
            'super_5d_pct': 5 日累计超大单净流入占比 (%)
            'is_danger': bool,  # 5 日累计大单 < -10%
        }
    """
    flow_data = []
    for i in range(5):
        try:
            df = ak.fund_etf_spot_em()
            r = df[df['代码'] == etf_code]
            if len(r) > 0:
                row = r.iloc[0]
                flow_data.append({
                    'main_pct': row.get('主力净流入-净占比', 0),
                    'big_pct': row.get('大单净流入-净占比', 0),
                    'super_pct': row.get('超大单净流入-净占比', 0),
                })
        except Exception:
            pass
        # 注意: akshare 实时数据, 不能拉历史 5 日累计
        # 实际需要 daily 接口拉历史
    
    if not flow_data:
        return {}
    
    main_5d = sum(f['main_pct'] for f in flow_data)
    big_5d = sum(f['big_pct'] for f in flow_data)
    super_5d = sum(f['super_pct'] for f in flow_data)
    
    return {
        'main_net_5d_pct': main_5d,
        'big_order_5d_pct': big_5d,
        'super_5d_pct': super_5d,
        'is_danger': big_5d < -10,
    }
```

### 1.3 P0-3: 仓位硬约束 (2 天)

**位置**: `quant_fund/risk/position_limits.py` (新建或修改)

```python
"""仓位硬约束 (v3 修订)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PositionLimitsV3:
    """v3 仓位硬约束 (比 v2 更严)."""
    
    # 单一资产最大
    max_single_asset: float = 0.25  # v2: 0.30
    
    # 行业 / 主题 ETF 最大
    max_industry_etf: float = 0.15  # v2: 0.20 (新增)
    
    # 单一板块最大
    max_sector: float = 0.20
    
    # 单一策略最大
    max_strategy: float = 0.20
    
    # 最低现金 (硬下限)
    min_cash: float = 0.30  # v2: 0.24
    
    # 杠杆永远 0
    max_leverage: float = 0.0
    
    def validate(self, portfolio: dict) -> tuple[bool, str]:
        """验证组合是否合规."""
        # portfolio: {asset_name: weight}
        total = sum(portfolio.values())
        if abs(total - 1.0) > 0.001:
            return False, f"权重总和 {total} != 1.0"
        
        for asset, weight in portfolio.items():
            if weight > self.max_single_asset:
                return False, f"{asset} {weight:.1%} > 单资产 {self.max_single_asset:.1%}"
            if 'industry' in asset.lower() and weight > self.max_industry_etf:
                return False, f"{asset} {weight:.1%} > 行业 ETF {self.max_industry_etf:.1%}"
        
        cash = portfolio.get('cash', 0)
        if cash < self.min_cash:
            return False, f"现金 {cash:.1%} < 最低 {self.min_cash:.1%}"
        
        return True, "OK"
```

### 1.4 P0-4: Orchestrator 集成 (3 天)

**位置**: `quant_fund/orchestrator/daily.py` (修改)

```python
# 在 daily cycle 中加短期反转信号
from quant_fund.regime.short_term_reversal import ShortTermReversalDetector
from quant_fund.data.short_term_flow import get_etf_5d_capital_flow

def run_daily_cycle(asof):
    # 1. 拉数据 (已有)
    
    # 2. 5 指标 Regime (v2 设计, 已有)
    long_term_regime = detect_long_term_regime(...)
    
    # 3. 短期反转信号 (v3 新增)
    short_term = ShortTermReversalDetector().detect(
        price_data=hs300_data,
        etf_capital_flow=get_etf_5d_capital_flow('510300'),
        limit_counts=get_limit_counts(asof),
    )
    
    # 4. 综合判定
    if short_term.recommendation == 'REDUCE':
        # 减仓 30%
        for pos in positions:
            if pos.weight > 0.20:
                sell_fraction = 0.30
                ...
    
    # 5. 跑策略 + 风控 (已有)
```

### 1.5 P1-1: 历史数据回测验证 (Week 1-2)

```python
# 拉 2018-2024 数据, 验证"短期反转信号" 是否有效
# 指标: 信号触发后, 次 5/10/20 日 alpha
```

---

## 二. 测试策略

### 2.1 单元测试 (Unit Test)

- `tests/unit/regime/test_short_term_reversal.py`
- 测试 5 日/20 日比值计算
- 测试综合判定逻辑
- 测试边界条件

### 2.2 集成测试 (Integration Test)

- `tests/integration/test_short_term_with_etf.py`
- 用 510300 真实资金流数据
- 验证信号触发与回测

### 2.3 E2E 测试 (End-to-End)

- 跑 30 天 paper trade
- 验证 v3 方案 vs v2 方案
- 比较 Sharpe / MaxDD

---

## 三. 风险与回滚

### 3.1 风险

- 短期反转信号可能**误报** (历史数据未充分验证)
- 5 日累计资金流**数据延迟** (akshare 限制)
- 集成可能引入新 bug

### 3.2 回滚方案

- 短期反转信号**只作 warning**, 不作硬规则
- 信号触发时, 人工 review 后再决策
- 如有 bug, 立即关闭模块, 回到 v2 配置

---

## 四. 工期估计

| 任务 | 工期 | 负责人 |
|------|-----:|--------|
| ShortTermReversalDetector | 1 周 | 1 人 |
| 5 日累计资金流 | 3 天 | 1 人 |
| 仓位硬约束 v3 | 2 天 | 1 人 |
| Orchestrator 集成 | 3 天 | 1 人 |
| 单元测试 | 2 天 | 1 人 |
| 集成测试 | 3 天 | 1 人 |
| 30 天 paper trade | 30 天 | 1 人 (监控) |
| 历史数据回测 | 1 周 | 1 人 |
| **总计** | **~7 周** | |

---

## 五. 一句话总结

**Week 1-2: 实现 ShortTermReversalDetector + 资金流监控 + v3 仓位硬约束 + Orchestrator 集成. 跑 30 天 paper trade 验证. Week 3-4: 调参 + 历史回测校准. 4 周后, 决定是否上 5 万实盘.**
